"""Minimal LLM wrapper. Supports Anthropic and OpenAI via env vars.

LLM_PROVIDER = anthropic | openai   (default: anthropic)
AGENT_MODEL  = model used to write sequences
JUDGE_MODEL  = model used to judge sequences
"""
import json
import os
import re


def provider():
    return os.environ.get("LLM_PROVIDER", "anthropic").lower()


def complete(system, user, model, temperature=0.7, max_tokens=4000):
    p = provider()
    if p == "anthropic":
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    if p == "openai":
        from openai import OpenAI, BadRequestError
        client = OpenAI()
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": user}]
        try:
            resp = client.chat.completions.create(
                model=model, temperature=temperature, messages=messages)
        except BadRequestError as e:
            # Some reasoning models only accept the default temperature.
            if "temperature" not in str(e).lower():
                raise
            resp = client.chat.completions.create(model=model, messages=messages)
        return resp.choices[0].message.content
    raise ValueError(f"Unknown LLM_PROVIDER: {p}")


def extract_json(text):
    """Pull the first JSON object out of a model reply (handles ```json fences)."""
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fence:
        return json.loads(fence.group(1))
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model output")
    return json.loads(text[start:end + 1])
