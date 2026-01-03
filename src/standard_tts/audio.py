"""Standard-TTS Audio Utilities"""
import io
import struct
from typing import Optional, Tuple, Union
from pathlib import Path

from .types import AudioFormat


def detect_format(audio_data: bytes) -> Optional[AudioFormat]:
    """Detect audio format from file signature

    Args:
        audio_data: Raw audio bytes

    Returns:
        AudioFormat if detected, None otherwise
    """
    if len(audio_data) < 12:
        return None

    # MP3: starts with ID3 or 0xFF 0xFB/0xFA/0xF3
    if audio_data[:3] == b"ID3" or (audio_data[0] == 0xFF and (audio_data[1] & 0xE0) == 0xE0):
        return AudioFormat.MP3

    # WAV: starts with RIFF...WAVE
    if audio_data[:4] == b"RIFF" and audio_data[8:12] == b"WAVE":
        return AudioFormat.WAV

    # OGG: starts with OggS
    if audio_data[:4] == b"OggS":
        # Could be OGG Vorbis or Opus
        if b"OpusHead" in audio_data[:100]:
            return AudioFormat.OPUS
        return AudioFormat.OGG

    # FLAC: starts with fLaC
    if audio_data[:4] == b"fLaC":
        return AudioFormat.FLAC

    # AAC/M4A: starts with ftyp or has ADTS header
    if audio_data[4:8] == b"ftyp" or (audio_data[0] == 0xFF and (audio_data[1] & 0xF6) == 0xF0):
        return AudioFormat.AAC

    # WebM: starts with 0x1A 0x45 0xDF 0xA3 (EBML header)
    if audio_data[:4] == b"\x1a\x45\xdf\xa3":
        return AudioFormat.WEBM

    return None


def get_audio_info(audio_data: bytes) -> dict:
    """Get audio metadata

    Args:
        audio_data: Raw audio bytes

    Returns:
        Dict with format, duration (if determinable), sample_rate, channels
    """
    info = {
        "format": None,
        "duration": None,
        "sample_rate": None,
        "channels": None,
        "size": len(audio_data),
    }

    detected_format = detect_format(audio_data)
    if detected_format:
        info["format"] = detected_format.value

    # Parse WAV header for details
    if detected_format == AudioFormat.WAV and len(audio_data) >= 44:
        try:
            # WAV header parsing
            channels = struct.unpack("<H", audio_data[22:24])[0]
            sample_rate = struct.unpack("<I", audio_data[24:28])[0]
            bits_per_sample = struct.unpack("<H", audio_data[34:36])[0]

            info["channels"] = channels
            info["sample_rate"] = sample_rate

            # Find data chunk for duration
            pos = 12
            while pos < len(audio_data) - 8:
                chunk_id = audio_data[pos:pos+4]
                chunk_size = struct.unpack("<I", audio_data[pos+4:pos+8])[0]
                if chunk_id == b"data":
                    # Calculate duration
                    bytes_per_sample = bits_per_sample // 8
                    total_samples = chunk_size // (channels * bytes_per_sample)
                    info["duration"] = total_samples / sample_rate
                    break
                pos += 8 + chunk_size
        except Exception:
            pass

    return info


def estimate_duration(audio_data: bytes, format: AudioFormat) -> float:
    """Estimate audio duration

    Args:
        audio_data: Raw audio bytes
        format: Audio format

    Returns:
        Estimated duration in seconds
    """
    size = len(audio_data)

    # Rough bitrate estimates for common formats
    bitrate_estimates = {
        AudioFormat.MP3: 128000,  # 128 kbps
        AudioFormat.OGG: 128000,
        AudioFormat.OPUS: 64000,   # 64 kbps
        AudioFormat.AAC: 128000,
        AudioFormat.FLAC: 800000,  # Lossless, ~800 kbps average
        AudioFormat.WEBM: 128000,
    }

    if format == AudioFormat.WAV:
        info = get_audio_info(audio_data)
        if info["duration"]:
            return info["duration"]
        # Assume 16-bit stereo at 24kHz
        return size / (24000 * 2 * 2)

    if format == AudioFormat.PCM:
        # Assume 16-bit mono at 24kHz
        return size / (24000 * 2)

    bitrate = bitrate_estimates.get(format, 128000)
    return (size * 8) / bitrate


