---
name: llm-engineering
description: Add or change provider-independent chat, structured output, or embedding behavior.
---

# LLM engineering

Use this skill when integrating chat models, structured generation, embeddings, or provider configuration in a Python application.

1. Inspect the shared request and response contracts and provider registry. Keep provider-specific options inside the provider adapter.
2. Represent messages, tool calls, and structured outputs with validated common types. Validate provider responses before returning them to application code.
3. Read credentials from environment-backed configuration. Set explicit timeouts and bounded retries, and avoid logging prompts, secrets, or full provider errors.
4. For embeddings, record the model and vector dimension with stored data and reject incompatible index operations.
5. Keep provider selection and model names configurable. Give errors enough context to identify configuration or timeout failures without exposing credentials.
6. Test adapter behavior with fake models and embeddings, including malformed outputs and provider failures. Ordinary tests must not make model calls.

For LangChain-specific APIs, consult the official [langchain-ai/langchain-skills](https://github.com/langchain-ai/langchain-skills) repository.
