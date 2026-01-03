"""Standard-TTS Command Line Interface"""
import argparse
import sys
import json
import asyncio
from pathlib import Path
from typing import Optional, List

from ..tts import TTS, engines, engine_info
from ..types import AudioFormat


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser"""
    parser = argparse.ArgumentParser(
        prog="standard-tts",
        description="Unified Text-to-Speech CLI supporting multiple engines",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic synthesis
  standard-tts "Hello world" -o output.mp3

  # Use specific engine and voice
  standard-tts "Hello" -e openai -v alloy -o output.mp3

  # Adjust speed
  standard-tts "Hello" -s 1.5 -o fast.mp3

  # Batch convert from file
  standard-tts -f input.txt -o output.mp3

  # List available engines
  standard-tts --list-engines

  # List voices for an engine
  standard-tts --list-voices -e edge-tts
        """,
    )

    # Positional argument
    parser.add_argument(
        "text",
        nargs="?",
        help="Text to synthesize (or use -f for file input)",
    )

    # Output options
    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output file path (required for synthesis)",
    )
    parser.add_argument(
        "-f", "--file",
        type=str,
        help="Input text file path",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["mp3", "wav", "ogg", "opus", "flac", "aac", "pcm"],
        default="mp3",
        help="Output audio format (default: mp3)",
    )

    # Engine options
    parser.add_argument(
        "-e", "--engine",
        type=str,
        default="edge-tts",
        help="TTS engine to use (default: edge-tts)",
    )
    parser.add_argument(
        "-v", "--voice",
        type=str,
        help="Voice ID to use",
    )
    parser.add_argument(
        "-s", "--speed",
        type=float,
        default=1.0,
        help="Speech rate (0.25-4.0, default: 1.0)",
    )
    parser.add_argument(
        "--pitch",
        type=float,
        help="Pitch adjustment (engine-dependent)",
    )

    # Authentication
    parser.add_argument(
        "--api-key",
        type=str,
        help="API key for cloud engines",
    )
    parser.add_argument(
        "--region",
        type=str,
        help="Region for Azure TTS",
    )

    # List options
    parser.add_argument(
        "--list-engines",
        action="store_true",
        help="List available TTS engines",
    )
    parser.add_argument(
        "--list-voices",
        action="store_true",
        help="List available voices for the selected engine",
    )
    parser.add_argument(
        "--language",
        type=str,
        help="Filter voices by language (e.g., en, zh-CN)",
    )
    parser.add_argument(
        "--gender",
        type=str,
        choices=["male", "female", "neutral"],
        help="Filter voices by gender",
    )

    # Engine info
    parser.add_argument(
        "--engine-info",
        action="store_true",
        help="Show detailed engine capabilities",
    )

    # Output control
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress progress output",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results in JSON format",
    )

    # Batch options
    parser.add_argument(
        "--batch",
        type=str,
        help="Batch mode: directory or glob pattern of input files",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        help="Output directory for batch mode",
    )

    # Cache options
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable caching",
    )
    parser.add_argument(
        "--cache-dir",
        type=str,
        help="Cache directory path",
    )

    return parser


def list_engines_cmd(args: argparse.Namespace) -> int:
    """List available engines"""
    engine_list = engines()

    if args.json:
        print(json.dumps({"engines": engine_list}, indent=2))
    else:
        print("Available TTS Engines:")
        print("-" * 40)
        for name in engine_list:
            try:
                info = engine_info(name)
                print(f"  {name:<15} [{info.type}] {'✓ streaming' if info.streaming else ''}")
            except Exception:
                print(f"  {name:<15} [unavailable]")

    return 0


