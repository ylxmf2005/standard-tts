# Python Package Architecture Research: Monorepo vs Multi-Package
## Research Report for Standard-TTS Library

**Date**: 2025-12-13
**Status**: Comprehensive Analysis
**Focus**: Architecture decision for TTS library with multiple optional engine dependencies

---

## Executive Summary

This research analyzes three architectural approaches for the standard-tts library:

1. **Single Package with Optional Extras** (Current)
2. **Monorepo with Multiple Publishable Packages** (Recommended)
3. **Separate Repositories per Engine**

**Key Recommendation**: Adopt a **uv workspace-based monorepo** with separate publishable packages for each engine adapter while maintaining a unified development and testing workflow.

**Rationale**:
- Eliminates large optional dependency installations
- Provides cleaner user experience (`pip install standard-tts-openai`)
- Maintains unified development workflow and version control
- Leverages modern Python tooling (uv workspaces) for efficient management
- Follows industry patterns from LangChain, transformers ecosystem

---

## Table of Contents

1. [Current State Analysis](#current-state-analysis)
2. [Architecture Comparison](#architecture-comparison)
3. [Python Monorepo Tools in 2025](#python-monorepo-tools-in-2025)
4. [Real-World Examples](#real-world-examples)
5. [Package Structure Patterns](#package-structure-patterns)
6. [Recommended Architecture](#recommended-architecture)
7. [Implementation Guide](#implementation-guide)
8. [CI/CD Considerations](#cicd-considerations)
9. [Migration Strategy](#migration-strategy)
10. [References](#references)

---

## Current State Analysis

### Current Architecture: Single Package with Optional Extras

**File**: `pyproject.toml`

```toml
[project]
name = "standard-tts"
dependencies = []  # No required dependencies

[project.optional-dependencies]
openai = ["openai>=1.0"]
azure = ["azure-cognitiveservices-speech>=1.25"]
coqui = ["TTS>=0.17"]  # Heavy: ~200MB with models
sherpa-onnx = ["sherpa-onnx>=1.9"]  # Heavy: ~500MB with models

cloud = ["openai>=1.0", "azure-...", "google-...", ...]
all = [...]  # Install everything: ~1GB+
```

**Installation Pattern**:
```bash
pip install standard-tts[openai]
pip install standard-tts[all]  # Downloads all dependencies
```

### Problems with Current Approach

1. **Large Optional Dependencies**: Installing `standard-tts[all]` pulls ~1GB+ of dependencies
2. **Dependency Conflicts**: User might have `transformers==4.49.0`, but `coqui-tts` requires `transformers<=4.46.2`
3. **Version Coupling**: All engines must share the same version number
4. **User Confusion**: `pip install standard-tts` installs nothing useful (no engines)
5. **Testing Complexity**: Testing all combinations requires installing all extras
6. **Documentation Sprawl**: Single README must explain all engines

### Advantages of Current Approach

1. **Simple Initial Setup**: Single repository, single `pyproject.toml`
2. **Unified Version**: All components stay in sync
3. **Easy Local Development**: All code visible in one place
4. **Single Package to Publish**: Simpler PyPI management

---

## Architecture Comparison

### Option 1: Single Package with Optional Extras (Current)

**Structure**:
```
standard-tts/
├── src/standard_tts/
│   ├── core/
│   ├── adapters/
│   │   ├── openai.py
│   │   ├── azure.py
│   │   ├── coqui.py
│   │   └── sherpa_onnx.py
│   └── ...
└── pyproject.toml
```

**Pros**:
- ✅ Simple structure
- ✅ Single repository
- ✅ Unified version

**Cons**:
- ❌ Large optional dependencies
- ❌ Version conflicts between engines
- ❌ All-or-nothing updates
- ❌ User installs code they don't need

**Verdict**: ⚠️ Works for small libraries, problematic at scale

---

### Option 2: Monorepo with Multiple Packages (Recommended)

**Structure**:
```
standard-tts/  (monorepo root)
├── packages/
│   ├── core/                    # standard-tts (core)
│   │   └── pyproject.toml
│   ├── openai/                  # standard-tts-openai
│   │   └── pyproject.toml
│   ├── azure/                   # standard-tts-azure
│   │   └── pyproject.toml
│   ├── coqui/                   # standard-tts-coqui
│   │   └── pyproject.toml
│   └── sherpa-onnx/            # standard-tts-sherpa-onnx
│       └── pyproject.toml
├── uv.lock                      # Shared lockfile
└── pyproject.toml               # Workspace root
```

**Pros**:
- ✅ **Clean User Experience**: `pip install standard-tts-openai` (only what's needed)
- ✅ **No Dependency Conflicts**: Each engine manages its own dependencies
- ✅ **Independent Versioning**: Can update one engine without touching others
- ✅ **Unified Development**: Single git repo, shared tooling
- ✅ **Smaller Install Size**: Users download only required engine (~50MB vs 1GB+)
- ✅ **Better Testing**: Test engines independently
- ✅ **Clear Documentation**: Each package has focused README

**Cons**:
- ⚠️ More complex initial setup
- ⚠️ Requires workspace-aware tooling (uv, pants, etc.)
- ⚠️ Publishing requires multiple PyPI packages
- ⚠️ Slightly more complex CI/CD (path-based triggers)

**Verdict**: ✅ **Best for production libraries with heavy dependencies**

---

### Option 3: Separate Repositories per Engine

**Structure**:
```
standard-tts-core/        (repo 1)
standard-tts-openai/      (repo 2)
standard-tts-azure/       (repo 3)
standard-tts-coqui/       (repo 4)
```

**Pros**:
- ✅ Maximum independence
- ✅ Team ownership per engine
- ✅ No shared tooling requirements

**Cons**:
- ❌ **Synchronization Nightmare**: Changes to core require updating all repos
- ❌ **Version Drift**: Hard to keep versions aligned
- ❌ **Complex Testing**: Cross-repo testing is difficult
- ❌ **Poor Developer Experience**: Need to clone multiple repos
- ❌ **CI/CD Duplication**: Each repo needs its own pipeline

**Verdict**: ❌ Avoid unless organizational constraints require it

---

## Python Monorepo Tools in 2025

### 1. uv Workspaces (Recommended) ⭐

**Overview**: Fast, modern Python package manager from Astral (creators of Ruff)

**Features**:
- Workspace support with shared lockfile
- 10-100x faster than pip/poetry
- Built-in virtual environment management
- Cargo/npm-like workflow

**Workspace Configuration**:

```toml
# pyproject.toml (root)
[tool.uv.workspace]
members = ["packages/*"]

[tool.uv]
dev-dependencies = [
    "pytest>=7.0",
    "ruff>=0.1",
    "mypy>=1.0",
]
```

```toml
# packages/openai/pyproject.toml
[project]
name = "standard-tts-openai"
version = "0.1.0"
dependencies = [
    "standard-tts-core",  # Core dependency
    "openai>=1.0",
]

[tool.uv.sources]
standard-tts-core = { workspace = true }
```

**Usage**:
```bash
# Install workspace
uv sync

# Add dependency to specific package
cd packages/openai && uv add httpx

# Run tests for specific package
uv run --package standard-tts-openai pytest

# Build all packages
uv build --all
```

**Why uv?**
- ✅ **Performance**: 10-100x faster than pip/poetry
- ✅ **Modern**: Active development, rapidly improving
- ✅ **Workspace Native**: Built for monorepos from the start
- ✅ **Single Lockfile**: Ensures consistent dependency resolution
- ✅ **Future-Proof**: Backed by Astral (well-funded, active maintenance)

**References**:
- [uv Workspace Documentation](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- [Python Monorepo with uv Tutorial](https://medium.com/@life-is-short-so-enjoy-it/python-monorepo-with-uv-f4ced6f1f425)
- [uv vs Poetry Comparison](https://medium.com/@hitorunajp/poetry-vs-uv-which-python-package-manager-should-you-use-in-2025-4212cb5e0a14)

---

### 2. Poetry with Workspaces Plugin

**Overview**: Mature, widely-used package manager with community workspace support

**Features**:
- Mature dependency resolver
- Strong community support
- Workspace plugin available

**Configuration**:
```toml
# pyproject.toml (root)
[tool.poetry]
name = "standard-tts-workspace"
packages = [
    { include = "packages/core" },
    { include = "packages/openai" },
]

[tool.poetry.dependencies]
python = "^3.9"

[tool.poetry.group.dev.dependencies]
pytest = "^7.0"
```

**Challenges**:
- ⚠️ Workspace support requires plugin (`poetry-workspace-plugin`)
- ⚠️ Slower dependency resolution than uv
- ⚠️ Complex path dependency management
- ⚠️ Lockfile can become large with multiple packages

**References**:
- [Poetry Monorepo Discussion](https://github.com/python-poetry/poetry/issues/6850)
- [Loopwerk Poetry vs uv](https://www.loopwerk.io/articles/2024/python-poetry-vs-uv/)

---

### 3. Hatch Workspaces

**Overview**: Modern build backend with workspace support

**Features**:
- PEP-compliant build backend
- Integrated testing environments
- Flexible environment management

**Limitations**:
- ⚠️ No lockfiles (as of 2024)
- ⚠️ Manual dependency management
- ⚠️ Less mature workspace features

**Verdict**: Wait for lockfile support

**References**:
- [Hatch Documentation](https://hatch.pypa.io/)
- [Python Developer Tooling Comparison](https://pydevtools.com/blog/pip-and-poetry-and-hatch-oh-my/)

---

### 4. PDM Workspaces

**Overview**: PEP-standard compliant package manager

**Features**:
- Fast dependency resolver
- PEP 582 support (optional venv-less mode)
- Workspace support

**Limitations**:
- ⚠️ Smaller community than Poetry
- ⚠️ Less mature workspace tooling than uv

---

### 5. Pants / Bazel (Enterprise Scale)

**Overview**: Build systems for massive monorepos (Google-scale)

**Use Case**: 100+ packages, multiple languages

**Verdict**: Overkill for standard-tts (overhead not justified)

**References**:
- [Pants Python Monorepo](https://www.pantsbuild.org/docs/python)
- [Bazel Python Rules](https://github.com/bazelbuild/rules_python)

---

## Real-World Examples

### 1. LangChain: Multi-Package Monorepo ⭐

**Architecture**: Monorepo with separate publishable packages

**Structure**:
```
langchain/  (monorepo)
├── libs/
│   ├── core/                # langchain-core
│   ├── community/           # langchain-community
│   ├── langchain/           # langchain (main)
│   └── partners/
│       ├── openai/          # langchain-openai
│       ├── anthropic/       # langchain-anthropic
│       └── google-genai/    # langchain-google-genai
```

**Packages**:
- `langchain-core`: Core abstractions (minimal dependencies)
- `langchain`: Main package (chains, agents)
- `langchain-community`: Third-party integrations
- `langchain-openai`, `langchain-anthropic`, etc.: Partner-specific packages

**Installation Pattern**:
```bash
pip install langchain-core           # Minimal core
pip install langchain-openai         # OpenAI integration only
pip install langchain                # Full framework
```

**Key Insights**:
- ✅ Separates core abstractions from integrations
- ✅ Independent versioning (core is more stable)
- ✅ Clean dependency boundaries
- ✅ Partner packages can be maintained independently

**References**:
- [LangChain Architecture Blog](https://blog.langchain.com/the-new-langchain-architecture-langchain-core-v0-1-langchain-community-and-a-path-to-langchain-v0-1/)
- [LangChain Repository Structure](https://python.langchain.com/docs/contributing/reference/repo_structure/)

---

### 2. Hugging Face Transformers: Single Package with Heavy Extras

**Architecture**: Single package with optional dependencies

**Dependencies**:
```toml
[project.optional-dependencies]
torch = ["torch>=1.10"]
tf = ["tensorflow>=2.6"]
accelerate = ["accelerate>=1.1.0"]
vision = ["Pillow>=10.0.1"]
audio = ["librosa", "pyctcdecode"]
```

**Installation Pattern**:
```bash
pip install transformers               # Core only
pip install transformers[torch]        # With PyTorch
pip install transformers[accelerate]   # With acceleration
```

**Dependency Management**:
- Uses `@requires` decorator for soft dependencies
- Optional imports with graceful fallback
- Dependencies checked at method call, not import time

**Key Insights**:
- ✅ Works well for unified API with multiple backends
- ⚠️ Large installation size with `[all]` extra
- ⚠️ Complex testing matrix across optional dependencies

**References**:
- [transformers PyPI](https://pypi.org/project/transformers/)
- [transformers setup.py](https://github.com/huggingface/transformers/blob/main/setup.py)
- [Import Utilities Documentation](https://huggingface.co/docs/transformers/en/internal/import_utils)

---

### 3. Coqui TTS: Single Package Pattern

**Architecture**: Single package with heavy dependencies

**Challenges**:
- Heavy dependencies (TTS library ~200MB with models)
- Version conflicts with transformers
- Large installation even for minimal use

**Lessons Learned**:
- ❌ Single package struggles with heavy ML dependencies
- ❌ Version pinning causes downstream conflicts
- ⚠️ Users frustrated by large installation sizes

**References**:
- [Coqui TTS PyPI](https://pypi.org/project/coqui-tts/)
- [Coqui TTS Issues](https://github.com/idiap/coqui-ai-TTS/issues/306)

---

### 4. TTS-Wrapper: Multi-Engine Unified Interface

**Architecture**: Single package with optional engine extras

**Similar Pattern to Current standard-tts**:
```python
from tts_wrapper import TTS
tts = TTS("aws", credentials=...)
```

**Installation**:
```bash
pip install tts-wrapper                    # Core
pip install tts-wrapper[google]            # Google only
pip install tts-wrapper[all]               # All engines
```

**Key Insights**:
- ✅ Unified interface pattern works well
- ⚠️ Single package with heavy engines can be problematic
- ✅ Optional extras provide some flexibility

**References**:
- [TTS-Wrapper GitHub](https://github.com/mediatechlab/tts-wrapper)
- [py3-tts-wrapper PyPI](https://pypi.org/project/py3-tts-wrapper/)

---

## Package Structure Patterns

### Pattern 1: Core + Engine Packages (Recommended for standard-tts)

**Directory Layout**:
```
standard-tts/  (monorepo root)
├── pyproject.toml                          # Workspace config
├── uv.lock                                 # Shared lockfile
├── README.md
├── packages/
│   ├── core/                               # standard-tts-core
│   │   ├── pyproject.toml
│   │   ├── README.md
│   │   └── src/standard_tts_core/
│   │       ├── __init__.py
│   │       ├── types.py                    # AudioResult, Voice
│   │       ├── exceptions.py               # Exception hierarchy
│   │       ├── adapters/
│   │       │   ├── base.py                 # BaseAdapter
│   │       │   └── registry.py             # Plugin discovery
│   │       └── utils/
│   │           ├── audio.py                # Audio utilities
│   │           └── normalizers.py          # Parameter normalization
│   │
│   ├── openai/                             # standard-tts-openai
│   │   ├── pyproject.toml
│   │   ├── README.md
│   │   └── src/standard_tts_openai/
│   │       ├── __init__.py
│   │       └── adapter.py                  # OpenAIAdapter
│   │
│   ├── azure/                              # standard-tts-azure
│   │   ├── pyproject.toml
│   │   └── src/standard_tts_azure/
│   │       └── adapter.py
│   │
│   ├── coqui/                              # standard-tts-coqui (heavy)
│   │   ├── pyproject.toml
│   │   └── src/standard_tts_coqui/
│   │       ├── adapter.py
│   │       └── model_manager.py            # Model downloads
│   │
│   └── sherpa-onnx/                        # standard-tts-sherpa-onnx (heavy)
│       ├── pyproject.toml
│       └── src/standard_tts_sherpa_onnx/
│           └── adapter.py
│
├── docs/
│   ├── design/
│   │   ├── DESIGN.md
│   │   └── MONOREPO_RESEARCH.md
│   └── engines/
│       ├── openai.md
│       ├── azure.md
│       └── coqui.md
│
├── examples/
│   ├── quickstart.py
│   └── streaming.py
│
└── tests/
    ├── core/                               # Core tests
    ├── openai/                             # Engine-specific tests
    └── integration/                        # Cross-package tests
```

**Package Configuration Examples**:

#### Root Workspace Configuration
```toml
# pyproject.toml (root)
[tool.uv.workspace]
members = ["packages/*"]

[tool.uv]
dev-dependencies = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "pytest-cov>=4.0",
    "mypy>=1.0",
    "ruff>=0.1",
]

[tool.ruff]
line-length = 100
target-version = "py39"
```

#### Core Package Configuration
```toml
# packages/core/pyproject.toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "standard-tts-core"
version = "0.1.0"
description = "Core interfaces and types for standard-tts"
readme = "README.md"
requires-python = ">=3.9"
dependencies = []  # Minimal dependencies

[project.optional-dependencies]
# Audio utilities (optional)
audio = ["pydub>=0.25"]
# Async utilities
async = ["httpx>=0.24"]
```

#### Engine Package Configuration
```toml
# packages/openai/pyproject.toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "standard-tts-openai"
version = "0.1.0"
description = "OpenAI TTS adapter for standard-tts"
readme = "README.md"
requires-python = ">=3.9"
dependencies = [
    "standard-tts-core==0.1.0",  # Pin to core version
    "openai>=1.0",
    "httpx>=0.24",
]

[project.entry-points."standard_tts.adapters"]
openai = "standard_tts_openai:OpenAIAdapter"

[tool.uv.sources]
standard-tts-core = { workspace = true }
```

#### Heavy Engine Package (Coqui)
```toml
# packages/coqui/pyproject.toml
[project]
name = "standard-tts-coqui"
version = "0.1.0"
description = "Coqui TTS adapter for standard-tts (local, open-source)"
dependencies = [
    "standard-tts-core==0.1.0",
    "TTS>=0.17",              # Heavy: ~200MB
    "torch>=1.13",            # Heavy: ~1GB
    "numpy>=1.20",
]

[tool.uv.sources]
standard-tts-core = { workspace = true }
```

---

### Pattern 2: Namespace Packages (PEP 420)

**Alternative Structure** using namespace packages:

```
standard-tts/
├── packages/
│   ├── core/
│   │   └── src/standard_tts/              # No __init__.py (namespace)
│   │       └── core/
│   │           └── __init__.py
│   ├── openai/
│   │   └── src/standard_tts/              # No __init__.py (namespace)
│   │       └── openai/
│   │           └── __init__.py
│   └── azure/
│       └── src/standard_tts/              # No __init__.py (namespace)
│           └── azure/
│               └── __init__.py
```

**Usage**:
```python
from standard_tts.core import TTS
from standard_tts.openai import OpenAIAdapter
```

**Pros**:
- ✅ Clean namespace (`standard_tts.*`)
- ✅ Natural package organization

**Cons**:
- ⚠️ Must use `find_namespace_packages()` in setup
- ⚠️ All packages must omit `__init__.py` in namespace dir
- ⚠️ More complex for users unfamiliar with namespaces

**Verdict**:
- Consider for v2.0 migration
- Current separate packages (`standard-tts-openai`) are simpler

**References**:
- [PEP 420 - Implicit Namespace Packages](https://peps.python.org/pep-0420/)
- [Python Namespace Packages Tutorial](https://realpython.com/python-namespace-package/)
- [Namespace Packages in Monorepo Example](https://github.com/radeklat/namespaced-libraries-monorepo)

---

### Pattern 3: Shared Dependencies Management

**Challenge**: Multiple packages may need similar dependencies

**Solution**: Shared dependency groups in root workspace

```toml
# pyproject.toml (root)
[tool.uv]
dev-dependencies = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "mypy>=1.0",
    "ruff>=0.1",
]

# All packages inherit these dev dependencies
```

**Version Synchronization**:

Option A: **Synchronized Versioning** (Simpler)
```toml
# All packages share version
# packages/*/pyproject.toml
version = "0.1.0"
```

Option B: **Independent Versioning** (More Flexible)
```toml
# packages/core/pyproject.toml
version = "0.1.0"  # Core: stable, changes infrequently

# packages/openai/pyproject.toml
version = "0.2.0"  # Adapters: update independently

# Core version pinned
dependencies = ["standard-tts-core~=0.1.0"]
```

**Recommendation for standard-tts**:
- Use **independent versioning** for engines
- Core changes are breaking, bump major version
- Engine updates are non-breaking, bump minor version

**Tools**:
- [python-semantic-release](https://python-semantic-release.readthedocs.io/en/latest/configuration/configuration-guides/monorepos.html) - Automated versioning
- [polyvers](https://github.com/ankostis/polyvers) - Independent version management

**References**:
- [Mastering Monorepo Versioning](https://amarchenko.dev/blog/2023-09-26-versioning/)
- [Streamlining Monorepo Development](https://devblogs.microsoft.com/ise/streamlining-development-through-monorepo-with-independent-release-cycles/)

---

## Recommended Architecture

### Architecture Decision: uv Workspace Monorepo

**Recommendation**: Adopt **Pattern 1: Core + Engine Packages** with **uv workspaces**

**Reasoning**:
1. ✅ **Clean User Experience**: `pip install standard-tts-openai` installs only what's needed
2. ✅ **Dependency Isolation**: Heavy engines (Coqui, Sherpa) don't pollute other packages
3. ✅ **Unified Development**: Single repo, shared tooling, easy cross-package changes
4. ✅ **Modern Tooling**: uv is fast, actively developed, built for monorepos
5. ✅ **Industry Pattern**: Follows LangChain's successful architecture
6. ✅ **Scalability**: Easy to add new engines as separate packages
7. ✅ **Independent Versioning**: Core can be stable while engines evolve

---

### Proposed Package Structure

```
standard-tts/  (monorepo)
├── pyproject.toml                          # Workspace root
├── uv.lock                                 # Shared lockfile
├── README.md                               # Overview + installation guide
├── LICENSE
├── .github/
│   └── workflows/
│       ├── ci.yml                          # Run tests on all packages
│       ├── publish-core.yml                # Publish core package
│       └── publish-engine.yml              # Publish engine packages
│
├── packages/
│   ├── core/                               # standard-tts-core
│   │   ├── pyproject.toml                  # version = "0.1.0"
│   │   ├── README.md
│   │   └── src/standard_tts_core/
│   │       ├── __init__.py
│   │       ├── types.py                    # AudioResult, Voice, Capabilities
│   │       ├── exceptions.py               # Exception hierarchy
│   │       ├── facade.py                   # TTS facade class
│   │       ├── adapters/
│   │       │   ├── base.py                 # BaseAdapter ABC
│   │       │   └── registry.py             # Plugin discovery via entry_points
│   │       └── utils/
│   │           ├── audio.py                # Audio format detection, conversion
│   │           ├── normalizers.py          # Speed/pitch normalization
│   │           └── cache.py                # Synthesis result caching
│   │
│   ├── openai/                             # standard-tts-openai
│   │   ├── pyproject.toml
│   │   ├── README.md
│   │   └── src/standard_tts_openai/
│   │       ├── __init__.py
│   │       └── adapter.py                  # OpenAIAdapter(BaseAdapter)
│   │
│   ├── azure/                              # standard-tts-azure
│   │   ├── pyproject.toml
│   │   ├── README.md
│   │   └── src/standard_tts_azure/
│   │       └── adapter.py
│   │
│   ├── google/                             # standard-tts-google
│   │   └── ...
│   │
│   ├── elevenlabs/                         # standard-tts-elevenlabs
│   │   └── ...
│   │
│   ├── polly/                              # standard-tts-polly
│   │   └── ...
│   │
│   ├── edge/                               # standard-tts-edge
│   │   └── ...
│   │
│   ├── coqui/                              # standard-tts-coqui (heavy)
│   │   ├── pyproject.toml
│   │   ├── README.md
│   │   └── src/standard_tts_coqui/
│   │       ├── __init__.py
│   │       ├── adapter.py
│   │       └── model_manager.py            # Download and manage models
│   │
│   ├── fish/                               # standard-tts-fish
│   │   └── ...
│   │
│   └── sherpa-onnx/                        # standard-tts-sherpa-onnx (heavy)
│       ├── pyproject.toml
│       └── src/standard_tts_sherpa_onnx/
│           ├── adapter.py
│           └── model_manager.py
│
├── docs/
│   ├── index.md                            # Documentation home
│   ├── quickstart.md
│   ├── design/
│   │   ├── DESIGN.md
│   │   └── ARCHITECTURE.md
│   └── engines/                            # Per-engine docs
│       ├── openai.md
│       ├── azure.md
│       ├── coqui.md
│       └── ...
│
├── examples/
│   ├── quickstart.py
│   ├── streaming.py
│   ├── voice_cloning.py
│   └── cli_usage.sh
│
└── tests/
    ├── core/                               # Core package tests
    │   ├── test_types.py
    │   ├── test_exceptions.py
    │   └── test_registry.py
    ├── openai/                             # OpenAI adapter tests
    │   └── test_adapter.py
    ├── azure/
    │   └── test_adapter.py
    └── integration/                        # Cross-package tests
        └── test_all_engines.py
```

---

## Implementation Guide

### Step 1: Initialize uv Workspace

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Initialize workspace
cd standard-tts
uv init --workspace

# Create packages directory
mkdir -p packages/{core,openai,azure,google,elevenlabs,polly,edge,coqui,fish,sherpa-onnx}
```

### Step 2: Configure Root Workspace

Create `pyproject.toml` at root:

```toml
[tool.uv.workspace]
members = ["packages/*"]

[tool.uv]
dev-dependencies = [
    "pytest>=7.0",
    "pytest-asyncio>=0.21",
    "pytest-cov>=4.0",
    "pytest-mock>=3.10",
    "mypy>=1.0",
    "ruff>=0.1",
    "build>=1.0",
]

[tool.ruff]
line-length = 100
target-version = "py39"
select = ["E", "F", "W", "I", "UP", "B", "C4"]
ignore = ["E501"]

[tool.ruff.lint.isort]
known-first-party = ["standard_tts_core", "standard_tts_openai"]

[tool.mypy]
python_version = "3.9"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

### Step 3: Create Core Package

```bash
cd packages/core
uv init --lib
```

Configure `packages/core/pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "standard-tts-core"
version = "0.1.0"
description = "Core interfaces and types for standard-tts unified TTS library"
readme = "README.md"
license = { text = "MIT" }
requires-python = ">=3.9"
authors = [
    { name = "Standard-TTS Contributors" }
]
keywords = ["tts", "text-to-speech", "speech-synthesis"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Multimedia :: Sound/Audio :: Speech",
]
dependencies = []

[project.optional-dependencies]
audio = ["pydub>=0.25"]
async = ["httpx>=0.24"]

[project.urls]
Homepage = "https://github.com/standard-tts/standard-tts"
Documentation = "https://standard-tts.readthedocs.io"
Repository = "https://github.com/standard-tts/standard-tts"

[tool.hatch.build.targets.wheel]
packages = ["src/standard_tts_core"]
```

Create `packages/core/README.md`:

```markdown
# standard-tts-core

Core interfaces and types for the standard-tts unified TTS library.

## Installation

```bash
pip install standard-tts-core
```

This package provides base classes and types for building TTS engine adapters.
End users should install engine-specific packages like `standard-tts-openai`.

## For Adapter Developers

```python
from standard_tts_core.adapters import BaseAdapter
from standard_tts_core.types import AudioResult, EngineCapabilities

class MyAdapter(BaseAdapter):
    ENGINE_NAME = "my-engine"
    CAPABILITIES = EngineCapabilities(...)

    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        # Implementation
        pass
```

See [documentation](https://standard-tts.readthedocs.io) for details.
```

### Step 4: Create Engine Packages

**OpenAI Example**:

```bash
cd packages/openai
uv init --lib
```

Configure `packages/openai/pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "standard-tts-openai"
version = "0.1.0"
description = "OpenAI TTS adapter for standard-tts"
readme = "README.md"
license = { text = "MIT" }
requires-python = ">=3.9"
dependencies = [
    "standard-tts-core==0.1.0",
    "openai>=1.0",
    "httpx>=0.24",
]

[project.entry-points."standard_tts.adapters"]
openai = "standard_tts_openai:OpenAIAdapter"

[tool.uv.sources]
standard-tts-core = { workspace = true }

[tool.hatch.build.targets.wheel]
packages = ["src/standard_tts_openai"]
```

Create `packages/openai/README.md`:

```markdown
# standard-tts-openai

OpenAI TTS adapter for standard-tts.

## Installation

```bash
pip install standard-tts-openai
```

## Usage

```python
from standard_tts_core import TTS

tts = TTS("openai", api_key="sk-...")
result = tts.synthesize("Hello world", voice="alloy")
result.save("output.mp3")
```

## Supported Features

- ✅ Streaming synthesis
- ✅ Multiple voices (alloy, echo, fable, onyx, nova, shimmer)
- ✅ Speed control (0.25 - 4.0)
- ✅ HD quality model (tts-1-hd)

See [documentation](https://standard-tts.readthedocs.io/engines/openai) for details.
```

### Step 5: Implement Plugin Discovery

**In `packages/core/src/standard_tts_core/adapters/registry.py`**:

```python
from importlib.metadata import entry_points
from typing import Dict, Type
from .base import BaseAdapter

class AdapterRegistry:
    """Registry for TTS engine adapters using entry_points."""

    def __init__(self):
        self._adapters: Dict[str, Type[BaseAdapter]] = {}
        self._discover_adapters()

    def _discover_adapters(self) -> None:
        """Discover adapters via entry_points."""
        eps = entry_points(group="standard_tts.adapters")
        for ep in eps:
            try:
                adapter_class = ep.load()
                self._adapters[ep.name] = adapter_class
            except Exception as e:
                # Log warning but don't fail
                print(f"Warning: Failed to load adapter {ep.name}: {e}")

    def get(self, name: str) -> Type[BaseAdapter]:
        """Get adapter by name."""
        if name not in self._adapters:
            raise ValueError(
                f"Adapter '{name}' not found. "
                f"Available: {list(self._adapters.keys())}"
            )
        return self._adapters[name]

    def list_engines(self) -> list[str]:
        """List available engine names."""
        return list(self._adapters.keys())

# Global registry instance
_registry = AdapterRegistry()

def get_adapter(name: str) -> Type[BaseAdapter]:
    """Get adapter by name from global registry."""
    return _registry.get(name)

def list_engines() -> list[str]:
    """List available engines."""
    return _registry.list_engines()
```

**In `packages/core/src/standard_tts_core/facade.py`**:

```python
from .adapters.registry import get_adapter
from .adapters.base import BaseAdapter

class TTS:
    """Unified TTS interface facade."""

    def __init__(self, engine: str, **config):
        """Initialize TTS with specified engine.

        Args:
            engine: Engine name (e.g., 'openai', 'azure')
            **config: Engine-specific configuration
        """
        adapter_class = get_adapter(engine)
        self._adapter: BaseAdapter = adapter_class(**config)

    def synthesize(self, text: str, voice: str, **kwargs):
        """Synthesize speech from text."""
        return self._adapter.synthesize(text, voice, **kwargs)

    def list_voices(self, language: str = None):
        """List available voices."""
        return self._adapter.list_voices(language=language)

    # ... other methods
```

### Step 6: Install and Test

```bash
# Install entire workspace (all packages + dev dependencies)
uv sync

# Run tests for specific package
uv run --package standard-tts-core pytest tests/core

# Run tests for all packages
uv run pytest

# Build all packages
uv build --all

# Build specific package
cd packages/openai && uv build
```

### Step 7: Publishing Packages

```bash
# Build packages
uv build --all

# Publish to PyPI (requires PyPI credentials)
uv publish packages/core/dist/*
uv publish packages/openai/dist/*
# ... repeat for each package

# Or publish all at once
for pkg in packages/*/dist/*.whl; do
    uv publish "$pkg"
done
```

---

## CI/CD Considerations

### GitHub Actions Workflow Strategy

**Challenge**: Need to detect which packages changed and test/publish only those

**Solution**: Use path filters and matrix builds

#### 1. CI Workflow for Testing

`.github/workflows/ci.yml`:

```yaml
name: CI

on:
  pull_request:
    paths:
      - 'packages/**'
      - 'tests/**'
      - 'pyproject.toml'
      - 'uv.lock'
  push:
    branches: [main]

jobs:
  detect-changes:
    runs-on: ubuntu-latest
    outputs:
      packages: ${{ steps.changes.outputs.packages }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Detect changed packages
        id: changes
        run: |
          # Get changed files
          if [ "${{ github.event_name }}" = "pull_request" ]; then
            CHANGED=$(git diff --name-only ${{ github.event.pull_request.base.sha }} ${{ github.sha }})
          else
            CHANGED=$(git diff --name-only HEAD^ HEAD)
          fi

          # Extract package names
          PACKAGES=$(echo "$CHANGED" | grep '^packages/' | cut -d'/' -f2 | sort -u | jq -R -s -c 'split("\n")[:-1]')
          echo "packages=$PACKAGES" >> $GITHUB_OUTPUT

  test:
    needs: detect-changes
    if: needs.detect-changes.outputs.packages != '[]'
    runs-on: ubuntu-latest
    strategy:
      matrix:
        package: ${{ fromJson(needs.detect-changes.outputs.packages) }}
        python-version: ['3.9', '3.10', '3.11', '3.12']

    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install dependencies
        run: uv sync

      - name: Run tests for ${{ matrix.package }}
        run: |
          uv run --package standard-tts-${{ matrix.package }} pytest tests/${{ matrix.package }}

      - name: Run type checking
        run: |
          uv run mypy packages/${{ matrix.package }}/src

      - name: Run linting
        run: |
          uv run ruff check packages/${{ matrix.package }}/src

  test-integration:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh

      - name: Install dependencies
        run: uv sync

      - name: Run integration tests
        run: uv run pytest tests/integration
```

#### 2. Publishing Workflow

`.github/workflows/publish.yml`:

```yaml
name: Publish Packages

on:
  push:
    tags:
      - 'v*'
  workflow_dispatch:
    inputs:
      packages:
        description: 'Packages to publish (comma-separated, e.g., core,openai)'
        required: true
        default: 'all'

jobs:
  detect-version:
    runs-on: ubuntu-latest
    outputs:
      packages: ${{ steps.packages.outputs.list }}
    steps:
      - uses: actions/checkout@v4

      - name: Determine packages to publish
        id: packages
        run: |
          if [ "${{ github.event_name }}" = "workflow_dispatch" ]; then
            if [ "${{ github.event.inputs.packages }}" = "all" ]; then
              PACKAGES=$(ls packages/ | jq -R -s -c 'split("\n")[:-1]')
            else
              PACKAGES=$(echo "${{ github.event.inputs.packages }}" | tr ',' '\n' | jq -R -s -c 'split("\n")[:-1]')
            fi
          else
            # For tag pushes, publish all packages
            PACKAGES=$(ls packages/ | jq -R -s -c 'split("\n")[:-1]')
          fi
          echo "list=$PACKAGES" >> $GITHUB_OUTPUT

  publish:
    needs: detect-version
    runs-on: ubuntu-latest
    strategy:
      matrix:
        package: ${{ fromJson(needs.detect-version.outputs.packages) }}

    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh

      - name: Build package
        run: |
          cd packages/${{ matrix.package }}
          uv build

      - name: Publish to PyPI
        env:
          UV_PUBLISH_TOKEN: ${{ secrets.PYPI_API_TOKEN }}
        run: |
          uv publish packages/${{ matrix.package }}/dist/*
```

### Best Practices

1. **Path Filters**: Only run CI for changed packages
2. **Matrix Builds**: Test across Python versions in parallel
3. **Caching**: Cache uv dependencies between runs
4. **Separate Workflows**: Different workflows for test vs publish
5. **Manual Publishing**: Use `workflow_dispatch` for manual package releases

**References**:
- [Handling CI/CD in Python Monorepo](https://www.kazis.dev/blogs/python-packages-mono-repo-ci)
- [Creating Separate Monorepo CI/CD Pipelines](https://blog.logrocket.com/creating-separate-monorepo-ci-cd-pipelines-github-actions/)
- [Python Packaging User Guide - Publishing with GitHub Actions](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)

---

## Migration Strategy

### Phase 1: Setup Workspace (Week 1)

**Goal**: Establish monorepo structure without breaking existing code

1. Create workspace root `pyproject.toml`
2. Move existing code to `packages/core/`
3. Initialize uv workspace
4. Update CI to use uv

**Commands**:
```bash
# Create workspace structure
mkdir -p packages/core
mv src packages/core/
mv pyproject.toml packages/core/

# Create root workspace config
cat > pyproject.toml << 'EOF'
[tool.uv.workspace]
members = ["packages/*"]
EOF

# Initialize uv
uv init --workspace
uv sync
```

**Verification**:
- ✅ All existing tests pass
- ✅ `uv sync` installs dependencies
- ✅ CI runs successfully

---

### Phase 2: Extract Core Package (Week 2)

**Goal**: Separate core functionality from adapters

1. Create `packages/core/` with minimal dependencies
2. Move types, exceptions, base adapter to core
3. Keep all adapters in core temporarily (not yet separated)
4. Update imports to use `standard_tts_core`

**File Moves**:
```bash
packages/core/src/standard_tts_core/
├── __init__.py           # Main exports
├── types.py              # AudioResult, Voice, etc.
├── exceptions.py         # Exception hierarchy
├── facade.py             # TTS class
├── adapters/
│   ├── base.py           # BaseAdapter
│   ├── registry.py       # Plugin registry
│   ├── openai.py         # Keep temporarily
│   ├── azure.py
│   └── ...
└── utils/
    ├── audio.py
    └── normalizers.py
```

**Testing**:
- ✅ Core package builds independently
- ✅ All tests updated to import from `standard_tts_core`

---

### Phase 3: Extract First Engine (Week 3)

**Goal**: Prove the multi-package pattern works

1. Create `packages/openai/`
2. Move OpenAI adapter from core to openai package
3. Configure entry_points
4. Test plugin discovery

**New Structure**:
```
packages/
├── core/                           # standard-tts-core
│   └── src/standard_tts_core/
│       └── adapters/
│           ├── openai.py           # REMOVED
│           └── registry.py         # Updated for entry_points
└── openai/                         # standard-tts-openai (NEW)
    ├── pyproject.toml
    └── src/standard_tts_openai/
        └── adapter.py              # OpenAIAdapter
```

**Verification**:
- ✅ `pip install -e packages/core -e packages/openai` works
- ✅ Plugin discovery finds OpenAI adapter
- ✅ `TTS("openai")` initializes correctly
- ✅ OpenAI tests pass

---

### Phase 4: Extract Remaining Engines (Week 4-5)

**Goal**: Migrate all engines to separate packages

1. Extract one engine per day: azure, google, elevenlabs, polly, edge
2. For each engine:
   - Create `packages/{engine}/`
   - Move adapter code
   - Configure entry_points
   - Update tests
   - Verify plugin discovery

**Progress Tracking**:
- Day 1: Azure ✅
- Day 2: Google ✅
- Day 3: ElevenLabs ✅
- Day 4: Polly ✅
- Day 5: Edge ✅

---

### Phase 5: Extract Heavy Engines (Week 6)

**Goal**: Isolate heavy dependencies (Coqui, Sherpa-ONNX, Fish)

1. Extract Coqui TTS adapter
2. Extract Sherpa-ONNX adapter
3. Extract Fish Audio adapter
4. Verify no dependency conflicts

**Benefit Validation**:
- ✅ `pip install standard-tts-openai` is <10MB (was >500MB before)
- ✅ No transformers version conflicts
- ✅ Users can install only what they need

---

### Phase 6: Documentation & Publishing (Week 7)

**Goal**: Update documentation and publish packages

1. Update main README with new installation instructions
2. Create per-package READMEs
3. Update documentation site
4. Publish to PyPI:
   - `standard-tts-core` (v0.1.0)
   - `standard-tts-openai` (v0.1.0)
   - ... (all engines)

**Migration Guide for Users**:

```markdown
# Migration Guide: v0.0.x → v0.1.0

## Old (Single Package with Extras)
```bash
pip install standard-tts[openai]
```

## New (Separate Engine Packages)
```bash
pip install standard-tts-core standard-tts-openai
```

## Code Changes
No changes required! The API remains the same:

```python
from standard_tts_core import TTS  # Updated import
tts = TTS("openai", api_key="...")
```
```

---

### Phase 7: Optimize CI/CD (Week 8)

**Goal**: Implement efficient CI/CD for monorepo

1. Add path-based test triggers
2. Implement matrix builds for changed packages
3. Setup automated publishing workflow
4. Add integration tests

**CI/CD Enhancements**:
- ✅ Only test changed packages
- ✅ Parallel testing across Python versions
- ✅ Automated publishing on tag push
- ✅ Integration tests verify cross-package compatibility

---

### Rollback Plan

If issues arise during migration:

1. **Phase 1-2**: Simply revert commits (no breaking changes)
2. **Phase 3-4**: Keep both old and new imports working temporarily
3. **Phase 5-6**: Publish packages as pre-release (`0.1.0rc1`)
4. **Phase 7**: Can revert to manual publishing if CI fails

**Risk Mitigation**:
- Use pre-release versions during migration
- Keep old package available on PyPI during transition
- Provide migration guide and support

---

## Advantages and Disadvantages Summary

### Single Package with Optional Extras (Current)

| Pros | Cons |
|------|------|
| ✅ Simple setup | ❌ Large installation (1GB+ with [all]) |
| ✅ Single version | ❌ Dependency conflicts (e.g., transformers) |
| ✅ Easy publishing | ❌ All-or-nothing updates |
| ✅ Unified documentation | ❌ User installs unused code |
| | ❌ Complex testing matrix |

**Best For**: Small libraries (<5 optional dependencies), lightweight dependencies

---

### Monorepo with Multiple Packages (Recommended)

| Pros | Cons |
|------|------|
| ✅ Clean user experience | ⚠️ Initial setup complexity |
| ✅ Small install size (~50MB per engine) | ⚠️ Requires workspace tooling |
| ✅ No dependency conflicts | ⚠️ Multiple PyPI packages |
| ✅ Independent versioning | ⚠️ More complex CI/CD |
| ✅ Focused documentation | |
| ✅ Easier testing | |
| ✅ Industry standard pattern | |

**Best For**: Libraries with heavy dependencies, multiple optional features, production use

---

### Separate Repositories (Not Recommended)

| Pros | Cons |
|------|------|
| ✅ Maximum independence | ❌ Synchronization nightmare |
| ✅ Team ownership | ❌ Version drift |
| | ❌ Complex testing |
| | ❌ Poor developer experience |
| | ❌ Duplicated CI/CD |

**Best For**: Organizations with strict repo boundaries, independent teams

---

## Cost-Benefit Analysis

### Metrics Comparison

| Metric | Single Package | Monorepo | Multi-Repo |
|--------|---------------|----------|------------|
| **Installation Size** | ~1GB (all extras) | ~50MB per engine | ~50MB per engine |
| **Setup Time** | 5 min | 15 min | 30 min |
| **Dependency Conflicts** | High | Low | None |
| **User Experience** | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Developer Experience** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **CI/CD Complexity** | Low | Medium | High |
| **Version Management** | Coupled | Independent | Independent |
| **Testing Complexity** | High | Medium | High |
| **Documentation Clarity** | Medium | High | High |

---

## Conclusion

### Final Recommendation

**Adopt monorepo with multiple packages using uv workspaces**

**Reasoning**:
1. **User Impact**: Dramatically improves installation experience (50MB vs 1GB)
2. **Dependency Management**: Eliminates version conflicts
3. **Scalability**: Easy to add new engines without affecting existing ones
4. **Industry Alignment**: Follows successful patterns from LangChain, transformers
5. **Modern Tooling**: Leverages uv's speed and workspace features
6. **Flexibility**: Supports independent versioning while maintaining unified development

**Implementation Timeline**: 8 weeks (phased migration with rollback plan)

**Risk Level**: Low (gradual migration with pre-releases)

---

## Appendix: Additional Resources

### Tools and Documentation

**uv Workspace**:
- [Official Documentation](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- [Python Monorepo with uv Tutorial](https://medium.com/@life-is-short-so-enjoy-it/python-monorepo-with-uv-f4ced6f1f425)
- [uv Monorepo Examples (GitHub)](https://github.com/JasperHG90/uv-monorepo)

**Python Monorepo Patterns**:
- [Python Monorepo by Tweag](https://www.tweag.io/blog/2023-04-04-python-monorepo-1/)
- [Opendoor Python Monorepo](https://medium.com/opendoor-labs/our-python-monorepo-d34028f2b6fa)
- [Building a Monorepo with Python (Earthly)](https://earthly.dev/blog/python-monorepo/)

**Real-World Examples**:
- [LangChain Architecture](https://blog.langchain.com/the-new-langchain-architecture-langchain-core-v0-1-langchain-community-and-a-path-to-langchain-v0-1/)
- [LangChain Repository Structure](https://python.langchain.com/docs/contributing/reference/repo_structure/)
- [transformers Package](https://github.com/huggingface/transformers)

**CI/CD for Monorepos**:
- [CI/CD in Python Monorepo](https://www.kazis.dev/blogs/python-packages-mono-repo-ci)
- [Monorepo with GitHub Actions](https://blog.logrocket.com/creating-separate-monorepo-ci-cd-pipelines-github-actions/)
- [Python Packaging Guide - GitHub Actions](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)

**Version Management**:
- [Monorepo Versioning Best Practices](https://amarchenko.dev/blog/2023-09-26-versioning/)
- [python-semantic-release for Monorepos](https://python-semantic-release.readthedocs.io/en/latest/configuration/configuration-guides/monorepos.html)
- [Independent Version Management](https://devblogs.microsoft.com/ise/streamlining-development-through-monorepo-with-independent-release-cycles/)

**Namespace Packages**:
- [PEP 420 - Implicit Namespace Packages](https://peps.python.org/pep-0420/)
- [Python Namespace Package Tutorial](https://realpython.com/python-namespace-package/)
- [Packaging Namespace Packages Guide](https://packaging.python.org/en/latest/guides/packaging-namespace-packages/)

**Package Management Tools Comparison**:
- [Poetry vs uv in 2025](https://medium.com/@hitorunajp/poetry-vs-uv-which-python-package-manager-should-you-use-in-2025-4212cb5e0a14)
- [Beyond Hypermodern: Python is easy now](https://rdrn.me/postmodern-python/)
- [Python Package Managers Compared](https://medium.com/@digitalpower/comparing-the-best-python-project-managers-46061072bc3f)

---

## References

### Research Sources

1. [Comparing the best Python project managers](https://medium.com/@digitalpower/comparing-the-best-python-project-managers-46061072bc3f)
2. [Beyond Hypermodern: Python is easy now](https://rdrn.me/postmodern-python/)
3. [Poetry vs UV (2025)](https://medium.com/@hitorunajp/poetry-vs-uv-which-python-package-manager-should-you-use-in-2025-4212cb5e0a14)
4. [Python monorepo with uv and pex](https://chrismati.cz/posts/uv-pex-monorepo/)
5. [Python Monorepo by Tweag](https://www.tweag.io/blog/2023-04-04-python-monorepo-1/)
6. [Opendoor Python Monorepo](https://medium.com/opendoor-labs/our-python-monorepo-d34028f2b6fa)
7. [Dependencies in Python Packaging](https://kfchou.github.io/package-depdencies/)
8. [LangChain Architecture Blog](https://blog.langchain.com/the-new-langchain-architecture-langchain-core-v0-1-langchain-community-and-a-path-to-langchain-v0-1/)
9. [LangChain Repository Structure](https://python.langchain.com/docs/contributing/reference/repo_structure/)
10. [transformers PyPI](https://pypi.org/project/transformers/)
11. [Coqui TTS PyPI](https://pypi.org/project/coqui-tts/)
12. [TTS-Wrapper GitHub](https://github.com/mediatechlab/tts-wrapper)
13. [uv Workspace Documentation](https://docs.astral.sh/uv/concepts/projects/workspaces/)
14. [Python Monorepo with uv (Medium)](https://medium.com/@life-is-short-so-enjoy-it/python-monorepo-with-uv-f4ced6f1f425)
15. [uv-monorepo Example (GitHub)](https://github.com/JasperHG90/uv-monorepo)
16. [Monorepo Versioning Best Practices](https://amarchenko.dev/blog/2023-09-26-versioning/)
17. [python-semantic-release for Monorepos](https://python-semantic-release.readthedocs.io/en/latest/configuration/configuration-guides/monorepos.html)
18. [CI/CD in Python Monorepo](https://www.kazis.dev/blogs/python-packages-mono-repo-ci)
19. [Monorepo with GitHub Actions](https://blog.logrocket.com/creating-separate-monorepo-ci-cd-pipelines-github-actions/)
20. [PEP 420 - Implicit Namespace Packages](https://peps.python.org/pep-0420/)
21. [Real Python - Namespace Packages](https://realpython.com/python-namespace-package/)
22. [Packaging Namespace Packages Guide](https://packaging.python.org/en/latest/guides/packaging-namespace-packages/)

---

**Document Version**: 1.0
**Last Updated**: 2025-12-13
**Author**: Research conducted for standard-tts project
**Status**: Final Recommendation
