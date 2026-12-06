"""Model adapters. All use plain HTTPS (requests) so there are no SDK version issues.

Spec format:  provider:model
  gemini:gemini-2.5-flash          env GEMINI_API_KEY (or GOOGLE_API_KEY)
  openai:gpt-4o-mini               env OPENAI_API_KEY, optional OPENAI_BASE_URL
                                   (any OpenAI-compatible server: Groq, OpenRouter, vLLM...)
  anthropic:claude-sonnet-4-5      env ANTHROPIC_API_KEY
  ollama:llava                     local Ollama at OLLAMA_HOST (default http://localhost:11434)
  oracle                           returns the verified answer (sanity check: must score 100%)
  random                           uniform guess baseline
"""

from __future__ import annotations

import base64
import os
import random
import time
from pathlib import Path

import requests

SYSTEM = ("You are the vision system of assistive smart glasses for a blind user. "
          "Look carefully at the image and answer the question exactly in the requested format, with no explanation.")


def _load_dotenv():
    p = Path(".env")
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def _post(url, retries=5, **kw):
    for i in range(retries):
        r = requests.post(url, timeout=120, **kw)
        if r.status_code in (429, 500, 502, 503, 529):
            time.sleep(min(60, 4 * 2 ** i))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


class Model:
    name = "base"

    def ask(self, image_path: str, question: str, task: dict) -> str:
        raise NotImplementedError


class Oracle(Model):
    name = "oracle"

    def ask(self, image_path, question, task):
        return task["answer"]


class RandomGuess(Model):
    name = "random"

    def __init__(self, seed=0):
        self.rng = random.Random(seed)

    def ask(self, image_path, question, task):
        if task["options"]:
            return self.rng.choice(task["options"])
        if task["answer_type"] == "digits":
            return str(self.rng.randint(1, 999))
        return str(self.rng.randint(1, 12))


class Gemini(Model):
    def __init__(self, model):
        self.model, self.name = model, f"gemini:{model}"
        self.key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not self.key:
            raise SystemExit("Set GEMINI_API_KEY (free key: https://aistudio.google.com/apikey)")

    def ask(self, image_path, question, task):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {"system_instruction": {"parts": [{"text": SYSTEM}]},
                "contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": _b64(image_path)}},
                                        {"text": question}]}],
                "generationConfig": {"temperature": 0}}
        j = _post(url, json=body, headers={"x-goog-api-key": self.key})
        try:
            return "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            return ""


class OpenAICompat(Model):
    def __init__(self, model):
        self.model, self.name = model, f"openai:{model}"
        self.key = os.environ.get("OPENAI_API_KEY")
        self.base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        if not self.key:
            raise SystemExit("Set OPENAI_API_KEY (and OPENAI_BASE_URL for compatible providers)")

    def ask(self, image_path, question, task):
        body = {"model": self.model, "temperature": 0, "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{_b64(image_path)}"}},
                {"type": "text", "text": question}]}]}
        j = _post(f"{self.base}/chat/completions", json=body, headers={"Authorization": f"Bearer {self.key}"})
        return j["choices"][0]["message"]["content"] or ""


class Anthropic(Model):
    def __init__(self, model):
        self.model, self.name = model, f"anthropic:{model}"
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise SystemExit("Set ANTHROPIC_API_KEY")

    def ask(self, image_path, question, task):
        body = {"model": self.model, "max_tokens": 50, "temperature": 0, "system": SYSTEM, "messages": [
            {"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _b64(image_path)}},
                {"type": "text", "text": question}]}]}
        j = _post("https://api.anthropic.com/v1/messages", json=body,
                  headers={"x-api-key": self.key, "anthropic-version": "2023-06-01"})
        return "".join(c.get("text", "") for c in j.get("content", []))


class Ollama(Model):
    def __init__(self, model):
        self.model, self.name = model, f"ollama:{model}"
        self.host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")

    def ask(self, image_path, question, task):
        j = _post(f"{self.host}/api/generate", json={
            "model": self.model, "system": SYSTEM, "prompt": question, "images": [_b64(image_path)],
            "stream": False, "options": {"temperature": 0}})
        return j.get("response", "")


def get_model(spec: str) -> Model:
    _load_dotenv()
    if spec == "oracle":
        return Oracle()
    if spec == "random":
        return RandomGuess()
    provider, _, model = spec.partition(":")
    cls = {"gemini": Gemini, "openai": OpenAICompat, "anthropic": Anthropic, "ollama": Ollama}.get(provider)
    if not cls or not model:
        raise SystemExit(f"Unknown model spec {spec!r}. Use e.g. gemini:gemini-2.5-flash, oracle, random")
    return cls(model)
