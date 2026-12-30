---
name: write-eval
description: Create repeatable evaluations for an agent, retriever, or other AI component.
---

# Write an evaluation

Use this skill when measuring the quality or behavior of an AI component across examples.

1. Read [the generated app architecture](../../../docs/ARCHITECTURE.md) and identify the component boundary and expected behavior to evaluate.
2. Keep ordinary tests deterministic: test schemas, routing, tool behavior, and known component outputs with fakes or fixed fixtures. Do not require live API calls or credentials in the normal test suite.
3. Put a small, versioned evaluation dataset under `evals/`. Include representative inputs, expected properties or references, and relevant metadata. Exclude secrets and unnecessary personal data.
4. Choose a small set of task-relevant metrics before running the evaluation. Prefer checks with clear interpretation, such as exact/structured correctness, retrieval relevance or recall, and groundedness against supplied context.
5. Keep evaluation execution separate from ordinary unit tests when it is slower, costly, or model-dependent. Make model and configuration inputs explicit so runs can be compared.
6. Report aggregate metrics and inspect individual failures. Group failures by cause, such as bad retrieval, missing context, invalid tool use, or answer errors; preserve examples that explain regressions.
7. Add or update deterministic regression tests for bugs found. Update the dataset or metric only when the intended behavior changes, and record that change with the evaluation.

For general LangChain or LangGraph evaluation APIs, use the official [langchain-ai/langchain-skills](https://github.com/langchain-ai/langchain-skills) guidance rather than duplicating framework instructions here.
