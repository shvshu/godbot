from sqlalchemy import Column, String, Integer, Float, JSON, Boolean, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


class Persona(Base):
    """Database model for persona entities."""

    __tablename__ = "personas"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False, unique=True)
    display_name = Column(String, nullable=False)
    cultural_origin = Column(String, nullable=False)
    time_period = Column(String)
    language_code = Column(String, default="en")

    # Voice configuration
    voice_config = Column(JSON, nullable=False)

    # Persona behavior
    persona_prompt_id = Column(String)
    speech_patterns = Column(JSON, default=list)
    emotional_range = Column(JSON, nullable=False)

    # Knowledge constraints
    knowledge_constraints = Column(JSON, nullable=False)

    # Refusal configuration
    refusal_config = Column(JSON, nullable=False)

    # RAG configuration
    rag_config = Column(JSON, nullable=False)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)

    # Description and avatar
    description = Column(Text)
    avatar_url = Column(String)


class PersonaPrompt(Base):
    """Database model for persona prompts."""

    __tablename__ = "persona_prompts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    persona_id = Column(String, nullable=False)
    version = Column(Integer, default=1)

    system_prompt = Column(Text, nullable=False)
    conversation_guidelines = Column(Text)
    example_exchanges = Column(JSON, default=list)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)


class ConversationSession(Base):
    """Database model for conversation sessions."""

    __tablename__ = "conversation_sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)
    persona_id = Column(String, nullable=False)

    # Conversation state
    messages = Column(JSON, default=list)
    summary = Column(Text)

    # User emotional context
    user_context = Column(JSON, default=dict)

    # Persona state
    persona_state = Column(JSON, default=dict)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True)
    turn_count = Column(Integer, default=0)
