from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import openai
from pinecone import Pinecone, ServerlessSpec
import cohere
from app.core.config import settings


@dataclass
class RetrievedChunk:
    """Represents a retrieved document chunk."""
    text: str
    score: float
    metadata: Dict[str, Any]


class RAGPipeline:
    """RAG pipeline for persona knowledge retrieval."""

    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

        # Initialize Pinecone
        self.pc = Pinecone(api_key=settings.PINECONE_API_KEY)

        # Create or connect to index
        if settings.PINECONE_INDEX_NAME not in [idx.name for idx in self.pc.list_indexes()]:
            self.pc.create_index(
                name=settings.PINECONE_INDEX_NAME,
                dimension=3072,  # text-embedding-3-large
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-west-2")
            )

        self.index = self.pc.Index(settings.PINECONE_INDEX_NAME)

        # Initialize Cohere for reranking (optional)
        self.cohere_client = None
        if settings.COHERE_API_KEY:
            self.cohere_client = cohere.Client(settings.COHERE_API_KEY)

    def embed(self, text: str) -> List[float]:
        """Generate embedding for text."""
        response = self.openai_client.embeddings.create(
            model=settings.DEFAULT_EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        response = self.openai_client.embeddings.create(
            model=settings.DEFAULT_EMBEDDING_MODEL,
            input=texts
        )
        return [item.embedding for item in response.data]

    def ingest_documents(
        self,
        persona_id: str,
        chunks: List[Dict[str, Any]]
    ) -> int:
        """
        Ingest document chunks into vector database.

        Args:
            persona_id: ID of the persona
            chunks: List of dicts with 'text' and 'metadata' keys

        Returns:
            Number of chunks ingested
        """
        vectors = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{persona_id}_{i}_{chunk.get('metadata', {}).get('source_title', 'unknown')}"
            embedding = self.embed(chunk['text'])

            metadata = chunk.get('metadata', {})
            metadata['persona_id'] = persona_id
            metadata['text'] = chunk['text']  # Store text in metadata for retrieval

            vectors.append({
                'id': chunk_id,
                'values': embedding,
                'metadata': metadata
            })

        # Upsert in batches of 100
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch, namespace=persona_id)

        return len(vectors)

    def retrieve(
        self,
        persona_id: str,
        query: str,
        conversation_history: Optional[List[str]] = None,
        top_k: int = 8,
        similarity_threshold: float = 0.75
    ) -> List[RetrievedChunk]:
        """
        Retrieve relevant chunks for a query.

        Args:
            persona_id: ID of the persona
            query: User query
            conversation_history: Recent conversation turns for context
            top_k: Number of chunks to retrieve
            similarity_threshold: Minimum similarity score

        Returns:
            List of retrieved chunks
        """
        # Expand query with conversation context
        expanded_query = self._expand_query(query, conversation_history or [])

        # Generate query embedding
        query_embedding = self.embed(expanded_query)

        # Query vector database
        results = self.index.query(
            vector=query_embedding,
            top_k=top_k * 2,  # Over-retrieve for reranking
            namespace=persona_id,
            include_metadata=True,
            filter={"persona_id": persona_id}
        )

        # Convert to RetrievedChunk objects
        chunks = []
        for match in results.matches:
            if match.score >= similarity_threshold:
                chunks.append(RetrievedChunk(
                    text=match.metadata.get('text', ''),
                    score=match.score,
                    metadata=match.metadata
                ))

        # Rerank if Cohere is available
        if self.cohere_client and len(chunks) > top_k:
            chunks = self._rerank(expanded_query, chunks, top_k)
        else:
            chunks = chunks[:top_k]

        # Resolve conflicts
        chunks = self._resolve_conflicts(chunks)

        return chunks

    def _expand_query(self, query: str, conversation_history: List[str]) -> str:
        """Expand query with conversation context."""
        if not conversation_history:
            return query

        # Use last 3 turns for context
        recent_context = conversation_history[-3:]
        context_text = " ".join(recent_context)

        return f"{context_text}\n\nCurrent query: {query}"

    def _rerank(
        self,
        query: str,
        chunks: List[RetrievedChunk],
        top_k: int
    ) -> List[RetrievedChunk]:
        """Rerank chunks using Cohere."""
        if not self.cohere_client:
            return chunks[:top_k]

        try:
            rerank_response = self.cohere_client.rerank(
                query=query,
                documents=[chunk.text for chunk in chunks],
                top_n=top_k,
                model="rerank-english-v2.0"
            )

            reranked_chunks = []
            for result in rerank_response.results:
                original_chunk = chunks[result.index]
                reranked_chunks.append(RetrievedChunk(
                    text=original_chunk.text,
                    score=result.relevance_score,
                    metadata=original_chunk.metadata
                ))

            return reranked_chunks
        except Exception as e:
            print(f"Reranking failed: {e}")
            return chunks[:top_k]

    def _resolve_conflicts(self, chunks: List[RetrievedChunk]) -> List[RetrievedChunk]:
        """
        Resolve conflicts between sources.
        Prioritize by reliability score, era, and source type.
        """
        # Group by topic similarity (simplified - could use clustering)
        # For now, just sort by reliability and era

        sorted_chunks = sorted(
            chunks,
            key=lambda x: (
                x.metadata.get('reliability_score', 0.5),
                -self._era_to_timestamp(x.metadata.get('era', 'unknown'))
            ),
            reverse=True
        )

        return sorted_chunks

    def _era_to_timestamp(self, era: str) -> int:
        """Convert era string to timestamp for sorting."""
        # Simplified era conversion
        era_map = {
            'classical': -400,
            'hellenistic': -300,
            'ancient': -1000,
            'medieval': 1000,
            'modern': 1800,
            'unknown': 0
        }

        era_lower = era.lower()
        for key, value in era_map.items():
            if key in era_lower:
                return value

        return 0


class DocumentIngestionPipeline:
    """Pipeline for processing and ingesting documents."""

    def __init__(self, rag_pipeline: RAGPipeline):
        self.rag = rag_pipeline

    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1024,
        overlap: int = 128
    ) -> List[str]:
        """
        Chunk text with overlap.

        Args:
            text: Text to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks

        Returns:
            List of text chunks
        """
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]

            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)

                if break_point > chunk_size // 2:  # Only break if not too early
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1

            chunks.append(chunk.strip())
            start = end - overlap

        return chunks

    def ingest_file(
        self,
        persona_id: str,
        file_path: str,
        metadata: Dict[str, Any]
    ) -> int:
        """
        Ingest a single file.

        Args:
            persona_id: ID of the persona
            file_path: Path to the file
            metadata: Metadata about the document

        Returns:
            Number of chunks ingested
        """
        # Read file
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()

        # Chunk text
        chunks = self.chunk_text(
            text,
            chunk_size=settings.CHUNK_SIZE,
            overlap=settings.CHUNK_OVERLAP
        )

        # Prepare chunks with metadata
        chunk_dicts = []
        for i, chunk_text in enumerate(chunks):
            chunk_metadata = metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)

            chunk_dicts.append({
                'text': chunk_text,
                'metadata': chunk_metadata
            })

        # Ingest into RAG pipeline
        return self.rag.ingest_documents(persona_id, chunk_dicts)
