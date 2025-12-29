from typing import Optional, AsyncIterator
import asyncio
from deepgram import DeepgramClient, PrerecordedOptions, LiveOptions
from app.core.config import settings


class STTService:
    """Speech-to-Text service using Deepgram."""

    def __init__(self):
        self.client = DeepgramClient(settings.DEEPGRAM_API_KEY)

    async def transcribe_audio(
        self,
        audio_data: bytes,
        language: str = "en"
    ) -> str:
        """
        Transcribe audio to text (non-streaming).

        Args:
            audio_data: Audio bytes
            language: Language code

        Returns:
            Transcribed text
        """
        try:
            options = PrerecordedOptions(
                model="nova-2",
                language=language,
                punctuate=True,
                diarize=False,
            )

            response = await asyncio.to_thread(
                self.client.listen.prerecorded.v,
                {"buffer": audio_data},
                options
            )

            transcript = response.results.channels[0].alternatives[0].transcript
            return transcript

        except Exception as e:
            print(f"STT Error: {e}")
            raise

    async def transcribe_stream(
        self,
        audio_stream: AsyncIterator[bytes],
        language: str = "en"
    ) -> AsyncIterator[dict]:
        """
        Transcribe streaming audio.

        Args:
            audio_stream: Async iterator of audio chunks
            language: Language code

        Yields:
            Transcription results with is_final flag
        """
        try:
            # Configure streaming options
            options = LiveOptions(
                model="nova-2",
                language=language,
                punctuate=True,
                interim_results=True,
                endpointing=300,  # ms of silence before finalizing
            )

            # Create live transcription connection
            connection = self.client.listen.live.v(options)

            # Handle transcription results
            async def handle_messages():
                async for message in connection:
                    if message.type == "Results":
                        transcript = message.channel.alternatives[0].transcript
                        is_final = message.is_final

                        if transcript:
                            yield {
                                "text": transcript,
                                "is_final": is_final
                            }

            # Start connection
            await connection.start()

            # Send audio chunks
            async def send_audio():
                async for chunk in audio_stream:
                    await connection.send(chunk)
                await connection.finish()

            # Run both sending and receiving concurrently
            send_task = asyncio.create_task(send_audio())

            async for result in handle_messages():
                yield result

            await send_task

        except Exception as e:
            print(f"STT Streaming Error: {e}")
            raise


# Singleton instance
stt_service = STTService()
