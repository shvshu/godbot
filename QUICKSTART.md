# Voice Persona System - Quick Start Guide

## What You've Built

A production-ready application for voice conversations with historical figures using:
- Real-time voice interaction (STT → LLM → TTS)
- RAG-powered authentic knowledge
- Multi-layer safety system
- Streaming WebSocket architecture

## Immediate Next Steps

### 1. Install Dependencies & Start Services

```bash
# Navigate to project
cd voice-persona-system

# Copy environment files
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local

# Add your API keys to backend/.env:
# - OPENAI_API_KEY
# - PINECONE_API_KEY
# - DEEPGRAM_API_KEY
# - ELEVENLABS_API_KEY
# - SECRET_KEY (generate random string)

# Start all services
docker-compose up -d

# Seed database with personas
docker-compose exec backend python -m scripts.seed_personas
```

### 2. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### 3. Test the System

1. Open http://localhost:3000
2. Select a persona (Zeus, Buddha, or Marcus Aurelius)
3. Click the microphone button and speak
4. OR type a message in the text box

## Project Structure Overview

```
voice-persona-system/
├── backend/              # FastAPI Python backend
│   ├── app/
│   │   ├── api/         # REST & WebSocket endpoints
│   │   ├── services/    # LLM, RAG, STT, TTS, Safety
│   │   ├── models/      # Database models
│   │   └── data/        # Persona prompts & documents
│   └── scripts/         # Database seeding
├── frontend/            # Next.js React frontend
│   ├── app/            # Pages (persona gallery, chat)
│   ├── components/     # UI components
│   └── lib/            # API client
└── docker-compose.yml  # Full stack orchestration
```

## Key Features Implemented

### Backend
✅ FastAPI with async WebSocket support
✅ PostgreSQL + Redis for data & caching
✅ RAG pipeline with Pinecone vector DB
✅ Multi-LLM support (OpenAI, Anthropic)
✅ Streaming STT (Deepgram)
✅ Streaming TTS (ElevenLabs)
✅ Pre & Post safety filters
✅ Persona behavioral modeling
✅ Conversation state management

### Frontend
✅ Persona selection gallery
✅ Real-time voice interface
✅ Audio level visualization
✅ WebSocket client
✅ Conversation history display
✅ Responsive design
✅ Text fallback input

## API Endpoints

### Personas
- `GET /api/v1/personas/` - List personas
- `POST /api/v1/personas/` - Create persona

### Conversations
- `POST /api/v1/conversations/` - Start session
- `WS /api/v1/conversations/ws/{id}` - Voice chat

## Adding More Personas

### Quick Method
1. Create prompt file: `backend/app/data/prompts/socrates.txt`
2. Add to seed script: `backend/scripts/seed_personas.py`
3. Run: `docker-compose exec backend python -m scripts.seed_personas`

### Via API
See README.md for full API examples

## Adding Knowledge Documents

```python
from app.services.rag import RAGPipeline, DocumentIngestionPipeline

rag = RAGPipeline()
ingestion = DocumentIngestionPipeline(rag)

ingestion.ingest_file(
    persona_id="<persona-id>",
    file_path="documents/greek_myths.txt",
    metadata={
        "source_title": "Greek Mythology",
        "reliability_score": 0.9,
        "era": "classical"
    }
)
```

## Customization Guide

### Change Voice Settings
Edit persona in database:
```python
voice_config = {
    "stability": 0.75,      # 0-1: lower = more variable
    "similarity_boost": 0.75,  # 0-1: voice accuracy
    "style": 0.8,           # 0-1: expressiveness
    "speaking_rate": 1.0    # 0.5-2.0: speed
}
```

### Modify Persona Behavior
Edit files in `backend/app/data/prompts/`:
- Control speech patterns
- Define emotional triggers
- Set knowledge boundaries
- Customize refusal strategies

### Adjust RAG Settings
In persona config:
```python
rag_config = {
    "top_k": 8,                    # Chunks to retrieve
    "similarity_threshold": 0.75,  # Minimum relevance
    "reranking_enabled": True      # Use Cohere reranking
}
```

## Troubleshooting

### "No personas found"
```bash
docker-compose exec backend python -m scripts.seed_personas
```

### "WebSocket connection failed"
- Check backend is running: `docker-compose ps`
- Verify .env has correct API keys
- Check browser console for errors

### "Voice not working"
- Allow microphone permissions in browser
- Check Deepgram API key
- Check ElevenLabs API key

### "Database error"
```bash
docker-compose down -v  # Reset everything
docker-compose up -d
docker-compose exec backend python -m scripts.seed_personas
```

## Production Checklist

Before deploying:
- [ ] Set `DEBUG=False` in backend/.env
- [ ] Generate strong `SECRET_KEY`
- [ ] Use production database (not Docker)
- [ ] Configure HTTPS/WSS
- [ ] Set CORS_ORIGINS to production domain
- [ ] Use environment variables (not .env files)
- [ ] Enable rate limiting
- [ ] Set up monitoring (Sentry, Datadog)
- [ ] Configure backups

## Next Steps

1. **Add More Personas**: Create Socrates, Odin, Cleopatra, etc.
2. **Ingest Documents**: Add source texts for each persona
3. **Customize UI**: Modify frontend components
4. **Add Features**:
   - User accounts and authentication
   - Conversation export
   - Multi-language support
   - Mobile app (React Native)

## Resources

- Full documentation: README.md
- API docs: http://localhost:8000/docs
- LangChain docs: https://langchain.com
- Pinecone docs: https://docs.pinecone.io
- ElevenLabs docs: https://elevenlabs.io/docs

## Support

Need help? Check:
- README.md for detailed documentation
- `/docs` folder for additional guides
- API documentation at /docs endpoint

---

**Congratulations!** You now have a fully functional voice persona system. Start chatting with Zeus, Buddha, or Marcus Aurelius! 🎉
