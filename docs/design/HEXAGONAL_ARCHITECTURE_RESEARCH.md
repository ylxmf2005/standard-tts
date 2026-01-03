# Hexagonal Architecture Research Report for Standard-TTS

**Research Date:** 2025-12-13
**Subject:** Hexagonal Architecture (Ports and Adapters) Pattern Analysis for TTS Library

---

## Table of Contents
1. [Executive Summary](#executive-summary)
2. [Core Concepts](#core-concepts)
3. [Mapping to TTS Domain](#mapping-to-tts-domain)
4. [Python Implementation](#python-implementation)
5. [Advantages and Disadvantages](#advantages-and-disadvantages)
6. [Comparison with Current Architecture](#comparison-with-current-architecture)
7. [Implementation Example](#implementation-example)
8. [Recommendations](#recommendations)
9. [References](#references)

---

## Executive Summary

Hexagonal Architecture (also known as Ports and Adapters) is an architectural pattern created by Alistair Cockburn in 2005. It aims to create loosely coupled application components that can be easily connected to their software environment by means of ports and adapters. The pattern's primary goal is to **isolate the core business logic from external dependencies** such as databases, APIs, frameworks, and user interfaces.

### Key Findings for Standard-TTS:
- **Strong alignment**: Current standard-tts adapter pattern already reflects hexagonal principles
- **Primary ports**: CLI, Python API, SDK interfaces (driving adapters)
- **Secondary ports**: TTS engine providers, cache systems, audio storage (driven adapters)
- **Benefits**: Enhanced testability, vendor independence, clear contracts
- **Considerations**: Additional abstraction layers, increased complexity for simple use cases

---

## Core Concepts

### 1. What is Hexagonal Architecture?

Hexagonal Architecture structures applications so that:
- **Core business logic** is isolated in the center (the hexagon)
- **Ports** define interfaces for communication with the outside world
- **Adapters** implement these ports for specific technologies

The hexagonal shape was chosen not to suggest six specific ports, but to **leave enough space** to represent the different interfaces needed between the component and the external world ([Alistair Cockburn's Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture)).

### 2. Ports vs Adapters

#### Ports
**Definition**: Ports are interfaces that define contracts for communication between the application core and external systems.

**Two Types:**
- **Primary (Driving) Ports**: Define operations the application exposes to external actors (use cases/application services)
- **Secondary (Driven) Ports**: Define operations the application needs from external services (repository interfaces, external API interfaces)

#### Adapters
**Definition**: Adapters are concrete implementations that translate between the language of the domain and the language of infrastructure.

**Two Types:**
- **Primary (Driving) Adapters**: Initiate interactions with the application (REST APIs, CLI, GUI, test frameworks)
- **Secondary (Driven) Adapters**: React to application needs (database adapters, HTTP clients, message queue publishers)

**Key Principle**:
> "A driver adapter depends on the hexagon (it uses a driver port interface). A driven adapter depends on the hexagon (it implements a driven port interface)."
>
> — [Hexagonal Architecture - Ports and Adapters Pattern](https://jmgarridopaz.github.io/content/hexagonalarchitecture.html)

### 3. Primary vs Secondary Ports

| Aspect | Primary (Driving) Ports | Secondary (Driven) Ports |
|--------|-------------------------|--------------------------|
| **Direction** | External → Application | Application → External |
| **Purpose** | Expose use cases | Access external resources |
| **Dependency** | Adapter depends on port | Application depends on port interface |
| **Implementation** | In application core | In adapter (outside core) |
| **Examples** | REST API endpoints, CLI commands | Database repositories, HTTP clients |

**Dependency Flow:**
```
Primary Adapter → Primary Port → Use Case → Secondary Port ← Secondary Adapter
```

### 4. How This Differs from Clean Architecture

While both architectures share similar goals (separation of concerns, dependency inversion, testability), there are key differences:

| Aspect | Hexagonal Architecture | Clean Architecture |
|--------|------------------------|-------------------|
| **Origin** | Alistair Cockburn (2005) | Robert C. Martin (2011) |
| **Structure** | Hexagonal, flat | Circular, layered |
| **Layers** | Domain + Application merged | 4 layers (Entities, Use Cases, Interface Adapters, Frameworks) |
| **Dependencies** | Bidirectional, dynamic | Inward, static |
| **Internal Structure** | Open/flexible | Prescriptive (Entity vs Use Case separation) |
| **Focus** | External integration | Internal structure + external integration |

**Key Insight:**
> "Clean architecture has a circular and hierarchical shape with inward and static dependencies, whereas hexagonal architecture has a polygonal and flat structure with bidirectional and dynamic dependencies."
>
> — [Hexagonal vs. Clean Architecture](https://medium.com/@araxis/hexagonal-vs-clean-architecture-b11a6833136e)

**Flexibility:**
Hexagonal Architecture is more flexible for technology integration, while Clean Architecture provides more structure for internal organization ([Clean vs Hexagonal Architecture: Scalability](https://medium.com/backend-forge/clean-architecture-vs-hexagonal-which-one-scales-better-02e098949299)).

---

## Mapping to TTS Domain

### 1. Primary Ports (Driving)

Primary ports represent **how users interact with the TTS system**:

#### Port Interface Example (Python Protocol):
```python
from typing import Protocol, List, AsyncIterator, Optional
from standard_tts.types import AudioResult, AudioChunk, Voice, AudioFormat

class TTSSynthesisPort(Protocol):
    """Primary port for TTS synthesis operations"""

    def synthesize(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        **kwargs
    ) -> AudioResult:
        """Synchronous synthesis"""
        ...

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **kwargs
    ) -> AsyncIterator[AudioChunk]:
        """Streaming synthesis"""
        ...

class TTSVoiceDiscoveryPort(Protocol):
    """Primary port for voice listing operations"""

    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None
    ) -> List[Voice]:
        """List available voices"""
        ...
```

#### Primary Adapters (Implementation):
1. **CLI Adapter** (`standard_tts.cli`)
   - Converts command-line arguments to port method calls
   - Handles output formatting (save to file, stdout)

2. **Python SDK Adapter** (`TTS` class)
   - Provides Pythonic interface
   - Manages configuration and initialization

3. **REST API Adapter** (future)
   - HTTP request/response handling
   - JSON serialization

4. **Test Adapter**
   - Automated testing framework
   - Mock implementations

### 2. Secondary Ports (Driven)

Secondary ports represent **dependencies the TTS application needs**:

#### Port Interface Example:
```python
from typing import Protocol, List, Optional, Union
from pathlib import Path

class TTSEnginePort(Protocol):
    """Secondary port for TTS engine integration"""

    def synthesize_audio(
        self,
        text: str,
        voice: str,
        **params
    ) -> bytes:
        """Generate audio from text"""
        ...

    def get_available_voices(
        self,
        language: Optional[str] = None
    ) -> List[Voice]:
        """Retrieve voice catalog"""
        ...

class AudioStoragePort(Protocol):
    """Secondary port for audio persistence"""

    def save(self, audio_data: bytes, path: Path) -> None:
        """Save audio to storage"""
        ...

    def load(self, path: Path) -> bytes:
        """Load audio from storage"""
        ...

class CachePort(Protocol):
    """Secondary port for caching"""

    def get(
        self,
        key: str,
        engine: str,
        voice: str
    ) -> Optional[AudioResult]:
        """Retrieve cached result"""
        ...

    def set(
        self,
        key: str,
        engine: str,
        voice: str,
        result: AudioResult
    ) -> None:
        """Store result in cache"""
        ...

class VoiceCloningPort(Protocol):
    """Secondary port for voice cloning services"""

    def clone(
        self,
        audio: Union[bytes, Path],
        name: str,
        **params
    ) -> Voice:
        """Clone voice from audio sample"""
        ...
```

#### Secondary Adapters (Implementation):
1. **TTS Engine Adapters**
   - `OpenAIAdapter` (implements `TTSEnginePort`)
   - `AzureAdapter` (implements `TTSEnginePort`)
   - `EdgeTTSAdapter` (implements `TTSEnginePort`)
   - Each adapter translates generic port calls to engine-specific APIs

2. **Cache Adapters**
   - `MemoryCacheAdapter` (in-memory caching)
   - `RedisCacheAdapter` (distributed caching)
   - `FileSystemCacheAdapter` (persistent caching)

3. **Storage Adapters**
   - `LocalFileSystemAdapter` (local disk storage)
   - `S3StorageAdapter` (cloud storage)
   - `BlobStorageAdapter` (Azure Blob Storage)

### 3. TTS Adapter Wrapping Architecture

In Hexagonal Architecture, **adapters wrap different TTS providers**:

```
┌─────────────────────────────────────────────────────────────┐
│                     PRIMARY ADAPTERS                        │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌─────────┐ │
│  │   CLI    │   │ Python   │   │  REST    │   │  Tests  │ │
│  │ Adapter  │   │   SDK    │   │   API    │   │ Adapter │ │
│  └────┬─────┘   └────┬─────┘   └────┬─────┘   └────┬────┘ │
└───────┼──────────────┼──────────────┼──────────────┼───────┘
        │              │              │              │
        └──────────────┴──────────────┴──────────────┘
                            ▼
        ┌────────────────────────────────────────────────────┐
        │           APPLICATION CORE (HEXAGON)               │
        │                                                    │
        │  ┌──────────────────────────────────────────────┐ │
        │  │         Use Cases / Services                 │ │
        │  │  - SynthesizeTextUseCase                     │ │
        │  │  - ListVoicesUseCase                         │ │
        │  │  - CloneVoiceUseCase                         │ │
        │  └──────────────────────────────────────────────┘ │
        │                                                    │
        │  ┌──────────────────────────────────────────────┐ │
        │  │      Domain Models / Entities                │ │
        │  │  - AudioResult, Voice, AudioChunk            │ │
        │  │  - EngineCapabilities                        │ │
        │  └──────────────────────────────────────────────┘ │
        │                                                    │
        │  ┌──────────────────────────────────────────────┐ │
        │  │         Secondary Ports (Interfaces)         │ │
        │  │  - TTSEnginePort                             │ │
        │  │  - CachePort                                 │ │
        │  │  - AudioStoragePort                          │ │
        │  └──────────────────────────────────────────────┘ │
        └────────────────────────────────────────────────────┘
                            ▼
        ┌────────────────────────────────────────────────────┐
        │              SECONDARY ADAPTERS                    │
        │                                                    │
        │  ┌──────────────────────────────────────────────┐ │
        │  │         TTS Engine Adapters                  │ │
        │  │  OpenAI │ Azure │ Google │ ElevenLabs │ Edge│ │
        │  └──────────────────────────────────────────────┘ │
        │                                                    │
        │  ┌──────────────────────────────────────────────┐ │
        │  │         Infrastructure Adapters              │ │
        │  │  Cache │ FileSystem │ S3 │ Redis │ Database │ │
        │  └──────────────────────────────────────────────┘ │
        └────────────────────────────────────────────────────┘
```

**Key Points:**
- **Primary adapters** convert external requests into domain operations
- **Application core** contains all business logic (parameter normalization, validation, exception handling)
- **Secondary adapters** implement integration with external TTS engines and infrastructure
- **Dependencies flow inward**: Adapters depend on ports, not vice versa

---

## Python Implementation

### 1. Using Protocol Classes for Ports

Python's `Protocol` class (from `typing` module since Python 3.8) provides **structural subtyping**, making it ideal for defining ports in Hexagonal Architecture.

#### Why Protocol Over ABC?
- **No explicit inheritance required**: Adapters don't need to inherit from ports
- **Structural typing**: If it implements the methods, it satisfies the protocol
- **Better flexibility**: More Pythonic and less rigid than abstract base classes
- **IDE support**: Type checkers (mypy, pyright) understand protocols

#### Example Port Definition:
```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class TTSEnginePort(Protocol):
    """Port for TTS engine integration (structural typing)"""

    engine_name: str
    capabilities: EngineCapabilities

    def synthesize(
        self,
        text: str,
        voice: str,
        **params
    ) -> AudioResult:
        """Generate audio from text"""
        ...

    def list_voices(self, language: Optional[str] = None) -> List[Voice]:
        """List available voices"""
        ...
```

#### Adapter Implementation (No Inheritance Needed):
```python
class OpenAIAdapter:
    """Adapter for OpenAI TTS - automatically satisfies TTSEnginePort"""

    engine_name = "openai"
    capabilities = EngineCapabilities(
        name="openai",
        type="cloud",
        streaming=True,
        speed_control=True,
        # ...
    )

    def __init__(self, api_key: str):
        self.client = openai.Client(api_key=api_key)

    def synthesize(
        self,
        text: str,
        voice: str,
        **params
    ) -> AudioResult:
        response = self.client.audio.speech.create(
            model=params.get("model", "tts-1"),
            voice=voice,
            input=text,
            speed=params.get("speed", 1.0)
        )
        return AudioResult(
            audio=response.content,
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=len(response.content) / 24000 / 2
        )

    def list_voices(self, language: Optional[str] = None) -> List[Voice]:
        # OpenAI has fixed voice list
        voices = [
            Voice(id="alloy", name="Alloy", engine="openai", language="en"),
            Voice(id="echo", name="Echo", engine="openai", language="en"),
            # ...
        ]
        if language:
            voices = [v for v in voices if v.language.startswith(language)]
        return voices
```

**Type Checking:**
```python
def use_tts_engine(engine: TTSEnginePort) -> AudioResult:
    """Function that accepts any adapter satisfying TTSEnginePort"""
    return engine.synthesize("Hello world", "alloy")

# Works without explicit inheritance
adapter = OpenAIAdapter(api_key="sk-...")
result = use_tts_engine(adapter)  # Type checker approves!

# Runtime checking
assert isinstance(adapter, TTSEnginePort)  # True with @runtime_checkable
```

### 2. Adapter Composition and Injection

#### Dependency Injection Pattern:
```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class TTSService:
    """Use case / Application service with injected dependencies"""

    engine_adapter: TTSEnginePort
    cache_adapter: CachePort
    storage_adapter: Optional[AudioStoragePort] = None

    def synthesize_with_caching(
        self,
        text: str,
        voice: str,
        **params
    ) -> AudioResult:
        """Use case: Synthesize with automatic caching"""

        # Check cache first
        cached = self.cache_adapter.get(text, self.engine_adapter.engine_name, voice)
        if cached:
            return cached

        # Synthesize using engine adapter
        result = self.engine_adapter.synthesize(text, voice, **params)

        # Cache the result
        self.cache_adapter.set(text, self.engine_adapter.engine_name, voice, result)

        # Optionally persist to storage
        if self.storage_adapter:
            self.storage_adapter.save(result.audio, Path(f"{voice}_{text[:10]}.mp3"))

        return result
```

#### Manual Composition (Simple):
```python
# Compose the application
engine = OpenAIAdapter(api_key="sk-...")
cache = MemoryCacheAdapter()
storage = LocalFileSystemAdapter(base_path=Path("/tmp/tts"))

service = TTSService(
    engine_adapter=engine,
    cache_adapter=cache,
    storage_adapter=storage
)

# Use the service
result = service.synthesize_with_caching("Hello world", "alloy")
```

#### Factory Pattern (Medium Complexity):
```python
class TTSServiceFactory:
    """Factory for creating configured TTS services"""

    @staticmethod
    def create(
        engine_name: str,
        cache_type: str = "memory",
        **engine_config
    ) -> TTSService:
        # Create engine adapter
        if engine_name == "openai":
            engine = OpenAIAdapter(**engine_config)
        elif engine_name == "azure":
            engine = AzureAdapter(**engine_config)
        else:
            raise ValueError(f"Unknown engine: {engine_name}")

        # Create cache adapter
        if cache_type == "memory":
            cache = MemoryCacheAdapter()
        elif cache_type == "redis":
            cache = RedisCacheAdapter(**engine_config.get("redis_config", {}))
        else:
            cache = NullCacheAdapter()

        return TTSService(engine_adapter=engine, cache_adapter=cache)

# Usage
service = TTSServiceFactory.create("openai", cache_type="redis", api_key="sk-...")
```

#### Dependency Injection Container (Advanced):
```python
from dependency_injector import containers, providers

class TTSContainer(containers.DeclarativeContainer):
    """DI container for TTS application"""

    config = providers.Configuration()

    # Secondary adapters
    openai_adapter = providers.Singleton(
        OpenAIAdapter,
        api_key=config.openai.api_key
    )

    azure_adapter = providers.Singleton(
        AzureAdapter,
        api_key=config.azure.api_key,
        region=config.azure.region
    )

    cache_adapter = providers.Singleton(
        RedisCacheAdapter,
        host=config.redis.host,
        port=config.redis.port
    )

    storage_adapter = providers.Singleton(
        S3StorageAdapter,
        bucket=config.s3.bucket
    )

    # Use case / service
    tts_service = providers.Factory(
        TTSService,
        engine_adapter=openai_adapter,  # or azure_adapter
        cache_adapter=cache_adapter,
        storage_adapter=storage_adapter
    )

# Usage
container = TTSContainer()
container.config.from_yaml("config.yaml")
service = container.tts_service()
```

### 3. Async Port Considerations

When dealing with async operations in TTS (streaming, concurrent synthesis), ports must support async patterns:

#### Async Port Definition:
```python
from typing import AsyncIterator

class AsyncTTSEnginePort(Protocol):
    """Async port for TTS engines supporting streaming"""

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        **params
    ) -> AsyncIterator[AudioChunk]:
        """Stream audio chunks asynchronously"""
        ...
        yield  # Make this a generator protocol

class HybridTTSEnginePort(Protocol):
    """Port supporting both sync and async operations"""

    def synthesize(self, text: str, voice: str, **params) -> AudioResult:
        """Synchronous synthesis"""
        ...

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        **params
    ) -> AsyncIterator[AudioChunk]:
        """Async streaming synthesis"""
        ...
        yield
```

#### Async Adapter Implementation:
```python
import asyncio
import aiohttp

class OpenAIAsyncAdapter:
    """Async adapter for OpenAI TTS streaming"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, *args):
        if self.session:
            await self.session.close()

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        **params
    ) -> AsyncIterator[AudioChunk]:
        """Async streaming implementation"""
        url = "https://api.openai.com/v1/audio/speech"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        data = {
            "model": params.get("model", "tts-1"),
            "voice": voice,
            "input": text,
            "response_format": "mp3"
        }

        async with self.session.post(url, json=data, headers=headers) as response:
            index = 0
            async for chunk in response.content.iter_chunked(4096):
                if chunk:
                    yield AudioChunk(data=chunk, index=index, is_final=False)
                    index += 1

            # Mark final chunk
            if index > 0:
                yield AudioChunk(data=b"", index=index, is_final=True)
```

#### Async Service Usage:
```python
class AsyncTTSService:
    """Async use case with concurrent synthesis"""

    def __init__(self, adapters: List[AsyncTTSEnginePort]):
        self.adapters = adapters

    async def synthesize_concurrent(
        self,
        texts: List[str],
        voice: str
    ) -> List[AudioResult]:
        """Synthesize multiple texts concurrently"""
        tasks = [
            adapter.synthesize(text, voice)
            for adapter, text in zip(self.adapters, texts)
        ]
        return await asyncio.gather(*tasks)

    async def stream_with_callback(
        self,
        text: str,
        voice: str,
        callback: callable
    ) -> None:
        """Stream audio with callback for each chunk"""
        adapter = self.adapters[0]
        async for chunk in adapter.synthesize_stream(text, voice):
            await callback(chunk)
```

**Best Practices for Async Ports:**
1. **Consistent async/await usage**: All async methods should use `async def`
2. **Context managers**: Use `async with` for resource management
3. **Cancellation support**: Handle `asyncio.CancelledError` gracefully
4. **Timeout handling**: Use `asyncio.wait_for()` for timeouts
5. **Backpressure**: Implement flow control for streaming

---

## Advantages and Disadvantages

### Advantages

#### 1. **Improved Testability**
**Impact on TTS**: Can test synthesis logic independently of actual TTS engines.

```python
class MockTTSEngineAdapter:
    """Test adapter for unit testing"""

    def synthesize(self, text: str, voice: str, **params) -> AudioResult:
        # Return fake audio without calling real API
        return AudioResult(
            audio=b"fake_audio_data",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=1.0
        )

# Test use case without real API calls
def test_synthesis_use_case():
    mock_engine = MockTTSEngineAdapter()
    mock_cache = MockCacheAdapter()
    service = TTSService(engine_adapter=mock_engine, cache_adapter=mock_cache)

    result = service.synthesize_with_caching("test", "alloy")
    assert result.audio == b"fake_audio_data"
```

**Benefit**: Tests run fast, don't require API keys, and are deterministic.

#### 2. **Technology Independence (Vendor Lock-in Prevention)**
**Impact on TTS**: Switch from OpenAI to Azure to Google without changing application code.

```python
# Easy provider switching
if use_openai:
    engine = OpenAIAdapter(api_key=openai_key)
elif use_azure:
    engine = AzureAdapter(api_key=azure_key, region=azure_region)
else:
    engine = GoogleAdapter(credentials=google_creds)

# Same service code works with any engine
service = TTSService(engine_adapter=engine, cache_adapter=cache)
result = service.synthesize_with_caching("Hello", "voice")
```

**Benefit**: Protect against API changes, pricing changes, or service deprecation.

#### 3. **Framework Agnostic**
**Impact on TTS**: Core TTS logic doesn't depend on Flask, FastAPI, Django, or CLI framework.

```python
# Core service has no web framework dependencies
class TTSService:
    def synthesize_with_caching(self, text, voice, **params):
        # Pure business logic
        pass

# Can be used in any framework
# FastAPI
@app.post("/synthesize")
async def api_endpoint(request: SynthesizeRequest):
    service = get_tts_service()
    return service.synthesize_with_caching(request.text, request.voice)

# Django
def django_view(request):
    service = get_tts_service()
    result = service.synthesize_with_caching(request.POST['text'], request.POST['voice'])
    return HttpResponse(result.audio, content_type='audio/mp3')

# CLI
def cli_command(text: str, voice: str):
    service = get_tts_service()
    result = service.synthesize_with_caching(text, voice)
    result.save("output.mp3")
```

**Benefit**: Can refactor from CLI to web API without touching business logic.

#### 4. **Better Separation of Concerns**
**Impact on TTS**: Clear boundaries between synthesis logic, engine integration, and storage.

```python
# Each component has single responsibility

# Domain/Use Case: Synthesis orchestration
class SynthesizeTextUseCase:
    def execute(self, text, voice, **params):
        # Coordinate synthesis workflow
        pass

# Secondary Adapter: OpenAI integration
class OpenAIAdapter:
    def synthesize(self, text, voice, **params):
        # Handle OpenAI API specifics
        pass

# Secondary Adapter: Cache management
class RedisCacheAdapter:
    def get(self, key, engine, voice):
        # Handle Redis specifics
        pass
```

**Benefit**: Changes to caching don't affect synthesis; changes to OpenAI API don't affect other engines.

#### 5. **Interchangeable Adapters**
**Impact on TTS**: Support multiple engines simultaneously, A/B testing, fallback strategies.

```python
class MultiEngineTTSService:
    """Use case supporting multiple engines with fallback"""

    def __init__(self, primary: TTSEnginePort, fallback: TTSEnginePort):
        self.primary = primary
        self.fallback = fallback

    def synthesize_with_fallback(self, text: str, voice: str, **params) -> AudioResult:
        try:
            return self.primary.synthesize(text, voice, **params)
        except TTSError as e:
            logger.warning(f"Primary engine failed: {e}, trying fallback")
            return self.fallback.synthesize(text, voice, **params)

# Easy A/B testing
class ABTestingTTSService:
    def synthesize(self, text: str, voice: str, **params) -> AudioResult:
        engine = random.choice([openai_adapter, azure_adapter])
        return engine.synthesize(text, voice, **params)
```

**Benefit**: Resilience through redundancy, cost optimization, performance comparison.

#### 6. **Independent Deployment**
**Impact on TTS**: Core TTS logic can be packaged and deployed separately from adapters.

```
# Core package (no engine dependencies)
pip install standard-tts

# Add engines as needed
pip install standard-tts-openai
pip install standard-tts-azure
pip install standard-tts-edge  # Free, local option

# Different deployments use different adapters
# Development: local engines only
# Production: cloud engines with fallback
```

**Benefit**: Smaller deployment artifacts, pay only for what you use, flexible licensing.

### Disadvantages

#### 1. **Debugging Complexity**
**Impact on TTS**: Stack traces pass through multiple abstraction layers.

```python
# Error originates in OpenAI API
# Passes through: OpenAIAdapter → TTSService → CLI → User
# Stack trace shows all intermediate layers

Traceback (most recent call last):
  File "cli.py", line 45, in synthesize_command
    result = service.synthesize_with_caching(text, voice)
  File "use_cases.py", line 78, in synthesize_with_caching
    result = self.engine_adapter.synthesize(text, voice, **params)
  File "adapters/openai.py", line 123, in synthesize
    response = self.client.audio.speech.create(...)
  File "openai/audio.py", line 234, in create
    raise APIError(f"HTTP {response.status_code}")
openai.APIError: HTTP 429 Too Many Requests
```

**Mitigation**:
- Good logging at each layer
- Exception translation in adapters
- Context preservation in errors

#### 2. **Performance Overhead**
**Impact on TTS**: Each abstraction layer adds function call overhead.

```python
# Without hexagonal architecture
result = openai_client.audio.speech.create(...)  # 1 call

# With hexagonal architecture
result = service.synthesize_with_caching(...)  # 1 call
  → self.engine_adapter.synthesize(...)        # 2 calls
    → self._translate_params(...)              # 3 calls
      → openai_client.audio.speech.create(...) # 4 calls
```

**Reality**: Overhead is negligible compared to network I/O for TTS API calls (~100-1000ms).

**Mitigation**:
- Minimize intermediate layers
- Cache expensive operations
- Profile before optimizing

#### 3. **Increased Complexity**
**Impact on TTS**: More files, more interfaces, steeper learning curve.

```
# Without hexagonal architecture
src/
  tts.py          # Everything in one file

# With hexagonal architecture
src/
  domain/
    models.py
    exceptions.py
  use_cases/
    synthesize.py
    list_voices.py
  ports/
    engine_port.py
    cache_port.py
  adapters/
    openai_adapter.py
    azure_adapter.py
    redis_cache_adapter.py
```

**Mitigation**:
- Clear documentation
- Consistent naming conventions
- Good IDE navigation support

#### 4. **Model Translation Overhead**
**Impact on TTS**: Converting between domain models and adapter models.

```python
# Domain model (generic)
@dataclass
class AudioResult:
    audio: bytes
    format: AudioFormat
    sample_rate: int
    duration: float

# OpenAI response model (specific)
class OpenAIAudioResponse:
    content: bytes
    response_format: str
    # Missing: sample_rate, duration

# Adapter must translate
class OpenAIAdapter:
    def synthesize(self, text, voice, **params) -> AudioResult:
        response = self.client.audio.speech.create(...)

        # Translation overhead
        return AudioResult(
            audio=response.content,
            format=self._translate_format(response.response_format),
            sample_rate=self._infer_sample_rate(response.response_format),
            duration=self._calculate_duration(response.content)
        )
```

**Mitigation**:
- Minimize translation layers
- Use shared types where possible
- Cache translation results

#### 5. **Over-engineering for Simple Use Cases**
**Impact on TTS**: CRUD-like operations don't benefit from abstraction.

```python
# Simple use case: Just call OpenAI directly
from openai import OpenAI
client = OpenAI(api_key="sk-...")
audio = client.audio.speech.create(model="tts-1", voice="alloy", input="Hello")

# With hexagonal architecture (overkill for one-time script)
engine = OpenAIAdapter(api_key="sk-...")
cache = NullCacheAdapter()
service = TTSService(engine_adapter=engine, cache_adapter=cache)
result = service.synthesize_with_caching("Hello", "alloy")
```

**When Hexagonal Architecture is NOT Recommended:**
- **Simple CRUD applications** with minimal business logic
- **Prototyping** or proof-of-concept projects
- **Scripts** or one-time tools
- **Projects with single, stable dependency** (won't change)

**When Hexagonal Architecture IS Recommended:**
- **Multi-provider TTS systems** (like standard-tts)
- **Long-lived applications** requiring maintainability
- **Complex business logic** with many rules
- **High testability requirements**
- **Vendor lock-in prevention** is strategic

---

## Comparison with Current Architecture

### Current Standard-TTS Architecture

```python
# Current structure
src/standard_tts/
├── adapters/
│   ├── base.py          # BaseAdapter (abstract interface)
│   ├── openai.py        # OpenAIAdapter (concrete implementation)
│   ├── azure.py         # AzureAdapter
│   └── registry.py      # Adapter discovery
├── tts.py               # TTS facade
├── types.py             # Domain models
├── exceptions.py        # Exception hierarchy
└── normalizers/         # Parameter normalization
```

**Current Pattern**: **Adapter Pattern** with plugin discovery

### Hexagonal Architecture Mapping

| Current Component | Hexagonal Equivalent | Notes |
|-------------------|----------------------|-------|
| `TTS` class | Primary Adapter | User-facing interface |
| `BaseAdapter` | Secondary Port (Interface) | Defines contract for engines |
| `OpenAIAdapter`, `AzureAdapter` | Secondary Adapters | Implement engine integration |
| `types.py` models | Domain Models | Core business objects |
| `exceptions.py` | Domain Exceptions | Business rules validation |
| `normalizers/` | Domain Services | Business logic (parameter translation) |
| **Missing** | Use Cases / Application Layer | Orchestration logic (currently in `TTS`) |
| **Missing** | Explicit Primary Ports | `TTS` is both adapter and port |

### What Standard-TTS Already Does Right (Hexagonal Principles)

✅ **1. Port/Adapter Separation**
```python
# BaseAdapter is effectively a secondary port
class BaseAdapter(ABC):
    @abstractmethod
    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        pass

# OpenAIAdapter is a secondary adapter
class OpenAIAdapter(BaseAdapter):
    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        # OpenAI-specific implementation
        pass
```

✅ **2. Domain Model Isolation**
```python
# Domain models are technology-agnostic
@dataclass
class AudioResult:
    audio: bytes
    format: AudioFormat
    sample_rate: int
    duration: float
```

✅ **3. Plugin Architecture (Adapter Discovery)**
```python
# Entry points allow runtime adapter registration
[project.entry-points."standard_tts.adapters"]
openai = "standard_tts_openai:OpenAIAdapter"
```

✅ **4. Exception Translation**
```python
# Adapters translate engine errors to domain exceptions
class BaseAdapter:
    def _translate_exception(self, e: Exception, context: dict) -> TTSError:
        if hasattr(e, "status_code"):
            return exception_from_http_status(e.status_code, ...)
        return TTSServerError(...)
```

### What Could Be Improved to Align with Hexagonal Architecture

#### 1. **Separate Use Cases from Presentation Layer**

**Current** (TTS class is both primary adapter and use case):
```python
class TTS:
    """Mixed responsibilities: user interface + orchestration"""

    def __init__(self, engine: str, **config):
        self._adapter = get_adapter(engine)(**config)

    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        # Direct pass-through to adapter (no use case logic)
        return self._adapter.synthesize(text, voice, **kwargs)
```

**Proposed** (Separate use case from adapter):
```python
# Use Case (Application Layer)
class SynthesizeTextUseCase:
    """Business logic for text synthesis"""

    def __init__(
        self,
        engine: TTSEnginePort,
        cache: CachePort,
        normalizer: ParameterNormalizer
    ):
        self.engine = engine
        self.cache = cache
        self.normalizer = normalizer

    def execute(self, text: str, voice: str, **params) -> AudioResult:
        # Use case orchestration
        self._validate_input(text, voice)

        cached = self.cache.get(text, self.engine.engine_name, voice)
        if cached:
            return cached

        normalized_params = self.normalizer.normalize(params, self.engine.capabilities)
        result = self.engine.synthesize(text, voice, **normalized_params)

        self.cache.set(text, self.engine.engine_name, voice, result)
        return result

# Primary Adapter (Presentation Layer)
class TTS:
    """User-facing interface (primary adapter)"""

    def __init__(self, engine: str, **config):
        # Dependency injection
        engine_adapter = get_adapter(engine)(**config)
        cache_adapter = get_cache()
        normalizer = ParameterNormalizer()

        self._use_case = SynthesizeTextUseCase(
            engine=engine_adapter,
            cache=cache_adapter,
            normalizer=normalizer
        )

    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        # Delegate to use case
        return self._use_case.execute(text, voice, **kwargs)
```

**Benefits**:
- Clear separation: TTS handles user interface, use case handles logic
- Testable: Can test use case without TTS facade
- Reusable: Use case can be used by CLI, API, or other interfaces

#### 2. **Define Explicit Primary Ports**

**Current**: No explicit interface for primary operations.

**Proposed**:
```python
from typing import Protocol

class TTSSynthesisPort(Protocol):
    """Primary port: What the application offers to users"""

    def synthesize(
        self,
        text: str,
        voice: str,
        **kwargs
    ) -> AudioResult:
        """Synthesize text to speech"""
        ...

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        **kwargs
    ) -> AsyncIterator[AudioChunk]:
        """Stream synthesis results"""
        ...

# Multiple primary adapters can implement this port
class TTS:
    """Python SDK primary adapter"""
    # Implements TTSSynthesisPort

class TTSCLIAdapter:
    """CLI primary adapter"""
    # Also implements TTSSynthesisPort

class TTSAPIAdapter:
    """REST API primary adapter"""
    # Also implements TTSSynthesisPort
```

**Benefits**:
- Multiple user interfaces (SDK, CLI, API) share same contract
- Easier to add new interfaces (GraphQL, gRPC)
- Clear documentation of application capabilities

#### 3. **Make Secondary Ports More Explicit**

**Current**: `BaseAdapter` serves as implicit secondary port.

**Proposed**: Separate port interfaces from base adapter.
```python
# ports/tts_engine_port.py
from typing import Protocol

class TTSEnginePort(Protocol):
    """Secondary port: What the application needs from TTS engines"""

    engine_name: str
    capabilities: EngineCapabilities

    def synthesize(self, text: str, voice: str, **params) -> AudioResult:
        ...

    def list_voices(self, language: Optional[str] = None) -> List[Voice]:
        ...

# adapters/openai_adapter.py
class OpenAIAdapter:
    """Secondary adapter: Implements TTSEnginePort for OpenAI"""
    # No need to inherit from BaseAdapter
    # Just satisfy the Protocol
```

**Benefits**:
- Port (interface) is separate from adapter implementation
- No inheritance required (use Protocol structural typing)
- Adapters can be developed independently

#### 4. **Introduce Application Service Layer**

**Current**: Orchestration logic is scattered.

**Proposed**: Centralize orchestration in application services.
```python
# use_cases/synthesis_service.py
class SynthesisService:
    """Application service: Orchestrates synthesis operations"""

    def __init__(
        self,
        engine: TTSEnginePort,
        cache: CachePort,
        storage: StoragePort,
        event_publisher: EventPublisherPort
    ):
        self.engine = engine
        self.cache = cache
        self.storage = storage
        self.events = event_publisher

    def synthesize_and_store(
        self,
        text: str,
        voice: str,
        output_path: Path,
        **params
    ) -> AudioResult:
        """Use case: Synthesize, cache, store, and publish event"""

        # Check cache
        cached = self.cache.get(text, self.engine.engine_name, voice)
        if cached:
            self.events.publish("synthesis.cache_hit", {"text": text})
            return cached

        # Synthesize
        result = self.engine.synthesize(text, voice, **params)

        # Cache
        self.cache.set(text, self.engine.engine_name, voice, result)

        # Store
        self.storage.save(result.audio, output_path)

        # Publish event
        self.events.publish("synthesis.completed", {
            "text": text,
            "voice": voice,
            "engine": self.engine.engine_name,
            "output_path": str(output_path)
        })

        return result
```

**Benefits**:
- Business workflow is explicit and testable
- Easy to add cross-cutting concerns (logging, events, metrics)
- Clear place for complex orchestration logic

### Migration Path (Incremental Adoption)

**Phase 1: Add Use Case Layer (Low Risk)**
```python
# Introduce use cases without breaking existing API
class TTS:
    def __init__(self, engine: str, **config):
        adapter = get_adapter(engine)(**config)
        self._use_case = SynthesizeTextUseCase(engine=adapter, cache=get_cache())

    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        return self._use_case.execute(text, voice, **kwargs)
```

**Phase 2: Define Explicit Ports (Medium Risk)**
```python
# Add Protocol-based ports alongside existing BaseAdapter
class TTSEnginePort(Protocol):
    def synthesize(self, text: str, voice: str, **params) -> AudioResult: ...

# Existing adapters automatically satisfy the protocol
openai_adapter: TTSEnginePort = OpenAIAdapter(api_key="...")
```

**Phase 3: Separate Primary Adapters (Higher Risk)**
```python
# Refactor TTS into primary adapter + use cases
# Maintain backward compatibility through facade
```

### Recommendation for Standard-TTS

**Keep Current Architecture with Minor Enhancements:**

✅ **What to Keep**:
- `BaseAdapter` as secondary port (works well)
- Plugin discovery via entry points (excellent design)
- Domain models and exceptions (already well-designed)

✅ **What to Add (Low-Impact Improvements)**:
1. **Extract use case layer** from `TTS` class
2. **Add Protocol-based ports** for type safety
3. **Document hexagonal principles** in architecture docs

❌ **What NOT to Do**:
- Don't rewrite the entire codebase
- Don't break existing API
- Don't add complexity without clear benefit

**Rationale**: Standard-TTS already follows hexagonal principles effectively. Full refactoring would provide minimal additional value while risking stability.

---

## Implementation Example

### Directory Structure

```
standard-tts/
├── src/
│   └── standard_tts/
│       ├── domain/                      # Domain Layer (Entities)
│       │   ├── __init__.py
│       │   ├── models.py                # AudioResult, Voice, AudioChunk
│       │   ├── value_objects.py         # AudioFormat, EngineCapabilities
│       │   ├── exceptions.py            # Domain exceptions
│       │   └── services.py              # Domain services (ParameterNormalizer)
│       │
│       ├── use_cases/                   # Application Layer
│       │   ├── __init__.py
│       │   ├── synthesize_text.py       # SynthesizeTextUseCase
│       │   ├── list_voices.py           # ListVoicesUseCase
│       │   ├── clone_voice.py           # CloneVoiceUseCase
│       │   └── stream_synthesis.py      # StreamSynthesisUseCase
│       │
│       ├── ports/                       # Port Definitions (Interfaces)
│       │   ├── __init__.py
│       │   ├── primary/                 # Primary Ports (Driving)
│       │   │   ├── tts_synthesis_port.py
│       │   │   └── voice_management_port.py
│       │   └── secondary/               # Secondary Ports (Driven)
│       │       ├── tts_engine_port.py
│       │       ├── cache_port.py
│       │       ├── storage_port.py
│       │       └── event_publisher_port.py
│       │
│       ├── adapters/                    # Adapter Implementations
│       │   ├── __init__.py
│       │   ├── primary/                 # Primary Adapters (Driving)
│       │   │   ├── sdk.py               # TTS Python SDK
│       │   │   ├── cli.py               # CLI adapter
│       │   │   └── api.py               # REST API adapter (future)
│       │   └── secondary/               # Secondary Adapters (Driven)
│       │       ├── engines/             # TTS engine adapters
│       │       │   ├── openai.py
│       │       │   ├── azure.py
│       │       │   ├── google.py
│       │       │   └── edge.py
│       │       ├── cache/               # Cache adapters
│       │       │   ├── memory.py
│       │       │   ├── redis.py
│       │       │   └── filesystem.py
│       │       ├── storage/             # Storage adapters
│       │       │   ├── local_fs.py
│       │       │   └── s3.py
│       │       └── registry.py          # Adapter discovery
│       │
│       ├── di/                          # Dependency Injection
│       │   ├── __init__.py
│       │   ├── container.py             # DI container
│       │   └── providers.py             # Service providers
│       │
│       └── config/                      # Configuration
│           ├── __init__.py
│           └── settings.py
│
├── tests/
│   ├── unit/
│   │   ├── domain/
│   │   ├── use_cases/
│   │   └── adapters/
│   ├── integration/
│   └── e2e/
│
└── docs/
    ├── architecture/
    │   ├── hexagonal_architecture.md
    │   ├── ports.md
    │   └── adapters.md
    └── guides/
        └── adding_new_adapter.md
```

### Code Examples

#### 1. Domain Models
```python
# domain/models.py
from dataclasses import dataclass
from enum import Enum
from typing import Optional

class AudioFormat(Enum):
    MP3 = "mp3"
    WAV = "wav"
    OPUS = "opus"
    FLAC = "flac"

@dataclass
class AudioResult:
    """Domain entity: Result of TTS synthesis"""
    audio: bytes
    format: AudioFormat
    sample_rate: int
    duration: float
    metadata: Optional[dict] = None

@dataclass
class Voice:
    """Domain entity: Voice information"""
    id: str
    name: str
    engine: str
    language: str
    gender: Optional[str] = None

@dataclass
class AudioChunk:
    """Domain entity: Streaming audio chunk"""
    data: bytes
    index: int
    is_final: bool
```

#### 2. Domain Services
```python
# domain/services.py
from typing import Dict, Any
from .value_objects import EngineCapabilities

class ParameterNormalizer:
    """Domain service: Normalize parameters across engines"""

    def normalize(
        self,
        params: Dict[str, Any],
        capabilities: EngineCapabilities
    ) -> Dict[str, Any]:
        """Normalize parameters based on engine capabilities"""
        normalized = {}

        # Normalize speed
        if "speed" in params and capabilities.speed_control:
            speed = params["speed"]
            min_speed, max_speed = capabilities.speed_range
            normalized["speed"] = max(min_speed, min(speed, max_speed))

        # Normalize pitch
        if "pitch" in params and capabilities.pitch_support:
            pitch = params["pitch"]
            min_pitch, max_pitch = capabilities.pitch_range
            normalized["pitch"] = max(min_pitch, min(pitch, max_pitch))

        return normalized
```

#### 3. Secondary Port (Interface)
```python
# ports/secondary/tts_engine_port.py
from typing import Protocol, List, Optional, AsyncIterator
from standard_tts.domain.models import AudioResult, AudioChunk, Voice
from standard_tts.domain.value_objects import AudioFormat, EngineCapabilities

class TTSEnginePort(Protocol):
    """Secondary port: Interface for TTS engine integration"""

    engine_name: str
    capabilities: EngineCapabilities

    def synthesize(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AudioResult:
        """
        Synthesize text to speech.

        Args:
            text: Text to synthesize
            voice: Voice identifier
            speed: Speech rate (normalized to 0.25-4.0)
            pitch: Pitch adjustment (normalized to -20.0 to +20.0)
            output_format: Desired audio format
            **engine_params: Engine-specific parameters

        Returns:
            AudioResult with synthesized audio

        Raises:
            TTSError: On synthesis failure
        """
        ...

    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None
    ) -> List[Voice]:
        """
        List available voices.

        Args:
            language: Filter by language code (e.g., "en", "zh-CN")
            gender: Filter by gender ("male", "female", "neutral")

        Returns:
            List of Voice objects
        """
        ...

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AsyncIterator[AudioChunk]:
        """
        Stream synthesis results (optional).

        Yields:
            AudioChunk objects
        """
        ...
        yield  # Make this a generator protocol
```

#### 4. Secondary Adapter (Implementation)
```python
# adapters/secondary/engines/openai.py
from typing import List, Optional, AsyncIterator
import openai
from standard_tts.domain.models import AudioResult, AudioChunk, Voice
from standard_tts.domain.value_objects import AudioFormat, EngineCapabilities
from standard_tts.domain.exceptions import (
    TTSAuthenticationError,
    TTSRateLimitError,
    TTSServerError
)

class OpenAIAdapter:
    """Secondary adapter: OpenAI TTS engine implementation"""

    engine_name = "openai"
    capabilities = EngineCapabilities(
        name="openai",
        type="cloud",
        streaming=True,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=False,
        ssml_support=False,
        voice_cloning=False,
        output_formats=[AudioFormat.MP3, AudioFormat.OPUS, AudioFormat.AAC, AudioFormat.FLAC],
        max_text_length=4096
    )

    def __init__(self, api_key: str, base_url: Optional[str] = None):
        """
        Initialize OpenAI adapter.

        Args:
            api_key: OpenAI API key
            base_url: Optional custom base URL
        """
        self.client = openai.Client(api_key=api_key, base_url=base_url)

    def synthesize(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AudioResult:
        """Implement TTSEnginePort.synthesize for OpenAI"""
        try:
            response = self.client.audio.speech.create(
                model=engine_params.get("model", "tts-1"),
                voice=voice,
                input=text,
                speed=speed,
                response_format=output_format.value
            )

            audio_data = response.content
            sample_rate = self._get_sample_rate(output_format)
            duration = self._calculate_duration(audio_data, sample_rate)

            return AudioResult(
                audio=audio_data,
                format=output_format,
                sample_rate=sample_rate,
                duration=duration,
                metadata={
                    "engine": self.engine_name,
                    "model": engine_params.get("model", "tts-1"),
                    "voice": voice
                }
            )

        except openai.AuthenticationError as e:
            raise TTSAuthenticationError(
                message=f"OpenAI authentication failed: {e}",
                engine=self.engine_name,
                original_error=e
            )
        except openai.RateLimitError as e:
            raise TTSRateLimitError(
                message=f"OpenAI rate limit exceeded: {e}",
                engine=self.engine_name,
                retry_after=int(e.response.headers.get("Retry-After", 60)),
                original_error=e
            )
        except Exception as e:
            raise TTSServerError(
                message=f"OpenAI synthesis failed: {e}",
                engine=self.engine_name,
                original_error=e
            )

    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None
    ) -> List[Voice]:
        """Implement TTSEnginePort.list_voices for OpenAI"""
        # OpenAI has a fixed voice list
        voices = [
            Voice(id="alloy", name="Alloy", engine=self.engine_name, language="en", gender="neutral"),
            Voice(id="echo", name="Echo", engine=self.engine_name, language="en", gender="male"),
            Voice(id="fable", name="Fable", engine=self.engine_name, language="en", gender="neutral"),
            Voice(id="onyx", name="Onyx", engine=self.engine_name, language="en", gender="male"),
            Voice(id="nova", name="Nova", engine=self.engine_name, language="en", gender="female"),
            Voice(id="shimmer", name="Shimmer", engine=self.engine_name, language="en", gender="female"),
        ]

        # Filter by language
        if language:
            voices = [v for v in voices if v.language.startswith(language)]

        # Filter by gender
        if gender:
            voices = [v for v in voices if v.gender == gender]

        return voices

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AsyncIterator[AudioChunk]:
        """Implement TTSEnginePort.synthesize_stream for OpenAI"""
        try:
            async with self.client.audio.speech.with_streaming_response.create(
                model=engine_params.get("model", "tts-1"),
                voice=voice,
                input=text,
                speed=speed,
                response_format=output_format.value
            ) as response:
                index = 0
                async for chunk in response.iter_bytes(chunk_size=4096):
                    if chunk:
                        yield AudioChunk(data=chunk, index=index, is_final=False)
                        index += 1

                # Mark final chunk
                if index > 0:
                    yield AudioChunk(data=b"", index=index, is_final=True)

        except Exception as e:
            raise TTSServerError(
                message=f"OpenAI streaming failed: {e}",
                engine=self.engine_name,
                original_error=e
            )

    def _get_sample_rate(self, format: AudioFormat) -> int:
        """Get sample rate for audio format"""
        return 24000  # OpenAI default

    def _calculate_duration(self, audio_data: bytes, sample_rate: int) -> float:
        """Calculate audio duration in seconds"""
        # Simplified calculation
        return len(audio_data) / (sample_rate * 2)  # 16-bit audio
```

#### 5. Use Case (Application Layer)
```python
# use_cases/synthesize_text.py
from typing import Optional
from standard_tts.domain.models import AudioResult
from standard_tts.domain.value_objects import AudioFormat
from standard_tts.domain.services import ParameterNormalizer
from standard_tts.domain.exceptions import TTSParameterError
from standard_tts.ports.secondary.tts_engine_port import TTSEnginePort
from standard_tts.ports.secondary.cache_port import CachePort

class SynthesizeTextUseCase:
    """Use case: Synthesize text with caching and normalization"""

    def __init__(
        self,
        engine: TTSEnginePort,
        cache: CachePort,
        normalizer: ParameterNormalizer
    ):
        """
        Initialize use case with dependencies.

        Args:
            engine: TTS engine adapter
            cache: Cache adapter
            normalizer: Parameter normalization service
        """
        self.engine = engine
        self.cache = cache
        self.normalizer = normalizer

    def execute(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        use_cache: bool = True,
        **engine_params
    ) -> AudioResult:
        """
        Execute text synthesis use case.

        Args:
            text: Text to synthesize
            voice: Voice identifier
            speed: Speech rate
            pitch: Pitch adjustment
            output_format: Audio format
            use_cache: Whether to use cache
            **engine_params: Engine-specific parameters

        Returns:
            AudioResult

        Raises:
            TTSParameterError: Invalid parameters
            TTSError: Synthesis failure
        """
        # Validate input
        self._validate_input(text, voice)

        # Check cache
        if use_cache:
            cache_key = self._generate_cache_key(text, voice, speed, pitch, output_format)
            cached = self.cache.get(cache_key, self.engine.engine_name, voice)
            if cached:
                return cached

        # Normalize parameters
        normalized_params = self.normalizer.normalize(
            {"speed": speed, "pitch": pitch},
            self.engine.capabilities
        )

        # Synthesize
        result = self.engine.synthesize(
            text,
            voice,
            speed=normalized_params.get("speed", speed),
            pitch=normalized_params.get("pitch", pitch),
            output_format=output_format,
            **engine_params
        )

        # Cache result
        if use_cache:
            self.cache.set(cache_key, self.engine.engine_name, voice, result)

        return result

    def _validate_input(self, text: str, voice: str) -> None:
        """Validate input parameters"""
        if not text or not text.strip():
            raise TTSParameterError(
                message="Text cannot be empty",
                engine=self.engine.engine_name,
                parameter_name="text",
                parameter_value=text
            )

        if not voice or not voice.strip():
            raise TTSParameterError(
                message="Voice cannot be empty",
                engine=self.engine.engine_name,
                parameter_name="voice",
                parameter_value=voice
            )

        # Check text length
        max_len = self.engine.capabilities.max_text_length
        if max_len and len(text) > max_len:
            raise TTSParameterError(
                message=f"Text length ({len(text)}) exceeds maximum ({max_len})",
                engine=self.engine.engine_name,
                parameter_name="text",
                parameter_value=f"<{len(text)} characters>"
            )

    def _generate_cache_key(
        self,
        text: str,
        voice: str,
        speed: float,
        pitch: Optional[float],
        output_format: AudioFormat
    ) -> str:
        """Generate cache key from parameters"""
        import hashlib
        content = f"{text}:{voice}:{speed}:{pitch}:{output_format.value}"
        return hashlib.sha256(content.encode()).hexdigest()
```

#### 6. Primary Adapter (SDK Interface)
```python
# adapters/primary/sdk.py
from typing import AsyncIterator, List, Optional
from pathlib import Path
from standard_tts.domain.models import AudioResult, AudioChunk, Voice
from standard_tts.domain.value_objects import AudioFormat
from standard_tts.use_cases.synthesize_text import SynthesizeTextUseCase
from standard_tts.use_cases.list_voices import ListVoicesUseCase
from standard_tts.use_cases.stream_synthesis import StreamSynthesisUseCase
from standard_tts.di.container import get_container

class TTS:
    """
    Primary adapter: Python SDK interface for TTS.

    This is the main entry point for users of the library.
    """

    def __init__(self, engine: str, **config):
        """
        Initialize TTS instance.

        Args:
            engine: Engine name (e.g., "openai", "azure")
            **config: Engine-specific configuration

        Example:
            >>> tts = TTS("openai", api_key="sk-...")
            >>> result = tts.synthesize("Hello world", voice="alloy")
        """
        # Get dependency injection container
        container = get_container()

        # Configure engine
        container.config.engine.name = engine
        container.config.engine.params = config

        # Get use cases
        self._synthesize_use_case = container.synthesize_use_case()
        self._list_voices_use_case = container.list_voices_use_case()
        self._stream_use_case = container.stream_synthesis_use_case()

        self._engine = engine

    @property
    def engine(self) -> str:
        """Current engine name"""
        return self._engine

    def synthesize(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AudioResult:
        """
        Synthesize text to speech.

        Args:
            text: Text to synthesize
            voice: Voice identifier
            speed: Speech rate (0.25-4.0, default 1.0)
            pitch: Pitch adjustment (optional)
            output_format: Output format (default MP3)
            **engine_params: Engine-specific parameters

        Returns:
            AudioResult with audio data

        Example:
            >>> result = tts.synthesize("Hello", voice="alloy", speed=1.2)
            >>> result.save("output.mp3")
        """
        return self._synthesize_use_case.execute(
            text,
            voice,
            speed=speed,
            pitch=pitch,
            output_format=output_format,
            **engine_params
        )

    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None
    ) -> List[Voice]:
        """
        List available voices.

        Args:
            language: Filter by language (e.g., "en")
            gender: Filter by gender ("male", "female", "neutral")

        Returns:
            List of Voice objects

        Example:
            >>> voices = tts.list_voices(language="en", gender="female")
            >>> for v in voices:
            ...     print(f"{v.id}: {v.name}")
        """
        return self._list_voices_use_case.execute(language=language, gender=gender)

    async def stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params
    ) -> AsyncIterator[AudioChunk]:
        """
        Stream synthesis results.

        Args:
            text: Text to synthesize
            voice: Voice identifier
            speed: Speech rate
            output_format: Output format
            **engine_params: Engine-specific parameters

        Yields:
            AudioChunk objects

        Example:
            >>> async for chunk in tts.stream("Long text...", voice="alloy"):
            ...     play_audio(chunk.data)
            ...     if chunk.is_final:
            ...         print("Done!")
        """
        async for chunk in self._stream_use_case.execute(
            text,
            voice,
            speed=speed,
            output_format=output_format,
            **engine_params
        ):
            yield chunk
```

#### 7. Dependency Injection Container
```python
# di/container.py
from dependency_injector import containers, providers
from standard_tts.domain.services import ParameterNormalizer
from standard_tts.adapters.secondary.engines.registry import get_engine_adapter
from standard_tts.adapters.secondary.cache.memory import MemoryCacheAdapter
from standard_tts.use_cases.synthesize_text import SynthesizeTextUseCase
from standard_tts.use_cases.list_voices import ListVoicesUseCase

class TTSContainer(containers.DeclarativeContainer):
    """Dependency injection container for TTS application"""

    config = providers.Configuration()

    # Domain services
    parameter_normalizer = providers.Singleton(ParameterNormalizer)

    # Secondary adapters (Infrastructure)
    engine_adapter = providers.Singleton(
        get_engine_adapter,
        engine_name=config.engine.name,
        **config.engine.params
    )

    cache_adapter = providers.Singleton(
        MemoryCacheAdapter
    )

    # Use cases (Application layer)
    synthesize_use_case = providers.Factory(
        SynthesizeTextUseCase,
        engine=engine_adapter,
        cache=cache_adapter,
        normalizer=parameter_normalizer
    )

    list_voices_use_case = providers.Factory(
        ListVoicesUseCase,
        engine=engine_adapter
    )

# Global container instance
_container: TTSContainer = None

def get_container() -> TTSContainer:
    """Get or create global DI container"""
    global _container
    if _container is None:
        _container = TTSContainer()
    return _container
```

---

## Recommendations

### For Standard-TTS Library

#### ✅ **Keep (Already Following Hexagonal Principles)**
1. **BaseAdapter pattern**: Already acts as secondary port
2. **Plugin architecture**: Entry points are excellent for adapter discovery
3. **Domain models**: Well-designed, technology-agnostic
4. **Exception translation**: Good separation of concerns

#### ✅ **Add (Low-Risk Enhancements)**
1. **Extract use case layer**:
   - Move orchestration logic from `TTS` class to separate use cases
   - Benefits: Better testability, clearer responsibilities
   - Impact: Low (can maintain backward compatibility)

2. **Add Protocol-based ports**:
   - Define `TTSEnginePort`, `CachePort`, etc. as Protocols
   - Benefits: Better type safety, clearer contracts
   - Impact: Very low (existing adapters automatically satisfy)

3. **Document hexagonal principles**:
   - Add architecture documentation explaining the pattern
   - Create guide for adding new adapters
   - Impact: None on code, huge for maintainability

#### 🚫 **Avoid (High Risk, Low Benefit)**
1. **Complete rewrite**: Current architecture is already sound
2. **Breaking API changes**: Users depend on existing interface
3. **Over-abstraction**: Don't add layers without clear need

### Migration Strategy (If Desired)

**Phase 1: Documentation and Awareness (Week 1)**
- Document current architecture as hexagonal
- Add guides for port/adapter pattern
- No code changes

**Phase 2: Extract Use Cases (Week 2-3)**
```python
# Introduce use cases behind existing API
class TTS:
    def __init__(self, engine: str, **config):
        adapter = get_adapter(engine)(**config)
        cache = get_cache()
        normalizer = ParameterNormalizer()

        # Use case encapsulates business logic
        self._use_case = SynthesizeTextUseCase(
            engine=adapter,
            cache=cache,
            normalizer=normalizer
        )

    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        # Delegate to use case
        return self._use_case.execute(text, voice, **kwargs)
```

**Phase 3: Add Protocol Ports (Week 4)**
```python
# Define ports as Protocols
class TTSEnginePort(Protocol):
    def synthesize(self, text: str, voice: str, **params) -> AudioResult: ...

# Existing adapters automatically satisfy
adapter: TTSEnginePort = OpenAIAdapter(api_key="...")
```

**Phase 4: Optional DI Container (Future)**
- Only if managing many dependencies becomes complex
- Consider simpler factory pattern first

### General Guidelines for TTS Hexagonal Architecture

1. **Start simple**: Don't over-engineer for future needs
2. **Maintain backward compatibility**: Users rely on your API
3. **Document patterns**: Make hexagonal principles explicit
4. **Test ports independently**: Mock adapters for fast tests
5. **Monitor performance**: Ensure abstraction overhead is negligible
6. **Iterate gradually**: Small improvements over time
7. **Listen to users**: Complexity should solve real problems

---

## References

### Primary Sources
1. [Alistair Cockburn - Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture) - Original pattern description by the creator
2. [Hexagonal Architecture - Wikipedia](https://en.wikipedia.org/wiki/Hexagonal_architecture_(software)) - Comprehensive overview
3. [Java Code Geeks - Hexagonal Architecture and Ports & Adapters](https://www.javacodegeeks.com/2025/12/hexagonal-architecture-ports-and-adapters-achieving-true-domain-independence.html) - Domain independence focus

### Hexagonal vs Clean Architecture
4. [Meisam Alifallhi - Hexagonal vs. Clean Architecture](https://medium.com/@araxis/hexagonal-vs-clean-architecture-b11a6833136e) - Detailed comparison
5. [LinkedIn - Clean vs Hexagonal Architecture](https://www.linkedin.com/advice/1/what-differences-between-clean-hexagonal-software-1sg5e) - Differences explanation
6. [Apiumhub - Clean and Hexagonal Architecture](https://apiumhub.com/tech-blog-barcelona/clean-and-hexagonal-architecture/) - Architectural approaches

### Ports and Adapters Details
7. [Hexagonal Me - Ports and Adapters Pattern](https://jmgarridopaz.github.io/content/hexagonalarchitecture.html) - Comprehensive guide
8. [DEV Community - Ports and Adapters](https://dev.to/rafaeljcamara/ports-and-adapters-hexagonal-architecture-547c) - Practical examples
9. [Code Soapbox - Hexagonal Architecture Explained](https://codesoapbox.dev/ports-adapters-aka-hexagonal-architecture-explained/) - Clear explanation
10. [8th Light - Color Coded Guide](https://8thlight.com/insights/a-color-coded-guide-to-ports-and-adapters) - Visual guide

### Python Implementation
11. [Workflows.guru - Hexagonal Architecture in Python](https://www.workflows.guru/blogs/hexagonal-architecture-implemented-in-python) - Python implementation
12. [Software Patterns Lexicon - Python Ports and Adapters](https://softwarepatternslexicon.com/python/architectural-patterns/hexagonal-architecture-ports-and-adapters/) - Python patterns
13. [Szymon Miks - Hexagonal Architecture in Python](https://blog.szymonmiks.pl/p/hexagonal-architecture-in-python/) - Practical Python guide
14. [AWS Prescriptive Guidance - Python Project Structure](https://docs.aws.amazon.com/prescriptive-guidance/latest/patterns/structure-a-python-project-in-hexagonal-architecture-using-aws-lambda.html) - AWS Lambda example

### Advantages and Disadvantages
15. [Happy Coders - Hexagonal Architecture Benefits](https://www.happycoders.eu/software-craftsmanship/hexagonal-architecture/) - Why use it
16. [TSH - Hexagonal Architecture Overview](https://tsh.io/blog/hexagonal-architecture) - Best practices
17. [MaibornWolff - From Layers to Rings](https://www.maibornwolff.de/en/know-how/hexagonal-architecture/) - Architecture evolution

### Additional Resources
18. [AWS - Hexagonal Architecture Pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/hexagonal-architecture.html) - Cloud patterns
19. [DEV Community - Hexagonal and Clean Architecture Examples](https://dev.to/dyarleniber/hexagonal-architecture-and-clean-architecture-with-examples-48oi) - Code examples
20. [GitHub Topics - Hexagonal Architecture Python](https://github.com/topics/hexagonal-architecture?l=python) - Open source examples

---

## Conclusion

Hexagonal Architecture (Ports and Adapters) is a proven architectural pattern that provides significant benefits for systems requiring:
- **Vendor independence** (switching TTS providers)
- **High testability** (mocking external services)
- **Long-term maintainability** (clear boundaries)
- **Multiple interfaces** (SDK, CLI, API)

For **standard-tts**, the current architecture already reflects many hexagonal principles effectively. Rather than a complete rewrite, **incremental enhancements** (use case extraction, protocol-based ports, better documentation) would provide maximum value with minimal risk.

The pattern shines in multi-provider TTS libraries like standard-tts, where abstraction layers pay dividends through vendor flexibility and comprehensive testing. However, for simple single-provider scripts, the pattern would be over-engineering.

**Final Recommendation**: Enhance current architecture with explicit use case layer and protocol-based ports while maintaining backward compatibility. Document the hexagonal principles already present to guide future development.
