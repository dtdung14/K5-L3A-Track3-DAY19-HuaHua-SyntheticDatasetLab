"""Backend sinh output. Chỉ dùng thư viện chuẩn.

openrouter / openai : API kiểu OpenAI, key ở OPENROUTER_API_KEY / OPENAI_API_KEY (.env).
ollama : gọi Ollama local (http://localhost:11434), model mở chạy trên CPU.
random : "model" ngẫu nhiên, gán bừa slot. Dùng để test pipeline khi chưa có
         Ollama, và làm baseline: nếu random cũng PASS nhiều thì task quá dễ.
"""
from __future__ import annotations

import json
import random
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"


def ollama_generate(prompt: str, model: str, temperature: float, seed: int,
                    max_tokens: int = 256, timeout: int = 300) -> str:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature, "seed": seed, "num_predict": max_tokens},
    }
    req = urllib.request.Request(OLLAMA_URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())["message"]["content"]


def _load_dotenv(path: str = ".env") -> None:
    """Đọc KEY=VALUE từ .env (file này bị .gitignore) vào os.environ nếu chưa có."""
    import os
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


PROVIDERS = {  # tên -> (biến môi trường chứa key, base URL mặc định)
    "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
}


def _cfg(provider: str) -> tuple[str, str | None]:
    import os
    _load_dotenv()
    env_key, default_base = PROVIDERS[provider]
    base = os.environ.get(f"{provider.upper()}_BASE_URL", default_base).rstrip("/")
    return base, os.environ.get(env_key)


def list_models(provider: str = "openrouter", free_only: bool = True) -> list[str]:
    base, key = _cfg(provider)
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    req = urllib.request.Request(f"{base}/models", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        ids = sorted(m["id"] for m in json.loads(r.read())["data"])
    return [i for i in ids if i.endswith(":free")] if free_only and provider == "openrouter" else ids


def openai_generate(prompt: str, model: str, temperature: float, seed: int,
                    max_tokens: int = 256, timeout: int = 120, retries: int = 5,
                    provider: str = "openai") -> dict:
    """API kiểu OpenAI (provider: openai hoặc openrouter).
    Key lấy từ OPENAI_API_KEY / OPENROUTER_API_KEY (biến môi trường hoặc file .env).
    Không ghi key vào file nào.
    Trả {"content", "reasoning", "finish_reason"}; model có reasoning cần max_tokens đủ lớn."""
    import time
    import urllib.error

    base, key = _cfg(provider)
    if not key:
        raise RuntimeError(f"chưa đặt {PROVIDERS[provider][0]} (trong .env hoặc biến môi trường)")
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature, "seed": seed, "max_tokens": max_tokens}
    for attempt in range(retries):
        req = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                c = json.loads(r.read())["choices"][0]
                m = c["message"]
                return {"content": m.get("content") or "", "reasoning": m.get("reasoning") or "",
                        "finish_reason": c.get("finish_reason")}
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            if e.code == 400 and "max_tokens" in msg and "max_tokens" in body:
                # model mới của OpenAI đòi max_completion_tokens
                body["max_completion_tokens"] = body.pop("max_tokens")
                continue
            if e.code == 400 and "temperature" in msg and "temperature" in body:
                body.pop("temperature")  # một số model chỉ cho temperature mặc định
                print("CẢNH BÁO: model không nhận temperature, đang dùng mặc định -> ghi điều này vào README")
                continue
            if e.code in (429, 500, 502, 503) and attempt < retries - 1:
                time.sleep(2 ** attempt * 2)  # rate limit: chờ rồi thử lại
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg[:300]}") from None
    raise RuntimeError("hết số lần thử")


def random_generate(task, seed: int) -> str:
    rng = random.Random(seed)
    return json.dumps({m: rng.choice(task.slots) for m in task.meetings})


if __name__ == "__main__":  # python llm.py -> liệt kê model mà key dùng được
    print("\n".join(list_models()))
