# Voice Persona System

A production-ready web application that enables real-time, voice-based conversations with historical figures, gods, and deities using Large Language Models, RAG, and advanced speech synthesis.

## Features

- **Voice-First Interface**: Natural voice conversations with streaming STT and TTS
- **Authentic Personas**: Historically accurate speech patterns, beliefs, and behavioral modeling
- **RAG-Powered Knowledge**: Retrieval-Augmented Generation ensures accurate, source-based responses
- **Safety System**: Multi-layer safety filters that maintain character immersion
- **Extensible**: Add new personas via YAML configuration without code changes
- **Real-time Streaming**: WebSocket-based architecture for low-latency conversations

## Architecture

### Backend (FastAPI + Python)
- FastAPI for high-performance async API
- PostgreSQL for persona and conversation storage
- Pinecone for vector database (RAG)
- Redis for session caching
- OpenAI GPT-4 for LLM inference
- Deepgram for Speech-to-Text
- ElevenLabs for Text-to-Speech

### Frontend (Next.js + React)
- Next.js 14 with App Router
- TypeScript for type safety
- Tailwind CSS for styling
- Framer Motion for animations
- WebSocket for real-time communication
- Web Audio API for voice recording and playback

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.11+ (for local backend development)
- API Keys for:
  - OpenAI (required)
  - Pinecone (required)
  - Deepgram (required)
  - ElevenLabs (required)
  - Cohere (optional, for reranking)
  - Anthropic (optional, for Claude)

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd voice-persona-system
```

### 2. Configure Environment Variables

#### Backend
```bash
cd backend
cp .env.example .env
# Edit .env and add your API keys
```

Required variables:
```env
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...
DEEPGRAM_API_KEY=...
ELEVENLABS_API_KEY=...
SECRET_KEY=<generate-random-string>
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/voice_persona
REDIS_URL=redis://localhost:6379/0
```

#### Frontend
```bash
cd frontend
cp .env.local.example .env.local
```

### 3. Run with Docker Compose

```bash
# From project root
docker-compose up -d
```

This starts:
- PostgreSQL on port 5432
- Redis on port 6379
- Backend API on port 8000
- Frontend on port 3000

### 4. Seed Database with Example Personas

```bash
docker-compose exec backend python -m scripts.seed_personas
```

This creates:
- Zeus (Greek Mythology)
- Buddha (Buddhism)
- Marcus Aurelius (Stoic Philosophy)

### 5. Access the Application

Open [http://localhost:3000](http://localhost:3000)

## Local Development

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database
docker-compose up postgres redis -d

# Run backend
uvicorn app.main:app --reload
```

API Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## Project Structure

```
voice-persona-system/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   │   ├── personas.py
│   │   │   └── conversations.py
│   │   ├── core/             # Core configuration
│   │   │   ├── config.py
│   │   │   └── database.py
│   │   ├── models/           # Database models
│   │   │   └── persona.py
│   │   ├── schemas/          # Pydantic schemas
│   │   │   └── persona.py
│   │   ├── services/         # Business logic
│   │   │   ├── rag.py        # RAG pipeline
│   │   │   ├── llm.py        # LLM service
│   │   │   ├── stt.py        # Speech-to-Text
│   │   │   ├── tts.py        # Text-to-Speech
│   │   │   ├── safety.py     # Safety filters
│   │   │   └── orchestrator.py
│   │   ├── data/
│   │   │   ├── prompts/      # Persona prompts
│   │   │   ├── personas/     # Persona configs
│   │   │   └── documents/    # Source documents
│   │   └── main.py
│   ├── scripts/
│   │   └── seed_personas.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── app/                  # Next.js app directory
│   │   ├── page.tsx
│   │   ├── layout.tsx
│   │   └── globals.css
│   ├── components/
│   │   ├── PersonaGallery.tsx
│   │   ├── ConversationInterface.tsx
│   │   ├── ConversationDisplay.tsx
│   │   ├── VoiceInterface.tsx
│   │   └── providers/
│   ├── lib/
│   │   └── api.ts
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Adding New Personas

### Method 1: Via Database Seed Script

1. Create a prompt file in `backend/app/data/prompts/<persona_name>.txt`
2. Add persona to `backend/scripts/seed_personas.py`
3. Run: `python -m scripts.seed_personas`

### Method 2: Via API

```bash
curl -X POST http://localhost:8000/api/v1/personas/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "socrates",
    "display_name": "Socrates",
    "cultural_origin": "Ancient Greece",
    "time_period": "470-399 BCE",
    "description": "Greek philosopher...",
    "voice_config": {
      "provider": "elevenlabs",
      "voice_id": "...",
      "stability": 0.75,
      "similarity_boost": 0.75,
      "style": 0.5,
      "speaking_rate": 1.0
    },
    "speech_patterns": ["Know thyself...", "The unexamined life..."],
    "emotional_range": {
      "baseline": "inquisitive",
      "triggers": {"question": "engaged"}
    },
    "knowledge_constraints": {
      "era_cutoff": "399 BCE",
      "forbidden_topics": ["modern science"],
      "metaphor_rules": "Interpret through philosophical inquiry"
    },
    "refusal_config": {
      "hard_boundaries": ["violence"],
      "soft_boundaries": [],
      "refusal_style": "educational"
    },
    "rag_config": {
      "document_collection_id": "<uuid>",
      "retrieval_strategy": "hybrid",
      "top_k": 8,
      "similarity_threshold": 0.75,
      "reranking_enabled": true
    }
  }'
