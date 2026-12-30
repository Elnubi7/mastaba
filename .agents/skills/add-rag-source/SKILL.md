---
name: add-rag-source
description: Add and register a source or retriever in the generated RAG architecture.
---

# Add a RAG source

Use this skill when adding a data source, ingestion path, or retrieval implementation.

1. Read the target application's architecture guide and relevant package modules, especially the RAG, repository, and embedding rules.
2. Define the source's input, document text, and metadata contract. Preserve useful provenance such as source ID, location, and timestamps; validate incoming data and set upload or size limits where relevant.
3. Add ingestion and/or retriever code in its own module under `src/<package>/rag/`. Keep database access in `repositories/`; RAG code must use repository interfaces rather than SQL.
4. Register the retriever in the registry in `rag/`. Keep source-specific behavior behind that registration boundary.
5. Use the shared embeddings interface. Record the embedding model and vector dimension with the indexed data. A model or dimension change requires a database migration and re-indexing; do not mix incompatible vectors.
6. Make ingestion safe to repeat where practical, and define how updates and removals affect indexed records and metadata.
7. Add deterministic tests for parsing, metadata, ingestion behavior, registry lookup, and retrieval results. Fake embeddings and repositories; ordinary tests must not require live API calls.

For general LangChain or LangGraph retriever APIs, use the official [langchain-ai/langchain-skills](https://github.com/langchain-ai/langchain-skills) guidance rather than duplicating framework instructions here.
