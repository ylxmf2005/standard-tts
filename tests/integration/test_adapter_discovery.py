"""Integration tests for adapter discovery and registration.

Tests the plugin system and verifies all adapters can be discovered
and instantiated correctly.
"""

import pytest
from unittest.mock import patch, MagicMock


class TestAdapterDiscovery:
    """Test adapter discovery via entry points."""

    def test_discover_adapters_returns_dict(self):
        """discover_adapters should return a dictionary of adapters."""
        from standard_tts.adapters import discover_adapters

        adapters = discover_adapters()
        assert isinstance(adapters, dict)

    def test_available_engines_returns_list(self):
        """available_engines should return list of engine names."""
        from standard_tts.adapters import available_engines

        engines = available_engines()
        assert isinstance(engines, list)

    def test_get_adapter_with_valid_engine(self):
        """get_adapter should return adapter class for valid engine."""
        from standard_tts.adapters import get_adapter, discover_adapters

        # First discover what's available
        adapters = discover_adapters()
        if adapters:
            engine_name = list(adapters.keys())[0]
            adapter_class = get_adapter(engine_name)
            assert adapter_class is not None

    def test_get_adapter_with_invalid_engine(self):
        """get_adapter should raise ValueError for invalid engine."""
        from standard_tts.adapters import get_adapter

        with pytest.raises(ValueError, match="Unknown engine"):
            get_adapter("nonexistent_engine_xyz")

    def test_register_adapter(self):
        """register_adapter should add adapter to registry."""
        from standard_tts.adapters import register_adapter, get_adapter, clear_cache
        from standard_tts import BaseAdapter

        # Create a mock adapter
        class MockAdapter(BaseAdapter):
            ENGINE_NAME = "mock_test"

            def synthesize(self, text, voice, **kwargs):
                pass

            def list_voices(self, **kwargs):
                return []

        # Register it
        register_adapter("mock_test", MockAdapter)

        # Should be retrievable
        adapter = get_adapter("mock_test")
        assert adapter == MockAdapter

        # Cleanup
        clear_cache()


class TestOpenAIAdapter:
    """Test OpenAI adapter integration."""

    def test_openai_adapter_import(self):
        """OpenAI adapter should be importable."""
        try:
            from standard_tts_openai import OpenAIAdapter
            assert OpenAIAdapter is not None
            assert OpenAIAdapter.ENGINE_NAME == "openai"
        except ImportError:
            pytest.skip("OpenAI adapter package not installed")

    def test_openai_adapter_capabilities(self):
        """OpenAI adapter should have correct capabilities."""
        try:
            from standard_tts_openai import OpenAIAdapter

            caps = OpenAIAdapter.CAPABILITIES
            assert caps.name == "openai"
            assert caps.type == "cloud"
            assert caps.streaming is True
            assert caps.speed_control is True
            assert caps.speed_range == (0.25, 4.0)
        except ImportError:
            pytest.skip("OpenAI adapter package not installed")

    def test_openai_adapter_voices(self):
        """OpenAI adapter should have voice definitions."""
        try:
            from standard_tts_openai import OpenAIAdapter

            assert hasattr(OpenAIAdapter, "VOICES")
            voices = OpenAIAdapter.VOICES
            # Should have at least the original 6 voices
            assert "alloy" in voices
            assert "nova" in voices
            assert "echo" in voices
        except ImportError:
            pytest.skip("OpenAI adapter package not installed")

    def test_openai_adapter_instantiation(self):
        """OpenAI adapter should instantiate with API key."""
        try:
            from standard_tts_openai import OpenAIAdapter

            adapter = OpenAIAdapter(api_key="test-key-123")
            assert adapter is not None
            assert adapter.api_key == "test-key-123"
        except ImportError:
            pytest.skip("OpenAI adapter package not installed")


