from typing import Optional, AsyncIterator
import httpx
from app.core.config import settings


class TTSService:
    """Text-to-Speech service using ElevenLabs."""

    def __init__(self):
        self.api_key = settings.ELEVENLABS_API_KEY
        self.base_url = "https://api.elevenlabs.io/v1"

    async def synthesize_speech(
        self,
        text: str,
        voice_id: str,
        stability: float = 0.75,
        similarity_boost: float = 0.75,
        style: float = 0.0,
        speaking_rate: float = 1.0
    ) -> bytes:
        """
        Synthesize speech from text (non-streaming).

        Args:
            text: Text to synthesize
            voice_id: ElevenLabs voice ID
            stability: Voice stability (0-1)
            similarity_boost: Voice similarity (0-1)
            style: Style exaggeration (0-1)
            speaking_rate: Speaking rate multiplier

        Returns:
            Audio bytes (MP3)
        """
        url = f"{self.base_url}/text-to-speech/{voice_id}"

        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }

        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": stability,
                "similarity_boost": similarity_boost,
                "style": style,
                "use_speaker_boost": True
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=data, timeout=30.0)
            response.raise_for_status()
            return response.content

    async def synthesize_speech_stream(
        self,
        text_stream: AsyncIterator[str],
        voice_id: str,
        stability: float = 0.75,
        similarity_boost: float = 0.75,
        style: float = 0.0
    ) -> AsyncIterator[bytes]:
        """
        Synthesize speech from streaming text.

        Args:
            text_stream: Async iterator of text chunks
            voice_id: ElevenLabs voice ID
            stability: Voice stability
            similarity_boost: Voice similarity
            style: Style exaggeration

        Yields:
            Audio chunks
        """
        url = f"{self.base_url}/text-to-speech/{voice_id}/stream"

        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }

        # Buffer tokens before synthesizing for more natural speech
        buffer = []
        buffer_size = 30  # tokens

        async for token in text_stream:
            buffer.append(token)

            # Synthesize when buffer is full or at sentence end
            should_synthesize = (
                len(buffer) >= buffer_size or
                token.strip().endswith(('.', '!', '?', ':'))
            )

            if should_synthesize and buffer:
                text = "".join(buffer)
                buffer = []

                data = {
                    "text": text,
                    "model_id": "eleven_monolingual_v1",
                    "voice_settings": {
                        "stability": stability,
                        "similarity_boost": similarity_boost,
                        "style": style,
                        "use_speaker_boost": True
                    }
                }

                async with httpx.AsyncClient() as client:
                    async with client.stream("POST", url, headers=headers, json=data, timeout=30.0) as response:
                        response.raise_for_status()
                        async for chunk in response.aiter_bytes():
                            yield chunk

        # Synthesize remaining buffer
        if buffer:
            text = "".join(buffer)

            data = {
                "text": text,
                "model_id": "eleven_monolingual_v1",
                "voice_settings": {
                    "stability": stability,
                    "similarity_boost": similarity_boost,
                    "style": style,
                    "use_speaker_boost": True
                }
            }

            async with httpx.AsyncClient() as client:
                async with client.stream("POST", url, headers=headers, json=data, timeout=30.0) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_bytes():
                        yield chunk


# Singleton instance
tts_service = TTSService()
