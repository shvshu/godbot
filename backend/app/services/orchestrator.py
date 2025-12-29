from typing import AsyncIterator, Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.persona import Persona, PersonaPrompt, ConversationSession
from app.services.rag import RAGPipeline
from app.services.llm import llm_service
from app.services.safety import safety_system
from app.services.stt import stt_service
from app.services.tts import tts_service
import json
from datetime import datetime


class ConversationOrchestrator:
    """
    Orchestrates the complete conversation flow:
    STT → Safety → RAG → LLM → Safety → TTS
    """

    def __init__(self, rag_pipeline: RAGPipeline):
        self.rag = rag_pipeline

    def _build_persona_prompt(
        self,
        persona: Persona,
        persona_prompt: PersonaPrompt,
        retrieved_knowledge: List[str],
        conversation_history: List[Dict[str, str]],
        user_context: Dict[str, Any]
    ) -> str:
        """
        Build the complete system prompt for the persona.

        Args:
            persona: Persona model
            persona_prompt: PersonaPrompt template
            retrieved_knowledge: RAG results
            conversation_history: Recent turns
            user_context: User emotional state

        Returns:
            Complete system prompt
        """
        # Format retrieved knowledge
        knowledge_text = "\n\n".join([
            f"Source {i+1}:\n{chunk}"
            for i, chunk in enumerate(retrieved_knowledge)
        ])

        # Format conversation history
        history_text = "\n".join([
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in conversation_history[-5:]  # Last 5 turns
        ])

        # Format user context
        devotion = user_context.get('devotion_level', 0.5)
        emotional_state = user_context.get('emotional_state', 'neutral')

        user_context_text = f"""
The mortal speaks to you with {devotion:.0%} devotion/respect.
Their emotional state appears: {emotional_state}.
"""

        # Build complete prompt from template
        system_prompt = persona_prompt.system_prompt

        # Replace placeholders
        system_prompt = system_prompt.replace("{retrieved_knowledge}", knowledge_text)
        system_prompt = system_prompt.replace("{conversation_history}", history_text)
        system_prompt = system_prompt.replace("{user_context}", user_context_text)

        return system_prompt

    def _estimate_devotion(self, user_input: str, previous_devotion: float) -> float:
        """Estimate user's devotion level from their language."""
        respectful_markers = ["please", "great", "wise", "lord", "master", "teacher", "honored"]
        skeptical_markers = ["prove", "really", "doubt", "sure about", "don't believe"]

        user_lower = user_input.lower()

        respect_score = sum(1 for m in respectful_markers if m in user_lower)
        skeptic_score = sum(1 for m in skeptical_markers if m in user_lower)

        # Calculate new devotion
        new_devotion = (respect_score - skeptic_score + 5) / 10
        new_devotion = max(0, min(1, new_devotion))  # Clamp to 0-1

        # Weighted average with previous
        return 0.7 * previous_devotion + 0.3 * new_devotion

    def _detect_emotion(self, user_input: str) -> str:
        """Detect user's emotional state from input."""
        user_lower = user_input.lower()

        # Simple keyword-based emotion detection
        if any(word in user_lower for word in ["help", "lost", "confused", "don't know"]):
            return "seeking_guidance"
        elif any(word in user_lower for word in ["thank", "grateful", "appreciate", "wonderful"]):
            return "grateful"
        elif any(word in user_lower for word in ["why", "how", "what", "explain"]):
            return "curious"
        elif any(word in user_lower for word in ["disagree", "wrong", "not true", "don't think"]):
            return "skeptical"
        elif "?" in user_input:
            return "questioning"
        elif "!" in user_input:
            return "emphatic"
        else:
            return "neutral"

    async def process_message(
        self,
        session_id: str,
        user_input: str,
        db: Session
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Process a user message through the complete pipeline.

        Args:
            session_id: Conversation session ID
            user_input: User's message text
            db: Database session

        Yields:
            Chunks with type and content
        """
        # Load conversation session
        session = db.query(ConversationSession).filter_by(id=session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found")

        # Load persona
        persona = db.query(Persona).filter_by(id=session.persona_id).first()
        if not persona:
            raise ValueError(f"Persona {session.persona_id} not found")

        # Load persona prompt
        persona_prompt = db.query(PersonaPrompt).filter_by(
            persona_id=persona.id,
            is_active=True
        ).first()
        if not persona_prompt:
            raise ValueError(f"No active prompt for persona {persona.id}")

        # Convert persona to dict for safety system
        persona_dict = {
            'id': persona.id,
            'name': persona.name,
            'refusal_config': persona.refusal_config,
            'knowledge_constraints': persona.knowledge_constraints
        }

        # === PRE-LLM SAFETY FILTER ===
        safety_result = safety_system.pre_filter(user_input, persona_dict)

        if not safety_result.allowed:
            # Return in-character refusal
            yield {
                'type': 'text',
                'content': safety_result.in_character_response,
                'final': True
            }
            return

        # === RAG RETRIEVAL ===
        conversation_history = [msg['content'] for msg in session.messages if msg['role'] == 'user']

        retrieved_chunks = self.rag.retrieve(
            persona_id=persona.id,
            query=user_input,
            conversation_history=conversation_history,
            top_k=persona.rag_config.get('top_k', 8),
            similarity_threshold=persona.rag_config.get('similarity_threshold', 0.75)
        )

        retrieved_knowledge = [chunk.text for chunk in retrieved_chunks]

        # === BUILD PROMPT ===
        system_prompt = self._build_persona_prompt(
            persona=persona,
            persona_prompt=persona_prompt,
            retrieved_knowledge=retrieved_knowledge,
            conversation_history=session.messages,
            user_context=session.user_context
        )

        # Build messages for LLM
        messages = [
            {"role": "system", "content": system_prompt}
        ]

        # Add conversation history
        for msg in session.messages[-10:]:  # Last 10 turns
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })

        # Add current user message
        messages.append({
            "role": "user",
            "content": user_input
        })

        # === LLM STREAMING ===
        response_tokens = []

        async for token in llm_service.stream_completion(
            messages=messages,
            temperature=0.8,
            max_tokens=500
        ):
            response_tokens.append(token)
            yield {
                'type': 'text_chunk',
                'content': token,
                'final': False
            }

        # Complete response
        complete_response = "".join(response_tokens)

        # === POST-LLM SAFETY FILTER ===
        post_safety_result = safety_system.post_filter(complete_response, persona_dict)

        if not post_safety_result.allowed:
            # Need to regenerate with constraints
            messages.append({
                "role": "system",
                "content": post_safety_result.regenerate_with_constraint
            })

            # Regenerate
            response_tokens = []
            async for token in llm_service.stream_completion(
                messages=messages,
                temperature=0.7,  # Lower temperature for safer response
                max_tokens=500
            ):
                response_tokens.append(token)

            complete_response = "".join(response_tokens)

        # === UPDATE SESSION ===
        # Update user context
        session.user_context['devotion_level'] = self._estimate_devotion(
            user_input,
            session.user_context.get('devotion_level', 0.5)
        )
        session.user_context['emotional_state'] = self._detect_emotion(user_input)
        session.user_context['interaction_count'] = session.user_context.get('interaction_count', 0) + 1

        # Add messages to history
        session.messages.append({
            'role': 'user',
            'content': user_input,
            'timestamp': datetime.utcnow().isoformat()
        })
        session.messages.append({
            'role': 'assistant',
            'content': complete_response,
            'timestamp': datetime.utcnow().isoformat()
        })

        session.turn_count += 1

        # Mark modified for SQLAlchemy
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(session, "messages")
        flag_modified(session, "user_context")

        db.commit()

        # Yield final response
        yield {
            'type': 'text',
            'content': complete_response,
            'final': True,
            'user_context': session.user_context,
            'persona_state': session.persona_state
        }

    async def process_voice_message(
        self,
        session_id: str,
        audio_data: bytes,
        db: Session
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Process a voice message through the complete pipeline.

        Args:
            session_id: Conversation session ID
            audio_data: Audio bytes
            db: Database session

        Yields:
            Chunks with type (text_chunk, audio_chunk, etc.) and content
        """
        # === STEP 1: STT ===
        yield {'type': 'status', 'content': 'transcribing'}

        transcript = await stt_service.transcribe_audio(audio_data)

        yield {
            'type': 'transcript',
            'content': transcript
        }

        # === STEP 2-6: Process through text pipeline ===
        response_text = ""

        async for chunk in self.process_message(session_id, transcript, db):
            if chunk['type'] == 'text_chunk':
                response_text += chunk['content']
            elif chunk['type'] == 'text' and chunk.get('final'):
                response_text = chunk['content']

            yield chunk

        # === STEP 7: TTS ===
        if response_text:
            yield {'type': 'status', 'content': 'synthesizing'}

            # Load session and persona for voice config
            session = db.query(ConversationSession).filter_by(id=session_id).first()
            persona = db.query(Persona).filter_by(id=session.persona_id).first()

            voice_config = persona.voice_config

            # Synthesize speech
            audio_bytes = await tts_service.synthesize_speech(
                text=response_text,
                voice_id=voice_config['voice_id'],
                stability=voice_config.get('stability', 0.75),
                similarity_boost=voice_config.get('similarity_boost', 0.75),
                style=voice_config.get('style', 0.0)
            )

            yield {
                'type': 'audio',
                'content': audio_bytes,
                'final': True
            }


# Singleton instance (will be initialized in main.py)
orchestrator: Optional[ConversationOrchestrator] = None


def get_orchestrator() -> ConversationOrchestrator:
    """Get the conversation orchestrator instance."""
    global orchestrator
    if orchestrator is None:
        from app.services.rag import RAGPipeline
        rag_pipeline = RAGPipeline()
        orchestrator = ConversationOrchestrator(rag_pipeline)
    return orchestrator
