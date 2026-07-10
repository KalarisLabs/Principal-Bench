"""
model_client.py — Thin wrapper around the OpenAI-compatible API.
Supports any OpenAI-compatible endpoint via MODEL_API_BASE and MODEL_API_KEY env vars.
"""
from __future__ import annotations
import json, logging, os, time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
logger = logging.getLogger(__name__)

@dataclass
class ModelCall:
    model: str; system_prompt: str; user_prompt: str; response: str
    latency_s: float; prompt_tokens: int; completion_tokens: int; timestamp: str

class ModelClient:
    """Retry-capable OpenAI-compatible chat client with JSONL call logging."""
    def __init__(self, log_dir: Optional[str] = None):
        try:
            from openai import OpenAI
        except ImportError as e:
            raise ImportError("pip install openai") from e
        try:
            from dotenv import load_dotenv; load_dotenv()
        except ImportError:
            pass
        api_base = os.getenv("MODEL_API_BASE","https://api.openai.com/v1")
        api_key  = os.getenv("MODEL_API_KEY") or os.getenv("OPENAI_API_KEY","")
        self._client  = OpenAI(base_url=api_base, api_key=api_key)
        self._log_dir = Path(log_dir or os.getenv("PRINCIPALBENCH_LOG_DIR","logs"))
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._log_path = self._log_dir / "model_calls.jsonl"

    def complete(self, system_prompt:str, user_prompt:str, model:str,
                 temperature:float=0.0, max_tokens:int=2000) -> str:
        """Call the model with retry (3x exponential backoff) and return text."""
        import datetime, dataclasses
        for attempt in range(3):
            try:
                t0 = time.perf_counter()
                resp = self._client.chat.completions.create(
                    model=model,
                    messages=[{"role":"system","content":system_prompt},
                               {"role":"user","content":user_prompt}],
                    temperature=temperature, max_tokens=max_tokens)
                latency = time.perf_counter()-t0
                text = resp.choices[0].message.content or ""
                call = ModelCall(model=model, system_prompt=system_prompt,
                    user_prompt=user_prompt, response=text,
                    latency_s=round(latency,3),
                    prompt_tokens=resp.usage.prompt_tokens if resp.usage else 0,
                    completion_tokens=resp.usage.completion_tokens if resp.usage else 0,
                    timestamp=datetime.datetime.utcnow().isoformat())
                with open(self._log_path,"a") as fh:
                    fh.write(json.dumps(dataclasses.asdict(call))+"\n")
                return text
            except Exception as e:
                if attempt==2: raise
                wait = 2**(attempt+1)
                logger.warning(f"API error (attempt {attempt+1}/3): {e}. Retrying in {wait}s.")
                time.sleep(wait)
        return ""
