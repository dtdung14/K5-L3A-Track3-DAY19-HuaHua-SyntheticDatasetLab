"""Cho model chạy k lượt trên mỗi task, ghi MỌI lượt (cả PASS lẫn FAIL) ra JSONL.

Ví dụ:
  python generate.py --backend random --seeds 0-29 --k 4
  python generate.py --backend ollama --model qwen2.5:1.5b --seeds 0-29 --k 4
  python generate.py --backend openrouter --model <tên model>:free --seeds 0-29 --k 4   # cần OPENROUTER_API_KEY trong .env

Chạy lại cùng lệnh sẽ bỏ qua các lượt đã có trong file (resume được khi bị ngắt).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from env import prompt, reset
from llm import ollama_generate, openai_generate, random_generate
from verifier import verify


def parse_seeds(s: str) -> list[int]:
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["ollama", "openrouter", "openai", "random"], default="ollama")
    ap.add_argument("--model", default="qwen2.5:1.5b")
    ap.add_argument("--difficulty", choices=["easy", "medium", "hard"], default="medium")
    ap.add_argument("--seeds", default="0-29", help="vd 0-29 hoặc 1,5,7")
    ap.add_argument("--k", type=int, default=4, help="số lượt mỗi task")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=4096, help="model có reasoning cần lớn")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    model = "random" if args.backend == "random" else args.model
    out = Path(args.out or f"runs/{model.replace(':', '_').replace('/', '_')}_{args.difficulty}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)

    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["seed"], r["sample"]))

    n_new = n_pass = 0
    with out.open("a", encoding="utf-8") as f:
        for seed in parse_seeds(args.seeds):
            task = reset(seed, args.difficulty)
            p = prompt(task)
            for i in range(args.k):
                if (seed, i) in done:
                    continue
                gen_seed = seed * 1000 + i
                t0 = time.time()
                try:
                    reasoning, finish = "", None
                    if args.backend == "ollama":
                        text = ollama_generate(p, args.model, args.temperature, gen_seed, args.max_tokens)
                    elif args.backend in ("openai", "openrouter"):
                        res = openai_generate(p, args.model, args.temperature, gen_seed, args.max_tokens,
                                              provider=args.backend)
                        text, reasoning, finish = res["content"], res["reasoning"], res["finish_reason"]
                    else:
                        text = random_generate(task, gen_seed)
                    error = None
                except Exception as e:  # ghi lại lỗi, không bịa output
                    text, reasoning, finish, error = "", "", None, f"{type(e).__name__}: {e}"
                v = verify(task, text)
                rec = {
                    "seed": seed, "sample": i, "difficulty": args.difficulty,
                    "model": model, "temperature": args.temperature, "gen_seed": gen_seed,
                    "n_solutions": task.n_solutions, "prompt": p, "output": text,
                    "reasoning": reasoning, "finish_reason": finish, "max_tokens": args.max_tokens,
                    "error": error, "pass": v["pass"], "reasons": v["reasons"],
                    "latency_s": round(time.time() - t0, 2),
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n_new += 1
                n_pass += v["pass"]
                tag = "PASS" if v["pass"] else "FAIL " + (v["reasons"][0]["code"] if v["reasons"] else "")
                if finish == "length":
                    tag += " (cắt)"
                print(f"seed={seed:>3} sample={i} {tag:<22} {rec['latency_s']:>6}s" + (f"  {error}" if error else ""))

    print(f"\n{n_new} lượt mới, {n_pass} PASS -> {out}")


if __name__ == "__main__":
    main()