class TestAzureAdapter:
    """Test Azure adapter integration."""

    def test_azure_adapter_import(self):
        """Azure adapter should be importable."""
        try:
            from standard_tts_azure import AzureAdapter
            assert AzureAdapter is not None
            assert AzureAdapter.ENGINE_NAME == "azure"
        except ImportError:
            pytest.skip("Azure adapter package not installed")

    def test_azure_adapter_capabilities(self):
        """Azure adapter should have correct capabilities."""
        try:
            from standard_tts_azure import AzureAdapter

            caps = AzureAdapter.CAPABILITIES
            assert caps.name == "azure"
            assert caps.type == "cloud"
            assert caps.ssml_support is True
            assert caps.speed_control is True
            assert caps.pitch_support is True
        except ImportError:
            pytest.skip("Azure adapter package not installed")

    def test_azure_adapter_instantiation(self):
        """Azure adapter should instantiate with credentials."""
        try:
            from standard_tts_azure import AzureAdapter

            adapter = AzureAdapter(
                subscription_key="test-key-123",
                region="eastus"
            )
            assert adapter is not None
        except ImportError:
            pytest.skip("Azure adapter package not installed")


class TestSherpaOnnxAdapter:
    """Test Sherpa-ONNX adapter integration."""

    def test_sherpa_onnx_adapter_import(self):
        """Sherpa-ONNX adapter should be importable."""
        try:
            from standard_tts_sherpa_onnx import SherpaOnnxAdapter
            assert SherpaOnnxAdapter is not None
            assert SherpaOnnxAdapter.ENGINE_NAME == "sherpa-onnx"
        except ImportError:
            pytest.skip("Sherpa-ONNX adapter package not installed")

    def test_sherpa_onnx_adapter_capabilities(self):
        """Sherpa-ONNX adapter should have correct capabilities."""
        try:
            from standard_tts_sherpa_onnx import SherpaOnnxAdapter

            caps = SherpaOnnxAdapter.CAPABILITIES
            assert caps.name == "sherpa-onnx"
            assert caps.type == "local"
            assert caps.streaming is False  # Local inference
            assert caps.voice_cloning is False
        except ImportError:
            pytest.skip("Sherpa-ONNX adapter package not installed")


class TestCrossAdapterCompatibility:
    """Test that all adapters follow the same interface."""

    def get_available_adapters(self):
        """Get all available adapter classes."""
        adapters = []

        try:
            from standard_tts_openai import OpenAIAdapter
            adapters.append(("openai", OpenAIAdapter))
        except ImportError:
            pass

        try:
            from standard_tts_azure import AzureAdapter
            adapters.append(("azure", AzureAdapter))
        except ImportError:
            pass

        try:
            from standard_tts_sherpa_onnx import SherpaOnnxAdapter
            adapters.append(("sherpa-onnx", SherpaOnnxAdapter))
        except ImportError:
            pass

        return adapters

    def test_all_adapters_have_engine_name(self):
        """All adapters should define ENGINE_NAME."""
        adapters = self.get_available_adapters()

        if not adapters:
            pytest.skip("No adapters installed")

        for name, adapter_class in adapters:
            assert hasattr(adapter_class, "ENGINE_NAME")
            assert adapter_class.ENGINE_NAME == name

    def test_all_adapters_have_capabilities(self):
        """All adapters should define CAPABILITIES."""
        adapters = self.get_available_adapters()

        if not adapters:
            pytest.skip("No adapters installed")

        for name, adapter_class in adapters:
            assert hasattr(adapter_class, "CAPABILITIES")
            caps = adapter_class.CAPABILITIES
            assert caps.name == name
            assert caps.type in ("cloud", "local", "hybrid")

    def test_all_adapters_have_synthesize_method(self):
        """All adapters should implement synthesize method."""
        adapters = self.get_available_adapters()

        if not adapters:
            pytest.skip("No adapters installed")

        for name, adapter_class in adapters:
            assert hasattr(adapter_class, "synthesize")
            assert callable(getattr(adapter_class, "synthesize"))

    def test_all_adapters_have_list_voices_method(self):
        """All adapters should implement list_voices method."""
        adapters = self.get_available_adapters()

        if not adapters:
            pytest.skip("No adapters installed")

        for name, adapter_class in adapters:
            assert hasattr(adapter_class, "list_voices")
            assert callable(getattr(adapter_class, "list_voices"))
