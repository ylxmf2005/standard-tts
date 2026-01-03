#!/usr/bin/env python3
"""Export adapter metadata to JSON for VitePress docs."""

import json
import sys
from pathlib import Path

# Add src to path
SRC_PATH = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC_PATH))

from standard_tts.adapters import BUILTIN_ADAPTERS


def export_adapters():
    """Export adapter capabilities and metadata."""
    adapters = {}

    for name, (module_path, class_name, dependency) in BUILTIN_ADAPTERS.items():
        adapter_info = {
            "name": name,
            "module": module_path,
            "class": class_name,
            "dependency": dependency,
            "capabilities": None,
            "voices": None,
        }

        # Try to load adapter and extract capabilities
        try:
            module = __import__(module_path, fromlist=[class_name])
            adapter_class = getattr(module, class_name)

            # Extract capabilities
            if hasattr(adapter_class, "CAPABILITIES"):
                caps = adapter_class.CAPABILITIES
                adapter_info["capabilities"] = {
                    "type": caps.type,
                    "streaming": caps.streaming,
                    "voice_cloning": caps.voice_cloning,
                    "ssml_support": caps.ssml_support,
                    "speed_control": caps.speed_control,
                    "speed_range": list(caps.speed_range) if caps.speed_range else None,
                    "pitch_support": caps.pitch_support,
                    "output_formats": [f.value for f in caps.output_formats],
                    "sample_rates": caps.sample_rates,
                    "max_text_length": caps.max_text_length,
                }

            # Extract static voices if available
            if hasattr(adapter_class, "VOICES"):
                voices = adapter_class.VOICES
                adapter_info["voices"] = [
                    {
                        "id": v.id,
                        "name": v.name,
                        "language": v.language,
                        "gender": v.gender,
                    }
                    for v in voices.values()
                ]

        except Exception as e:
            # Adapter requires dependencies, skip detailed info
            adapter_info["error"] = str(e)

        adapters[name] = adapter_info

    return adapters


def main():
    output_path = Path(__file__).parent.parent / "docs" / ".vitepress" / "data" / "adapters.json"

    data = {
        "adapters": export_adapters(),
        "generated": True,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)

    print(f"Exported adapter data to {output_path}")


if __name__ == "__main__":
    main()
