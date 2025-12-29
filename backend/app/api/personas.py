from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.persona import Persona
from app.schemas.persona import PersonaCreate, PersonaUpdate, PersonaResponse

router = APIRouter(prefix="/personas", tags=["personas"])


@router.get("/", response_model=List[PersonaResponse])
def list_personas(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    """List all available personas."""
    query = db.query(Persona)

    if active_only:
        query = query.filter(Persona.is_active == True)

    personas = query.offset(skip).limit(limit).all()
    return personas


@router.get("/{persona_id}", response_model=PersonaResponse)
def get_persona(persona_id: str, db: Session = Depends(get_db)):
    """Get a specific persona by ID."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()

    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona {persona_id} not found"
        )

    return persona


@router.post("/", response_model=PersonaResponse, status_code=status.HTTP_201_CREATED)
def create_persona(persona_data: PersonaCreate, db: Session = Depends(get_db)):
    """Create a new persona."""
    # Check if persona with same name exists
    existing = db.query(Persona).filter(Persona.name == persona_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Persona with name '{persona_data.name}' already exists"
        )

    # Create persona
    persona = Persona(
        name=persona_data.name,
        display_name=persona_data.display_name,
        cultural_origin=persona_data.cultural_origin,
        time_period=persona_data.time_period,
        language_code=persona_data.language_code,
        description=persona_data.description,
        avatar_url=persona_data.avatar_url,
        voice_config=persona_data.voice_config.dict(),
        speech_patterns=persona_data.speech_patterns,
        emotional_range=persona_data.emotional_range.dict(),
        knowledge_constraints=persona_data.knowledge_constraints.dict(),
        refusal_config=persona_data.refusal_config.dict(),
        rag_config=persona_data.rag_config.dict(),
    )

    db.add(persona)
    db.commit()
    db.refresh(persona)

    return persona


@router.patch("/{persona_id}", response_model=PersonaResponse)
def update_persona(
    persona_id: str,
    persona_data: PersonaUpdate,
    db: Session = Depends(get_db)
):
    """Update a persona."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()

    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona {persona_id} not found"
        )

    # Update fields
    update_data = persona_data.dict(exclude_unset=True)

    for field, value in update_data.items():
        if hasattr(persona, field):
            if isinstance(value, dict):
                setattr(persona, field, value)
            else:
                setattr(persona, field, value)

    db.commit()
    db.refresh(persona)

    return persona


@router.delete("/{persona_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_persona(persona_id: str, db: Session = Depends(get_db)):
    """Delete a persona (soft delete)."""
    persona = db.query(Persona).filter(Persona.id == persona_id).first()

    if not persona:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Persona {persona_id} not found"
        )

    # Soft delete
    persona.is_active = False
    db.commit()

    return None
