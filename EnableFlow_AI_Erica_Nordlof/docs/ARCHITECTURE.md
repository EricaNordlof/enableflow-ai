# Architecture

## Goal

Build a reusable AI enablement layer rather than one isolated chatbot.

## Layers

### Department workflows

Teams should use purpose-built workflows rather than interact directly with
raw model endpoints.

### Workflow engine

Separates deterministic logic from AI-assisted steps.

This matters because using AI for a known numeric rule creates unnecessary:

- risk
- latency
- cost
- non-determinism

### Model gateway

One interface can route requests to:

- demo provider
- Ollama
- OpenAI-compatible APIs

This keeps application logic independent of a specific provider.

### RAG

The RAG pipeline contains:

1. ingestion
2. chunking
3. vector representation
4. retrieval
5. context assembly
6. generation
7. source metadata

The live demo uses lightweight local retrieval so it remains easy to deploy.

Qdrant is included in Docker Compose as the intended vector database layer for
a production-grade embedding pipeline.

### Self-hosted inference

Ollama is included as an optional Docker profile.

That makes it possible to experiment with open-source models such as:

- Llama
- Qwen

without changing application workflow code.

## Production extensions

A production implementation should add:

- SSO
- RBAC
- approved-provider policies
- secrets manager
- real embedding service
- Qdrant collections by security boundary
- tracing
- model evaluations
- prompt versioning
- cost tracking
- retries and queues
- data-retention controls