```

## Ingesting Knowledge Documents

To add source documents for a persona:

```python
from app.services.rag import RAGPipeline, DocumentIngestionPipeline

rag = RAGPipeline()
ingestion = DocumentIngestionPipeline(rag)

# Ingest a document
ingestion.ingest_file(
    persona_id="<persona-id>",
    file_path="path/to/document.txt",
    metadata={
        "source_title": "The Iliad",
        "source_type": "epic",
        "reliability_score": 0.9,
        "era": "classical",
        "cultural_context": ["greek", "mythology"]
    }
)
```

## API Endpoints

### Personas
- `GET /api/v1/personas/` - List all personas
- `GET /api/v1/personas/{id}` - Get persona by ID
- `POST /api/v1/personas/` - Create new persona
- `PATCH /api/v1/personas/{id}` - Update persona
- `DELETE /api/v1/personas/{id}` - Delete persona

### Conversations
- `POST /api/v1/conversations/` - Create new session
- `GET /api/v1/conversations/{id}` - Get session
- `GET /api/v1/conversations/user/{user_id}` - List user's sessions
- `POST /api/v1/conversations/{id}/message` - Send text message
- `WS /api/v1/conversations/ws/{id}` - WebSocket for voice

## WebSocket Protocol

### Client → Server

#### Text Message
```json
{
  "type": "text",
  "data": "Your message here"
}
```

#### Voice Message
```json
{
  "type": "audio",
  "data": "<base64-encoded-audio>"
}
```

### Server → Client

#### Transcript
```json
{
  "type": "transcript",
  "content": "Transcribed text"
}
```

#### Response (Text)
```json
{
  "type": "text",
  "content": "Persona response",
  "final": true
}
```

#### Response (Audio)
```json
{
  "type": "audio",
  "content": "<base64-encoded-audio>",
  "final": true
}
```

## Safety and Ethics

The system includes multi-layer safety:

1. **Pre-LLM Filter**: Blocks harmful inputs before LLM call
2. **Post-LLM Filter**: Validates LLM output for character breaks and harmful content
3. **In-Character Refusals**: Safety responses stay in character

Example refusal patterns:
- Zeus: "Such matters are beneath Olympus..."
- Buddha: "Violence arises from ignorance. Let us speak of peace..."
- Marcus: "This does not align with reason or virtue..."

## Performance Optimization

- **Caching**: Redis for persona prompts and embeddings
- **Streaming**: All services support streaming for low latency
- **Parallel Processing**: RAG retrieval runs concurrently with context loading
- **Connection Pooling**: Database and API connection pools

Target latency: < 2 seconds from speech to response

## Troubleshooting

### Database Connection Failed
```bash
# Check if PostgreSQL is running
docker-compose ps

# Reset database
docker-compose down -v
docker-compose up -d postgres
```

### API Keys Invalid
- Verify all keys in `.env` are correct
- Check API key permissions and quotas

### Voice Not Working
- Ensure microphone permissions in browser
- Check WebSocket connection in browser console
- Verify Deepgram and ElevenLabs API keys

### Personas Not Loading
```bash
# Re-seed database
docker-compose exec backend python -m scripts.seed_personas
```

## Production Deployment

### Security Checklist
- [ ] Change `SECRET_KEY` to random string
- [ ] Set `DEBUG=False`
- [ ] Use strong database credentials
- [ ] Enable HTTPS/WSS
- [ ] Set up rate limiting
- [ ] Configure CORS for production domain
- [ ] Use environment-specific API keys
- [ ] Enable database backups

### Scaling
- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Use managed Redis (AWS ElastiCache, Redis Cloud)
- Deploy backend on container orchestration (Kubernetes, ECS)
- Use CDN for frontend (Vercel, Cloudflare)
- Implement load balancing for WebSocket connections

## License

MIT License - See LICENSE file for details

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/yourusername/voice-persona-system/issues)
- Documentation: See `/docs` directory

---

Built with ❤️ using FastAPI, Next.js, OpenAI, and ElevenLabs
