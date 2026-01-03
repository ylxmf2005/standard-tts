"""Streaming Utilities"""
from typing import AsyncIterator, Optional

from ..types import AudioChunk


class FinalChunkBuffer:
    """Buffer last chunk to add is_final=True marker

    Used for engines without native termination markers (e.g., OpenAI)

    Example:
        buffer = FinalChunkBuffer()
        async for chunk in buffer.wrap_stream(source_stream):
            yield chunk
    """

    def __init__(self):
        self._last_chunk: Optional[AudioChunk] = None

    async def wrap_stream(
        self,
        source: AsyncIterator[AudioChunk],
    ) -> AsyncIterator[AudioChunk]:
        """Wrap stream, automatically add is_final=True to last chunk"""
        async for chunk in source:
            if self._last_chunk is not None:
                # Emit previous chunk (is_final=False)
                yield self._last_chunk
            # Buffer current chunk
            self._last_chunk = chunk

        # Emit last chunk (is_final=True)
        if self._last_chunk is not None:
            final_chunk = AudioChunk(
                data=self._last_chunk.data,
                index=self._last_chunk.index,
                is_final=True,
                timestamp=self._last_chunk.timestamp,
                metadata=self._last_chunk.metadata,
            )
            yield final_chunk


async def enumerate_chunks(
    source: AsyncIterator[bytes],
    chunk_size: int = 4096,
) -> AsyncIterator[AudioChunk]:
    """Convert byte stream to AudioChunk stream

    Args:
        source: Raw bytes async iterator
        chunk_size: Size of each chunk

    Yields:
        AudioChunk: Indexed audio chunks
    """
    buffer = FinalChunkBuffer()
    index = 0

    async def raw_chunks():
        nonlocal index
        async for data in source:
            # Split large chunks
            for i in range(0, len(data), chunk_size):
                chunk_data = data[i : i + chunk_size]
                if chunk_data:
                    yield AudioChunk(
                        data=chunk_data,
                        index=index,
                        is_final=False,  # Set by buffer
                    )
                    index += 1

    async for chunk in buffer.wrap_stream(raw_chunks()):
        yield chunk
