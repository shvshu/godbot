from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List
import json
import base64
from app.core.database import get_db
from app.models.persona import ConversationSession, Persona
from app.schemas.persona import ConversationSessionCreate, ConversationSessionResponse
from app.services.orchestrator import get_orchestrator

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("/", response_model=ConversationSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_data: ConversationSessionCreate,
    db: Session = Depends(get_db)
):
    """Create a new conversation session."""
    # Verify persona exists
    persona = db.query(Persona).filter(Persona.id == session_data.persona_id).first()
    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona {session_data.persona_id} not found"
        )

    # Create session
    session = ConversationSession(
        user_id=session_data.user_id,
        persona_id=session_data.persona_id,
        messages=[],
        user_context={
            'devotion_level': 0.5,
            'emotional_state': 'neutral',
            'interaction_count': 0,
            'topics_discussed': []
        },
        persona_state={
            'mood': persona.emotional_range.get('baseline', 'neutral'),
            'rapport': 0.5,
            'topics_to_avoid': []
        }
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


@router.get("/{session_id}", response_model=ConversationSessionResponse)
def get_session(session_id: str, db: Session = Depends(get_db)):
    """Get a conversation session."""
    session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session {session_id} not found"
        )

    return session


@router.get("/user/{user_id}", response_model=List[ConversationSessionResponse])
def list_user_sessions(
    user_id: str,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List all sessions for a user."""
    sessions = db.query(ConversationSession).filter(
        ConversationSession.user_id == user_id
    ).order_by(
        ConversationSession.updated_at.desc()
    ).offset(skip).limit(limit).all()

    return sessions


@router.post("/{session_id}/message")
async def send_message(
    session_id: str,
    message: dict,
    db: Session = Depends(get_db)
):
    """
    Send a text message to a conversation.

    Request body:
    {
        "text": "Your message here"
    }
    """
    orchestrator = get_orchestrator()

    user_input = message.get('text')
    if not user_input:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message text is required"
        )

    # Process message
    response_text = ""
    user_context = {}
    persona_state = {}

    async for chunk in orchestrator.process_message(session_id, user_input, db):
        if chunk['type'] == 'text' and chunk.get('final'):
            response_text = chunk['content']
            user_context = chunk.get('user_context', {})
            persona_state = chunk.get('persona_state', {})

    return {
        'response': response_text,
        'user_context': user_context,
        'persona_state': persona_state
    }


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time voice conversation.

    Client sends:
    {
        "type": "audio",
        "data": "<base64-encoded-audio>"
    }
    or
    {
        "type": "text",
        "data": "Your message"
    }

    Server sends:
    {
        "type": "transcript" | "text_chunk" | "text" | "audio" | "status",
        "content": "...",
        "final": true/false
    }
    """
    await websocket.accept()

    # Get database session
    from app.core.database import SessionLocal
    db = SessionLocal()

    try:
        orchestrator = get_orchestrator()

        while True:
            # Receive message
            data = await websocket.receive_text()
            message = json.loads(data)

            message_type = message.get('type')
            message_data = message.get('data')

            if message_type == 'text':
                # Text message
                async for chunk in orchestrator.process_message(session_id, message_data, db):
                    await websocket.send_json(chunk)

            elif message_type == 'audio':
                # Voice message - decode base64
                audio_bytes = base64.b64decode(message_data)

                async for chunk in orchestrator.process_voice_message(session_id, audio_bytes, db):
                    # Encode audio chunks as base64 for transmission
                    if chunk['type'] == 'audio':
                        chunk['content'] = base64.b64encode(chunk['content']).decode('utf-8')

                    await websocket.send_json(chunk)

            else:
                await websocket.send_json({
                    'type': 'error',
                    'content': f"Unknown message type: {message_type}"
                })

    except WebSocketDisconnect:
        print(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket.send_json({
            'type': 'error',
            'content': str(e)
        })
    finally:
        db.close()


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: str, db: Session = Depends(get_db)):
    """Delete a conversation session."""
    session = db.query(ConversationSession).filter(ConversationSession.id == session_id).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session {session_id} not found"
        )

    db.delete(session)
    db.commit()

    return None
