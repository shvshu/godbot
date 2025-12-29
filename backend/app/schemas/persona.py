from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class VoiceConfig(BaseModel):
    """Voice configuration for TTS."""
    provider: str = Field(..., description="TTS provider: elevenlabs, azure, google")
    voice_id: str
    stability: float = Field(0.75, ge=0, le=1)
    similarity_boost: float = Field(0.75, ge=0, le=1)
    style: float = Field(0.8, ge=0, le=1)
    speaking_rate: float = Field(1.0, ge=0.5, le=2.0)


class EmotionalRange(BaseModel):
    """Emotional behavioral configuration."""
    baseline: str = Field(..., description="calm, authoritative, playful, wrathful, etc.")
    triggers: Dict[str, str] = Field(default_factory=dict)


class KnowledgeConstraints(BaseModel):
    """Knowledge era and topic constraints."""
    era_cutoff: str = Field(..., description="Knowledge cutoff date/era")
    forbidden_topics: List[str] = Field(default_factory=list)
    metaphor_rules: str = Field(default="interpret through cultural lens")


class RefusalConfig(BaseModel):
    """Configuration for in-character refusals."""
    hard_boundaries: List[str] = Field(default_factory=list)
    soft_boundaries: List[str] = Field(default_factory=list)
    refusal_style: str = Field("dismissive", description="dismissive, educational, compassionate")


class RAGConfig(BaseModel):
    """RAG pipeline configuration."""
    document_collection_id: str
    retrieval_strategy: str = Field("hybrid", description="semantic, hybrid, or keyword")
    top_k: int = Field(8, ge=1, le=20)
    similarity_threshold: float = Field(0.75, ge=0, le=1)
    reranking_enabled: bool = True


class PersonaCreate(BaseModel):
    """Schema for creating a new persona."""
    name: str
    display_name: str
    cultural_origin: str
    time_period: Optional[str] = None
    language_code: str = "en"
    description: Optional[str] = None
    avatar_url: Optional[str] = None

    voice_config: VoiceConfig
    speech_patterns: List[str] = Field(default_factory=list)
    emotional_range: EmotionalRange
    knowledge_constraints: KnowledgeConstraints
    refusal_config: RefusalConfig
    rag_config: RAGConfig


class PersonaUpdate(BaseModel):
    """Schema for updating a persona."""
    display_name: Optional[str] = None
    description: Optional[str] = None
    avatar_url: Optional[str] = None
    voice_config: Optional[VoiceConfig] = None
    speech_patterns: Optional[List[str]] = None
    emotional_range: Optional[EmotionalRange] = None
    knowledge_constraints: Optional[KnowledgeConstraints] = None
    refusal_config: Optional[RefusalConfig] = None
    rag_config: Optional[RAGConfig] = None
    is_active: Optional[bool] = None


class PersonaResponse(BaseModel):
    """Schema for persona response."""
    id: str
    name: str
    display_name: str
    cultural_origin: str
    time_period: Optional[str]
    language_code: str
    description: Optional[str]
    avatar_url: Optional[str]

    voice_config: Dict[str, Any]
    speech_patterns: List[str]
    emotional_range: Dict[str, Any]

    created_at: datetime
    updated_at: Optional[datetime]
    is_active: bool
    usage_count: int

    class Config:
        from_attributes = True


class ConversationTurn(BaseModel):
    """Single conversation turn."""
    role: str = Field(..., description="user or assistant")
    content: str
    timestamp: Optional[datetime] = None


class ConversationSessionCreate(BaseModel):
    """Schema for creating a conversation session."""
    user_id: str
    persona_id: str


class ConversationSessionResponse(BaseModel):
    """Schema for conversation session response."""
    id: str
    user_id: str
    persona_id: str
    messages: List[Dict[str, Any]]
    user_context: Dict[str, Any]
    persona_state: Dict[str, Any]
    created_at: datetime
    updated_at: Optional[datetime]
    turn_count: int

    class Config:
        from_attributes = True


class VoiceMessage(BaseModel):
    """Schema for voice message input."""
    session_id: str
    audio_data: Optional[bytes] = None
    text: Optional[str] = None  # For text-only testing


class VoiceResponse(BaseModel):
    """Schema for voice response output."""
    session_id: str
    text: str
    audio_url: Optional[str] = None
    persona_state: Dict[str, Any]
