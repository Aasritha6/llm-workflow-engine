# Measuring LLM applications

Three numbers matter for every LLM call: latency, tokens and cost. Latency is dominated by output length because tokens are generated one at a time. Prompt tokens are cheaper than completion tokens on most hosted APIs; for example, in December 2026 Groq listed gpt-oss-120b at $0.33 per million input tokens and $0.71 per million output tokens.

APIs that follow the OpenAI format return a usage object with prompt_tokens and completion_tokens. These should be logged per call rather than estimated, since estimates based on characters or words can be off by 30 percent or more for code and non-English text.

For a pipeline, wall-clock time and summed LLM time are different. If two steps run in parallel, wall-clock time is roughly the slower of the two, while summed LLM time counts both. Comparing the two shows how much parallelism is actually saving.

Quality is harder to measure. Common approaches are reference answers with exact-match or overlap metrics, LLM-as-judge scoring against a rubric, and human review of a sample. For retrieval specifically, recall at k measures whether the passage containing the answer is among the top k results.

Deterministic mock models are useful in tests. They let the orchestration logic, retries and data flow be tested in CI without network access or API cost, while a smaller set of tests runs against a real model.
