"""chat_api_0079 -- the API driver's backends, their prices and the run's budget (order 0079; Nick, 2026-12-03: "what
if we use the claude api? we have 100$ in credits there", then "yes" to the driver).

- `Claude`: the Claude API through the `anthropic` SDK (the beta endpoint, for the server-side refusal fallback). The
  system prompt is cached (`cache_control`): Cubby's side sends the character sheet there, so every call after a
  conversation's first reads it at the cache price. Sonnet 5.5 runs at `low` effort with thinking off
  (`between_tools`) by default: a chat reply is one to three sentences. A refusal that the fallback does not rescue
  comes back as `stop == "refusal"` with no text; the driver leaves that turn for a later run.
- `OpenAICompat`: an OpenAI-compatible server (vLLM) for the go-live redraft with an open-weight model.
- `Fake`: scripted replies, for the tests (no network).
- **The key** comes from the environment: `CLAUDE_API_KEY` (Nick's Windows user variable), else `ANTHROPIC_API_KEY`;
  on Windows also from the user variables themselves, for a shell started before the variable was set. It is handed
  to the client as `api_key` and never printed, logged or written.
- `cost` prices a call from its usage fields (`PRICES`, $ per million tokens: input, output, 5-minute cache write,
  cache read; Anthropic's table of 2026-11-03); a model the table lacks is priced at the table's dearest, so the
  budget errs high. `Budget` refuses the next call once the run's spend (its ledger, across restarts) reaches the limit.
- A rate limit, an overload, a 5xx or a dropped connection backs off exponentially (`retry-after` when the API gives
  one), up to `TRIES` times.

Wired: STANDALONE (`chat_driver_0079.py`).
"""
from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import random
import sys
import threading
import time

from validation.sft.chat_rows_0079 import Stop

__wiring__ = "STANDALONE"

PRICES = {"claude-sonnet-5-5": (2.0, 10.0, 2.5, 0.10), "claude-sonnet-5": (2.0, 10.0, 2.5, 0.20),
          "claude-opus-5-5": (4.0, 20.0, 5.0, 0.20), "claude-opus-5": (5.0, 25.0, 6.25, 0.50),
          "claude-opus-4-8": (5.0, 25.0, 6.25, 0.50), "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01)}
FALLBACK_OK = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5")   # Haiku 5.5 has no server-side fallback
TRIES = 8
SLEEP = time.sleep
WRITER = {"claude-api": "Claude API", "openai-compatible": "an open-weight model (OpenAI-compatible server)",
          "fake": "a test's scripted writer"}


class Again(Exception):
    """A call worth trying again (rate limit, overload, 5xx, a dropped connection), with the server's wait if given."""

    def __init__(self, what: str, after: float | None = None):
        super().__init__(what)
        self.after = after


class OverBudget(Stop):
    """The run's spend reached its budget: no call is started."""


@dataclasses.dataclass
class Reply:
    text: str
    model: str
    usage: dict
    stop: str | None = None


def retry(fn):
    for k in range(TRIES):
        try:
            return fn()
        except Again as e:
            if k == TRIES - 1:
                raise Stop(f"gave up after {TRIES} tries: {e}") from None
            SLEEP(e.after if e.after else min(120.0, 2.0 * 2 ** k) * (0.5 + random.random()))


def _user_env(name: str) -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, name)[0]) or None
    except OSError:
        return None


def api_key(names: tuple = ("CLAUDE_API_KEY", "ANTHROPIC_API_KEY")) -> str:
    for n in names:
        v = os.environ.get(n) or _user_env(n)
        if v:
            return v.strip()
    raise Stop(f"no API key: set {' or '.join(names)} (it is read, never printed)")


class Claude:
    backend = "claude-api"

    def __init__(self, model: str, effort: str | None = "low", thinking: str = "off", key: str | None = None):
        import anthropic
        self.model, self.effort, self.thinking = model, effort, thinking
        self._sdk = anthropic
        self.client = anthropic.Anthropic(api_key=key or api_key(), max_retries=0, timeout=180.0)

    def _create(self, kw: dict):
        a = self._sdk
        try:
            return self.client.beta.messages.create(**kw)
        except a.APIStatusError as e:
            if e.status_code == 429 or e.status_code >= 500:
                after = e.response.headers.get("retry-after") if e.response is not None else None
                raise Again(f"HTTP {e.status_code}", float(after) if after and after.replace(".", "").isdigit() else None)
            raise Stop(f"the API refused the request: HTTP {e.status_code} {e.message}") from None
        except (a.APIConnectionError, a.APITimeoutError) as e:
            raise Again(type(e).__name__)

    def call(self, system: str, prompt: str, max_tokens: int = 1024) -> Reply:
        kw = {"model": self.model, "max_tokens": max_tokens if self.thinking == "off" else max(max_tokens, 8000),
              "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
              "messages": [{"role": "user", "content": prompt}]}
        if self.effort:
            kw["output_config"] = {"effort": self.effort}
        if self.thinking == "off" and self.model == "claude-sonnet-5-5":
            kw["thinking"] = {"type": "between_tools"}
        if self.model in FALLBACK_OK:
            kw["betas"], kw["extra_body"] = ["server-side-fallback-2026-07-01"], {"fallbacks": "default"}
        msg = retry(lambda: self._create(kw))
        u = msg.usage
        usage = {k: int(getattr(u, k, 0) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                         "cache_read_input_tokens")}
        text = "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text")
        return Reply("" if msg.stop_reason == "refusal" else text.strip(), msg.model or self.model, usage, msg.stop_reason)