def list_voices_cmd(args: argparse.Namespace) -> int:
    """List available voices"""
    try:
        config = {}
        if args.api_key:
            config["api_key"] = args.api_key
        if args.region:
            config["region"] = args.region

        tts = TTS(args.engine, **config)
        voices = tts.list_voices(language=args.language, gender=args.gender)

        if args.json:
            voice_data = [
                {
                    "id": v.id,
                    "name": v.name,
                    "language": v.language,
                    "gender": v.gender,
                }
                for v in voices
            ]
            print(json.dumps({"voices": voice_data}, indent=2))
        else:
            print(f"Available voices for {args.engine}:")
            print("-" * 60)
            for v in voices:
                gender_str = f"[{v.gender}]" if v.gender else ""
                print(f"  {v.id:<30} {v.language:<10} {gender_str}")
            print(f"\nTotal: {len(voices)} voices")

    except Exception as e:
        print(f"Error listing voices: {e}", file=sys.stderr)
        return 1

    return 0


def engine_info_cmd(args: argparse.Namespace) -> int:
    """Show engine information"""
    try:
        info = engine_info(args.engine)

        if args.json:
            print(json.dumps({
                "name": info.name,
                "type": info.type,
                "streaming": info.streaming,
                "voice_cloning": info.voice_cloning,
                "ssml_support": info.ssml_support,
                "word_timestamps": info.word_timestamps,
                "speed_control": info.speed_control,
                "speed_range": info.speed_range,
                "pitch_support": info.pitch_support,
                "pitch_range": info.pitch_range,
                "output_formats": [f.value for f in info.output_formats] if info.output_formats else None,
                "sample_rates": info.sample_rates,
                "max_text_length": info.max_text_length,
            }, indent=2))
        else:
            print(f"Engine: {info.name}")
            print("-" * 40)
            print(f"  Type:            {info.type}")
            print(f"  Streaming:       {'Yes' if info.streaming else 'No'}")
            print(f"  Voice Cloning:   {'Yes' if info.voice_cloning else 'No'}")
            print(f"  SSML Support:    {'Yes' if info.ssml_support else 'No'}")
            print(f"  Word Timestamps: {'Yes' if info.word_timestamps else 'No'}")
            print(f"  Speed Control:   {'Yes' if info.speed_control else 'No'}")
            if info.speed_range:
                print(f"  Speed Range:     {info.speed_range[0]} - {info.speed_range[1]}")
            print(f"  Pitch Support:   {'Yes' if info.pitch_support else 'No'}")
            if info.pitch_range:
                print(f"  Pitch Range:     {info.pitch_range[0]} - {info.pitch_range[1]}")
            if info.output_formats:
                formats = [f.value for f in info.output_formats]
                print(f"  Output Formats:  {', '.join(formats)}")
            if info.sample_rates:
                print(f"  Sample Rates:    {', '.join(map(str, info.sample_rates))}")
            if info.max_text_length:
                print(f"  Max Text Length: {info.max_text_length}")

    except Exception as e:
        print(f"Error getting engine info: {e}", file=sys.stderr)
        return 1

    return 0


def synthesize_cmd(args: argparse.Namespace) -> int:
    """Synthesize speech"""
    # Get text
    text = args.text
    if args.file:
        try:
            text = Path(args.file).read_text(encoding="utf-8")
        except Exception as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            return 1

    if not text:
        print("Error: No text provided. Use positional argument or -f/--file", file=sys.stderr)
        return 1

    if not args.output:
        print("Error: Output file required. Use -o/--output", file=sys.stderr)
        return 1

    # Build config
    config = {}
    if args.api_key:
        config["api_key"] = args.api_key
    if args.region:
        config["region"] = args.region

    try:
        tts = TTS(args.engine, **config)

        # Get default voice if not specified
        voice = args.voice
        if not voice:
            voices = tts.list_voices()
            if voices:
                voice = voices[0].id
                if not args.quiet:
                    print(f"Using default voice: {voice}")
            else:
                print("Error: No voices available and no voice specified", file=sys.stderr)
                return 1

        # Get audio format
        format_map = {
            "mp3": AudioFormat.MP3,
            "wav": AudioFormat.WAV,
            "ogg": AudioFormat.OGG,
            "opus": AudioFormat.OPUS,
            "flac": AudioFormat.FLAC,
            "aac": AudioFormat.AAC,
            "pcm": AudioFormat.PCM,
        }
        output_format = format_map.get(args.format, AudioFormat.MP3)

        if not args.quiet:
            print(f"Synthesizing with {args.engine}...")

        # Synthesize
        kwargs = {"speed": args.speed, "output_format": output_format}
        if args.pitch is not None:
            kwargs["pitch"] = args.pitch

        result = tts.synthesize(text, voice, **kwargs)

        # Save
        output_path = Path(args.output)
        result.save(output_path)

        if args.json:
            print(json.dumps({
                "success": True,
                "output": str(output_path),
                "format": result.format.value,
                "duration": result.duration,
                "size": len(result.audio),
            }, indent=2))
        elif not args.quiet:
            print(f"Saved to: {output_path}")
            print(f"Duration: {result.duration:.2f}s")
            print(f"Size: {len(result.audio) / 1024:.1f} KB")

    except Exception as e:
        if args.json:
            print(json.dumps({"success": False, "error": str(e)}, indent=2))
        else:
            print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


