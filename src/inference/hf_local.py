"""Local Hugging Face model, for the tiny pilot on a CPU or a single GPU.

Optional: torch and transformers are imported only when this backend is built. For larger
runs, serve the model behind an OpenAI-compatible endpoint and use `openai_compat` instead.
"""
from __future__ import annotations

import time

from src.inference.base import GenRequest, GenResult


class HFLocalBackend:
    def __init__(self, model: str, revision: str | None = None, device: str | None = None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self.model_id = model
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model, revision=revision)
        # bfloat16 on CPU too: half the memory of float32 (a 0.5B model needs about 1 GB instead of 2 GB).
        # The CPU pilot first ran out of memory in float32 on a 16 GB machine with little RAM free.
        self.model = AutoModelForCausalLM.from_pretrained(model, revision=revision, dtype=torch.bfloat16,
                                                          low_cpu_mem_usage=True).to(self.device)
        self.model.eval()
        self.revision = getattr(self.model.config, "_commit_hash", None) or revision
        self.context_limit = getattr(self.model.config, "max_position_embeddings", None)

    def describe(self) -> dict:
        return {"backend": "hf_local", "model": self.model_id, "revision": self.revision, "device": self.device,
                "torch": self._torch.__version__, "context_limit": self.context_limit}

    def _one(self, request: GenRequest) -> GenResult:
        torch, started = self._torch, time.time()
        try:
            text = self.tokenizer.apply_chat_template(request.messages, tokenize=False, add_generation_prompt=True)
            inputs = self.tokenizer(text, return_tensors="pt").to(self.device)
            n_prompt = int(inputs["input_ids"].shape[1])
            if self.context_limit and n_prompt + request.max_tokens > self.context_limit:
                return GenResult(finish_reason="error", prompt_tokens=n_prompt,
                                 error=f"prompt too long for the context window ({n_prompt} tokens)")
            torch.manual_seed(request.seed)
            sample = request.temperature > 0
            with torch.no_grad():
                output = self.model.generate(**inputs, max_new_tokens=request.max_tokens, do_sample=sample,
                                             temperature=request.temperature if sample else None,
                                             top_p=None if not sample else 0.95,
                                             pad_token_id=self.tokenizer.eos_token_id)
            new_tokens = output[0][n_prompt:]
            finished = len(new_tokens) < request.max_tokens or int(new_tokens[-1]) == self.tokenizer.eos_token_id
            return GenResult(text=self.tokenizer.decode(new_tokens, skip_special_tokens=True),
                             finish_reason="stop" if finished else "length", prompt_tokens=n_prompt,
                             completion_tokens=int(len(new_tokens)), latency_s=round(time.time() - started, 3))
        except Exception as error:  # out of memory and similar: record it, never drop the request
            return GenResult(finish_reason="error", error=f"{type(error).__name__}: {error}",
                             latency_s=round(time.time() - started, 3))

    def generate_batch(self, requests: list[GenRequest]) -> list[GenResult]:
        return [self._one(request) for request in requests]