def pcm_to_wav(
    pcm_data: bytes,
    sample_rate: int = 24000,
    channels: int = 1,
    bits_per_sample: int = 16,
) -> bytes:
    """Convert PCM data to WAV format

    Args:
        pcm_data: Raw PCM audio bytes
        sample_rate: Sample rate in Hz
        channels: Number of audio channels
        bits_per_sample: Bits per sample (8, 16, 24, or 32)

    Returns:
        WAV formatted audio bytes
    """
    byte_rate = sample_rate * channels * (bits_per_sample // 8)
    block_align = channels * (bits_per_sample // 8)
    data_size = len(pcm_data)

    # WAV header
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,  # File size - 8
        b"WAVE",
        b"fmt ",
        16,  # Subchunk1 size
        1,   # Audio format (PCM)
        channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )

    return header + pcm_data


def wav_to_pcm(wav_data: bytes) -> Tuple[bytes, int, int, int]:
    """Extract PCM data from WAV

    Args:
        wav_data: WAV audio bytes

    Returns:
        Tuple of (pcm_data, sample_rate, channels, bits_per_sample)
    """
    if wav_data[:4] != b"RIFF" or wav_data[8:12] != b"WAVE":
        raise ValueError("Not a valid WAV file")

    # Parse header
    channels = struct.unpack("<H", wav_data[22:24])[0]
    sample_rate = struct.unpack("<I", wav_data[24:28])[0]
    bits_per_sample = struct.unpack("<H", wav_data[34:36])[0]

    # Find data chunk
    pos = 12
    while pos < len(wav_data) - 8:
        chunk_id = wav_data[pos:pos+4]
        chunk_size = struct.unpack("<I", wav_data[pos+4:pos+8])[0]
        if chunk_id == b"data":
            pcm_data = wav_data[pos+8:pos+8+chunk_size]
            return pcm_data, sample_rate, channels, bits_per_sample
        pos += 8 + chunk_size

    raise ValueError("No data chunk found in WAV file")


def resample_pcm(
    pcm_data: bytes,
    from_rate: int,
    to_rate: int,
    channels: int = 1,
    bits_per_sample: int = 16,
) -> bytes:
    """Resample PCM audio (simple linear interpolation)

    Args:
        pcm_data: Raw PCM audio bytes
        from_rate: Original sample rate
        to_rate: Target sample rate
        channels: Number of channels
        bits_per_sample: Bits per sample

    Returns:
        Resampled PCM data
    """
    if from_rate == to_rate:
        return pcm_data

    bytes_per_sample = bits_per_sample // 8
    frame_size = channels * bytes_per_sample

    # Parse samples
    if bits_per_sample == 16:
        format_char = "h"
    elif bits_per_sample == 32:
        format_char = "i"
    else:
        format_char = "b"

    num_frames = len(pcm_data) // frame_size
    samples = []

    for i in range(num_frames):
        frame = []
        for ch in range(channels):
            offset = i * frame_size + ch * bytes_per_sample
            value = struct.unpack(f"<{format_char}", pcm_data[offset:offset+bytes_per_sample])[0]
            frame.append(value)
        samples.append(frame)

    # Resample using linear interpolation
    ratio = from_rate / to_rate
    new_num_frames = int(num_frames / ratio)
    new_samples = []

    for i in range(new_num_frames):
        src_pos = i * ratio
        src_idx = int(src_pos)
        frac = src_pos - src_idx

        if src_idx + 1 < num_frames:
            frame = []
            for ch in range(channels):
                val = samples[src_idx][ch] * (1 - frac) + samples[src_idx + 1][ch] * frac
                frame.append(int(val))
            new_samples.append(frame)
        else:
            new_samples.append(samples[src_idx])

    # Pack samples back
    output = b""
    for frame in new_samples:
        for val in frame:
            output += struct.pack(f"<{format_char}", val)

    return output


def convert_sample_width(
    pcm_data: bytes,
    from_bits: int,
    to_bits: int,
    channels: int = 1,
) -> bytes:
    """Convert PCM sample width

    Args:
        pcm_data: Raw PCM audio bytes
        from_bits: Original bits per sample
        to_bits: Target bits per sample
        channels: Number of channels

    Returns:
        Converted PCM data
    """
    if from_bits == to_bits:
        return pcm_data

    from_bytes = from_bits // 8
    to_bytes = to_bits // 8
    frame_size = channels * from_bytes
    num_frames = len(pcm_data) // frame_size

    # Get format chars
    from_fmt = {8: "b", 16: "h", 24: "i", 32: "i"}[from_bits]
    to_fmt = {8: "b", 16: "h", 24: "i", 32: "i"}[to_bits]

    # Scale factor
    from_max = 2 ** (from_bits - 1)
    to_max = 2 ** (to_bits - 1)
    scale = to_max / from_max

    output = b""
    for i in range(num_frames):
        for ch in range(channels):
            offset = i * frame_size + ch * from_bytes

            # Handle 24-bit specially
            if from_bits == 24:
                val = struct.unpack("<i", pcm_data[offset:offset+3] + b"\x00")[0] >> 8
            else:
                val = struct.unpack(f"<{from_fmt}", pcm_data[offset:offset+from_bytes])[0]

            # Scale
            new_val = int(val * scale)

            # Pack
            if to_bits == 24:
                packed = struct.pack("<i", new_val << 8)[:3]
            else:
                packed = struct.pack(f"<{to_fmt}", new_val)
            output += packed

    return output


def split_audio(
    audio_data: bytes,
    chunk_duration: float,
    format: AudioFormat = AudioFormat.WAV,
) -> list:
    """Split audio into chunks (WAV only)

    Args:
        audio_data: Audio bytes
        chunk_duration: Chunk duration in seconds
        format: Audio format (only WAV supported)

    Returns:
        List of audio chunks as bytes
    """
    if format != AudioFormat.WAV:
        raise ValueError("Only WAV format supported for splitting")

    pcm_data, sample_rate, channels, bits = wav_to_pcm(audio_data)
    bytes_per_sample = bits // 8
    frame_size = channels * bytes_per_sample
    bytes_per_second = sample_rate * frame_size
    chunk_bytes = int(chunk_duration * bytes_per_second)

    chunks = []
    for i in range(0, len(pcm_data), chunk_bytes):
        chunk_pcm = pcm_data[i:i+chunk_bytes]
        chunk_wav = pcm_to_wav(chunk_pcm, sample_rate, channels, bits)
        chunks.append(chunk_wav)

    return chunks


def concatenate_audio(
    audio_chunks: list,
    format: AudioFormat = AudioFormat.WAV,
) -> bytes:
    """Concatenate audio chunks (WAV only)

    Args:
        audio_chunks: List of audio bytes
        format: Audio format (only WAV supported)

    Returns:
        Concatenated audio bytes
    """
    if format != AudioFormat.WAV:
        raise ValueError("Only WAV format supported for concatenation")

    if not audio_chunks:
        return b""

    # Get format from first chunk
    _, sample_rate, channels, bits = wav_to_pcm(audio_chunks[0])

    # Extract and concatenate PCM data
    all_pcm = b""
    for chunk in audio_chunks:
        pcm, _, _, _ = wav_to_pcm(chunk)
        all_pcm += pcm

    return pcm_to_wav(all_pcm, sample_rate, channels, bits)
