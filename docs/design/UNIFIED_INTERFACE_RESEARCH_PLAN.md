# Research Plan: Unified Interface Architectures

This document outlines a research plan to investigate architectural patterns for `standard-tts`, focusing on how to best structure a unified interface for multiple third-party providers.

## Objectives
- Determine the optimal package structure (Monolith vs. Plugins).
- Design a robust dependency management strategy.
- Define patterns for common interface abstractions and "capability" negotiation.
- Establish best practices for configuration and error handling.

## Research Targets

### 1. LiteLLM (LLM Unified Interface)
**Relevance:** High. Direct parallel to `standard-tts` but for LLMs. Handles 100+ providers.
**Key Investigation Areas:**
- **Dependency Management:** Verify usage of `[project.dependencies]` "extras" (e.g., `pip install litellm[openai]`). Does it ever use dynamic imports to avoid heavy deps?
- **Configuration:** How does it prioritize arguments vs. environment variables vs. config files?
- **Error Handling:** How are provider-specific errors (e.g., OpenAI `RateLimitError`) mapped to a common `liteLLM.RateLimitError`?
- **Model/Voice Mapping:** How does it handle model aliases? (e.g., `gpt-3.5` -> specific version).

### 2. py3-tts-wrapper (TTS Unified Interface)
**Relevance:** High. Domain competitor/predecessor.
**Key Investigation Areas:**
- **Audio Output:** It includes playback logic (`sounddevice`). Should `standard-tts` include playback or remain pure I/O?
- **SSML Handling:** Strategies for unifying SSML across providers that support different subsets.
- **Streaming:** Implementation details of their chunked playback vs. `standard-tts` async generators.
- **Maintenance:** Analyze commit history/issues to identify maintenance pain points in this specific domain.

### 3. Boto3 / Botocore (AWS SDK)
**Relevance:** Medium/High. Gold standard for handling hundreds of services.
**Key Investigation Areas:**
- **Data-Driven Client Generation:** Boto3 generates clients from JSON definitions (Botocore). Is this "schema-first" approach viable for TTS adapters to reduce boilerplate?
- **Waiters/Paginators:** Patterns for handling long-running async tasks (relevant for long audio generation).
- **Client vs. Resource:** Comparison of low-level `client` (1:1 API mapping) vs. high-level `resource` (OO wrapper).

### 4. Google Cloud Python (Multi-Package Monorepo)
**Relevance:** High (Governance). Represents the "Plugin/Namespace" approach.
**Key Investigation Areas:**
- **Namespace Packages:** How `google.cloud.texttospeech` and `google.cloud.storage` coexist.
- **Common Core:** What goes into `google-api-core`? (Auth, retries, logging).
- **Release Engineering:** How to manage versions for 50+ packages in one repo (Release Please, etc.).

### 5. Azure SDK for Python (Package per Service)
**Relevance:** High (Architecture).
**Key Investigation Areas:**
- **Azure Core:** Architecture of the shared `azure-core` library.
- **Pipeline Pattern:** The HTTP middleware pipeline (policies) for logging, retry, and authentication. Can `standard-tts` adopt a similar pipeline for audio post-processing?
- **Asyncio Support:** How they handle dual sync/async client generation.

## Implementation Plan

### Phase 1: Deep Dive (Days 1-2)
- [ ] **LiteLLM Analysis:** Inspect `litellm/main.py`, `litellm/utils.py`, and `pyproject.toml`.
- [ ] **TTS-Wrapper Analysis:** Review `engines/` directory and `AbstractTTS` class.
- [ ] **Azure Core:** Read `azure-core` documentation on the "Pipeline" pattern.

### Phase 2: Synthesis & Prototyping (Days 3-4)
- [ ] Create a "Namespace Package" prototype for `standard-tts` (e.g., `standard-tts-openai`) to compare dev experience against current Monolith.
- [ ] Draft a `Capability` system improvement based on findings (e.g., dynamic capability negotiation).
- [ ] Design a "Middleware" pipeline for `standard-tts` (Audio normalization -> Encoding -> Output).

### Phase 3: Decision (Day 5)
- Select architecture: **Monolith with Extras** (LiteLLM style) vs. **Core + Plugins** (Google/Azure style).
- Define the "Standard Exception Hierarchy".