def batch_cmd(args: argparse.Namespace) -> int:
    """Batch synthesis"""
    import glob

    # Find input files
    if Path(args.batch).is_dir():
        pattern = str(Path(args.batch) / "*.txt")
    else:
        pattern = args.batch

    input_files = glob.glob(pattern)
    if not input_files:
        print(f"No files found matching: {pattern}", file=sys.stderr)
        return 1

    # Prepare output directory
    output_dir = Path(args.output_dir) if args.output_dir else Path(".")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build config
    config = {}
    if args.api_key:
        config["api_key"] = args.api_key
    if args.region:
        config["region"] = args.region

    try:
        tts = TTS(args.engine, **config)

        # Get voice
        voice = args.voice
        if not voice:
            voices = tts.list_voices()
            if voices:
                voice = voices[0].id
            else:
                print("Error: No voices available", file=sys.stderr)
                return 1

        # Get audio format
        format_map = {
            "mp3": AudioFormat.MP3,
            "wav": AudioFormat.WAV,
            "ogg": AudioFormat.OGG,
            "opus": AudioFormat.OPUS,
            "flac": AudioFormat.FLAC,
            "aac": AudioFormat.AAC,
            "pcm": AudioFormat.PCM,
        }
        output_format = format_map.get(args.format, AudioFormat.MP3)

        results = []
        for i, input_file in enumerate(input_files, 1):
            input_path = Path(input_file)
            output_path = output_dir / f"{input_path.stem}.{args.format}"

            if not args.quiet:
                print(f"[{i}/{len(input_files)}] {input_path.name} -> {output_path.name}")

            try:
                text = input_path.read_text(encoding="utf-8")
                result = tts.synthesize(
                    text, voice,
                    speed=args.speed,
                    output_format=output_format,
                )
                result.save(output_path)
                results.append({"file": str(output_path), "success": True})
            except Exception as e:
                results.append({"file": str(input_path), "success": False, "error": str(e)})
                if not args.quiet:
                    print(f"  Error: {e}")

        if args.json:
            print(json.dumps({"results": results}, indent=2))
        elif not args.quiet:
            success = sum(1 for r in results if r["success"])
            print(f"\nCompleted: {success}/{len(results)} files")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


def cli(args: Optional[List[str]] = None) -> int:
    """Main CLI entry point"""
    parser = create_parser()
    parsed = parser.parse_args(args)

    # Handle list commands
    if parsed.list_engines:
        return list_engines_cmd(parsed)

    if parsed.list_voices:
        return list_voices_cmd(parsed)

    if parsed.engine_info:
        return engine_info_cmd(parsed)

    # Handle batch mode
    if parsed.batch:
        return batch_cmd(parsed)

    # Handle synthesis
    if parsed.text or parsed.file:
        return synthesize_cmd(parsed)

    # No command specified
    parser.print_help()
    return 0


def main() -> None:
    """Main entry point"""
    sys.exit(cli())


if __name__ == "__main__":
    main()
