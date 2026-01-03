"""Test configuration"""
import pytest
import sys
from pathlib import Path

# Add src directory to path
src_path = Path(__file__).parent.parent / "packages" / "core" / "src"
sys.path.insert(0, str(src_path))
