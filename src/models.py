# ABOUTME: Together AI API client wrapper with latency measurement.
# ABOUTME: Supports JSON constrained decoding, streaming, and retry logic.

import json
import os
import time
from dataclasses import dataclass


@dataclass
class InferenceResult:
    """Result from a single model inference call."""
    output: str
    ttft_ms: float          # Time to first content token
    total_ms: float         # Total generation time
    input_tokens: int
    output_tokens: int
    model_id: str
    success: bool
    error: str | None = None
    reasoning_tokens: int = 0   # Thinking tokens (Qwen3.5-9B, Qwen3-235B etc)
    reasoning_ttft_ms: float = 0  # Time to first reasoning token


def get_client():
    """Create a Together AI client. Returns None if SDK or key unavailable."""
    api_key = os.environ.get("TOGETHER_API_KEY")
    if not api_key:
        return None
    try:
        from together import Together
        return Together(api_key=api_key)
    except ImportError:
        return None


def run_inference(
    client,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    schema: dict | None = None,
    max_tokens: int = 1024,
    temperature: float = 0.1,
    max_retries: int = 2,
) -> InferenceResult:
    """Run inference against Together AI with latency measurement.

    Args:
        client: Together AI client instance.
        model_id: Model identifier (e.g. "Qwen/Qwen3.5-9B").
        system_prompt: System prompt text.
        user_prompt: User prompt (contract text).
        schema: JSON schema for constrained decoding. None = no constraint.
        max_tokens: Maximum output tokens.
        temperature: Sampling temperature.
        max_retries: Number of retries on transient failures.

    Returns:
        InferenceResult with output text and timing measurements.
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    # Build request kwargs
    kwargs = {
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }

    # Add JSON constrained decoding if schema provided
    if schema:
        kwargs["response_format"] = {
            "type": "json_object",
            "schema": schema,
        }

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            start = time.perf_counter()
            content_ttft = None
            reasoning_ttft = None
            chunks = []
            reasoning_chunks = []
            last_chunk = None

            response = client.chat.completions.create(**kwargs)

            for chunk in response:
                last_chunk = chunk

                # Guard against empty choices (thinking models, usage-only chunks)
                if not chunk.choices:
                    continue

                delta = chunk.choices[0].delta
                if not delta:
                    continue

                # Capture reasoning tokens (Qwen3 thinking models)
                reasoning_text = getattr(delta, "reasoning", None) or getattr(delta, "reasoning_content", None)
                if reasoning_text:
                    reasoning_chunks.append(reasoning_text)
                    if reasoning_ttft is None:
                        reasoning_ttft = (time.perf_counter() - start) * 1000

                # Capture content tokens
                if delta.content:
                    chunks.append(delta.content)
                    if content_ttft is None:
                        content_ttft = (time.perf_counter() - start) * 1000

            total_ms = (time.perf_counter() - start) * 1000
            output = "".join(chunks)

            # Estimate token counts from response if available
            usage = getattr(last_chunk, "usage", None) if last_chunk else None
            input_tokens = usage.prompt_tokens if usage else len(system_prompt + user_prompt) // 4
            output_tokens = usage.completion_tokens if usage else len(output) // 4

            # For thinking models: TTFT is time to first content token
            # If no content was produced, fall back to reasoning TTFT
            ttft = content_ttft or reasoning_ttft or total_ms

            # Estimate reasoning token count from chunk text
            reasoning_token_est = len("".join(reasoning_chunks)) // 4 if reasoning_chunks else 0

            return InferenceResult(
                output=output,
                ttft_ms=ttft,
                total_ms=total_ms,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                model_id=model_id,
                success=True,
                reasoning_tokens=reasoning_token_est,
                reasoning_ttft_ms=reasoning_ttft or 0,
            )

        except Exception as e:
            last_error = str(e)
            if attempt < max_retries:
                time.sleep(1.0 * (attempt + 1))  # Linear backoff

    return InferenceResult(
        output="",
        ttft_ms=0,
        total_ms=0,
        input_tokens=0,
        output_tokens=0,
        model_id=model_id,
        success=False,
        error=last_error,
        reasoning_tokens=0,
        reasoning_ttft_ms=0,
    )