class OpenAICompat:
    backend = "openai-compatible"

    def __init__(self, base_url: str, model: str, key_env: str | None = None, temperature: float = 0.8):
        self.url = base_url.rstrip("/") + ("" if base_url.rstrip("/").endswith("/v1") else "/v1") + "/chat/completions"
        self.model, self.temperature = model, temperature
        key = os.environ.get(key_env) if key_env else None
        self.headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}

    def call(self, system: str, prompt: str, max_tokens: int = 1024) -> Reply:
        import requests
        body = {"model": self.model, "max_tokens": max_tokens, "temperature": self.temperature,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}

        def once():
            try:
                r = requests.post(self.url, json=body, headers=self.headers, timeout=600)
            except requests.RequestException as e:
                raise Again(type(e).__name__)
            if r.status_code == 429 or r.status_code >= 500:
                raise Again(f"HTTP {r.status_code}", float(r.headers["retry-after"]) if r.headers.get("retry-after", "").isdigit() else None)
            if r.status_code >= 400:
                raise Stop(f"the server refused the request: HTTP {r.status_code}")
            return r.json()
        d = retry(once)
        u, choice = d.get("usage") or {}, d["choices"][0]
        return Reply((choice["message"].get("content") or "").strip(), d.get("model") or self.model,
                     {"input_tokens": int(u.get("prompt_tokens") or 0), "output_tokens": int(u.get("completion_tokens") or 0)},
                     choice.get("finish_reason"))


class Fake:
    """Scripted replies, popped in order (a callable gets the prompt), for the tests."""
    backend = "fake"

    def __init__(self, model: str, script):
        self.model, self.script, self.lock = model, script, threading.Lock()

    def call(self, system: str, prompt: str, max_tokens: int = 1024) -> Reply:
        with self.lock:
            text = self.script(prompt) if callable(self.script) else self.script.pop(0)
        return Reply(text, self.model, {"input_tokens": len(system + prompt) // 4, "output_tokens": len(text) // 4}, "end_turn")


def cost(model: str, usage: dict, price: tuple | None = None) -> float:
    p = tuple(price or PRICES.get(model) or max(PRICES.values()))
    if len(p) == 2:                                      # input and output given: the cache at 1.25x and 0.1x input
        p = (p[0], p[1], p[0] * 1.25, p[0] * 0.1)
    return (usage.get("input_tokens", 0) * p[0] + usage.get("output_tokens", 0) * p[1]
            + usage.get("cache_creation_input_tokens", 0) * p[2] + usage.get("cache_read_input_tokens", 0) * p[3]) / 1e6


class Budget:
    """The run's spend from its ledger (one line a call: no text, no key) and the limit it may not pass."""

    def __init__(self, ledger: pathlib.Path, run: str, limit: float | None):
        self.ledger, self.run, self.limit, self.lock = ledger, run, limit, threading.Lock()
        rows = [json.loads(ln) for ln in ledger.read_text(encoding="utf-8").splitlines()] if ledger.exists() else []
        self.spent = sum(r["usd"] for r in rows if r.get("run") == run)
        self.calls = self.now = 0
        self.usage: dict = {}

    def check(self) -> None:
        if self.limit is not None and self.spent >= self.limit:
            raise OverBudget(f"the run '{self.run}' has spent ${self.spent:.2f} of its ${self.limit:.2f}")

    def add(self, cid: str, side: str, backend: str, r: Reply, price: tuple | None = None) -> float:
        usd = cost(r.model, r.usage, price)
        rec = {"run": self.run, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "id": cid, "side": side,
               "backend": backend, "model": r.model, "usage": r.usage, "stop": r.stop, "usd": round(usd, 6)}
        with self.lock:
            self.spent += usd
            self.now += usd
            self.calls += 1
            for k, v in r.usage.items():
                self.usage[k] = self.usage.get(k, 0) + v
            self.ledger.parent.mkdir(parents=True, exist_ok=True)
            with open(self.ledger, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        return usd
