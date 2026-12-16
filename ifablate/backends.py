"""Model backends. MLXBackend runs the real model; ScriptedBackend is for tests."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Optional, Sequence, Union


class ContextLimitExceeded(RuntimeError):
    def __init__(self, n_tokens: int, limit: int):
        super().__init__(f"prompt has {n_tokens} tokens; limit is {limit}")
        self.n_tokens, self.limit = n_tokens, limit


@dataclass
class Generation:
    text: str
    prompt_tokens: int      # full prompt length this turn (what an API would bill)
    prefill_tokens: int     # tokens actually processed after prompt-cache reuse
    completion_tokens: int
    seconds: float


def common_prefix_len(a: Sequence[int], b: Sequence[int]) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


class ScriptedBackend:
    """Returns canned responses. `script` is a list of strings or a function
    (messages, step) -> str. Token counts are a rough chars/4 estimate."""

    def __init__(self, script: Union[Sequence[str], Callable[[list, int], str]]):
        self.script = script
        self.prompts: list[list[dict]] = []
        self.tools_seen: list[list[dict]] = []
        self._step = 0

    def describe(self) -> dict:
        return {"backend": "scripted"}

    def start_episode(self, seed: int) -> None:
        self._step = 0

    def generate(self, messages: list[dict], tools: list[dict], max_prompt_tokens: int = 10**9) -> Generation:
        n = sum(len(str(m.get("content", ""))) for m in messages) // 4
        if n > max_prompt_tokens:
            raise ContextLimitExceeded(n, max_prompt_tokens)
        self.prompts.append([dict(m) for m in messages])
        self.tools_seen.append(tools)
        if callable(self.script):
            text = self.script(messages, self._step)
        else:
            text = self.script[min(self._step, len(self.script) - 1)]
        self._step += 1
        return Generation(text, n, n, len(text) // 4, 0.0)


class MLXBackend:
    """Qwen via mlx-lm, with prompt-cache reuse across turns of one episode.

    Each turn the full chat is re-rendered with the tokenizer's chat template.
    The longest common prefix with what is already in the KV cache is kept and
    only the new suffix is prefilled. If the template re-renders earlier turns
    differently and the cache cannot be trimmed (e.g. hybrid/linear-attention
    layers), the cache is rebuilt; `prefill_tokens` in the logs shows when.
    """

    def __init__(self, model_path: str, temperature: float = 0.7, top_p: float = 0.8,
                 max_new_tokens: int = 1024, use_prompt_cache: bool = True, enable_thinking: bool = False):
        import mlx.core as mx  # noqa: F401  (imported lazily so tests run without MLX)
        from mlx_lm import load
        self.model_path = model_path
        self.model, self.tokenizer = load(model_path)
        self.temperature, self.top_p = temperature, top_p
        self.max_new_tokens = max_new_tokens
        self.use_prompt_cache = use_prompt_cache
        self.enable_thinking = enable_thinking
        self.cache = None
        self.cached_tokens: list[int] = []
        self.cache_resets = 0

    def describe(self) -> dict:
        import mlx_lm
        return {"backend": "mlx", "model": self.model_path, "mlx_lm_version": getattr(mlx_lm, "__version__", "?"),
                "temperature": self.temperature, "top_p": self.top_p, "max_new_tokens": self.max_new_tokens,
                "prompt_cache": self.use_prompt_cache, "enable_thinking": self.enable_thinking}

    def _new_cache(self):
        from mlx_lm.models.cache import make_prompt_cache
        return make_prompt_cache(self.model)

    def start_episode(self, seed: int) -> None:
        import mlx.core as mx
        mx.random.seed(seed)
        self.cache, self.cached_tokens = self._new_cache(), []

    def encode(self, messages: list[dict], tools: Optional[list[dict]]) -> list[int]:
        text = self.tokenizer.apply_chat_template(messages, tools=tools, add_generation_prompt=True,
                                                  tokenize=False, enable_thinking=self.enable_thinking)
        return list(self.tokenizer.encode(text, add_special_tokens=False))

    def _cache_offset(self) -> Optional[int]:
        for layer in self.cache or []:
            off = getattr(layer, "offset", None)
            if isinstance(off, int):
                return off
        return None

    def generate(self, messages: list[dict], tools: list[dict], max_prompt_tokens: int = 10**9) -> Generation:
        from mlx_lm import stream_generate
        from mlx_lm.models.cache import can_trim_prompt_cache, trim_prompt_cache
        from mlx_lm.sample_utils import make_sampler

        tokens = self.encode(messages, tools)
        if len(tokens) > max_prompt_tokens:
            raise ContextLimitExceeded(len(tokens), max_prompt_tokens)
        if not self.use_prompt_cache or self.cache is None:
            self.cache, self.cached_tokens = self._new_cache(), []
        k = common_prefix_len(self.cached_tokens, tokens)
        if k == len(tokens):
            k -= 1  # must feed at least one token
        drop = len(self.cached_tokens) - k
        if drop > 0:
            if can_trim_prompt_cache(self.cache):
                trim_prompt_cache(self.cache, drop)
            else:
                self.cache, k = self._new_cache(), 0
                self.cache_resets += 1
        feed = tokens[k:]
        sampler = make_sampler(temp=self.temperature, top_p=self.top_p)
        t0 = time.perf_counter()
        out_tokens, pieces = [], []
        for resp in stream_generate(self.model, self.tokenizer, prompt=feed, max_tokens=self.max_new_tokens,
                                    sampler=sampler, prompt_cache=self.cache):
            out_tokens.append(resp.token)
            pieces.append(resp.text)
        seconds = time.perf_counter() - t0
        everything = tokens + out_tokens
        off = self._cache_offset()
        self.cached_tokens = everything[:off] if off is not None else everything[:-1]
        return Generation("".join(pieces), len(tokens), len(feed), len(out_tokens), seconds)
