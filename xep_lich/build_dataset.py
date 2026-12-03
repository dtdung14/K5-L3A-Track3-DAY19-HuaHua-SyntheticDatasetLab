"""Chấm lại toàn bộ các lượt bằng verifier hiện tại, lọc, dedupe, rồi in số liệu.

  python build_dataset.py                 # đọc runs/*.jsonl
  python build_dataset.py runs/a.jsonl    # chỉ định file

Luôn chấm lại từ output thô: nếu vá verifier thì chạy lại lệnh này là cả pool được chấm lại.
Kết quả: dataset/kept.jsonl, dataset/rejected_samples.jsonl, dataset/stats.json
(đổi thư mục ra bằng --out-dir, vd khi chấm một lần chạy mới mà không ghi đè dataset/)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from env import prompt, reset
from verifier import verify

REJECT_PER_CODE = 3  # số mẫu bị loại giữ lại cho mỗi mã lý do


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="mặc định: runs/*.jsonl")
    ap.add_argument("--out-dir", default="dataset")
    args = ap.parse_args()
    files = [Path(p) for p in args.files] or sorted(Path("runs").glob("*.jsonl"))
    if not files:
        sys.exit("Không có file nào trong runs/. Chạy generate.py trước.")

    runs = [json.loads(l) for f in files for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    tasks = {}
    groups: dict[tuple, dict] = defaultdict(lambda: {"runs": 0, "errors": 0, "pass": 0, "reasons": Counter(),
                                                    "per_task": defaultdict(lambda: [0, 0])})
    kept, seen, rejected = [], set(), defaultdict(list)

    for r in runs:
        key = (r["difficulty"], r["seed"])
        if key not in tasks:
            tasks[key] = reset(r["seed"], r["difficulty"])
            assert prompt(tasks[key]) == r["prompt"], f"prompt của {key} đã đổi so với lúc sinh"
        task = tasks[key]
        g = groups[(r["model"], r["difficulty"])]
        g["runs"] += 1
        if r.get("error"):
            g["errors"] += 1      # lỗi gọi model: đếm riêng, không tính vào pass rate
            continue
        v = verify(task, r["output"])
        pt = g["per_task"][r["seed"]]
        pt[1] += 1
        if v["pass"]:
            g["pass"] += 1
            pt[0] += 1
            canon = (r["difficulty"], r["seed"], json.dumps(v["assignment"], sort_keys=True))
            if canon not in seen:
                seen.add(canon)
                kept.append({"id": f"{r['difficulty']}-{r['seed']}-{r['model']}-{r['sample']}",
                             "difficulty": r["difficulty"], "seed": r["seed"], "model": r["model"],
                             "prompt": r["prompt"], "response": r["output"], "assignment": v["assignment"],
                             "n_solutions": task.n_solutions})
        else:
            code = v["reasons"][0]["code"]
            g["reasons"][code] += 1
            if len(rejected[code]) < REJECT_PER_CODE:
                rejected[code].append({"difficulty": r["difficulty"], "seed": r["seed"], "model": r["model"],
                                       "output": r["output"], "reasons": v["reasons"]})

    out = Path(args.out_dir)
    out.mkdir(exist_ok=True)
    with (out / "kept.jsonl").open("w", encoding="utf-8") as f:
        for k in kept:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
    with (out / "rejected_samples.jsonl").open("w", encoding="utf-8") as f:
        for code in sorted(rejected):
            for x in rejected[code]:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")

    stats = {"files": [str(f) for f in files], "kept_after_dedupe": len(kept), "groups": []}
    print(f"Nguồn: {', '.join(map(str, files))}\n")
    print("| model | độ khó | task | lượt | lỗi gọi | chấm | PASS | pass rate | task toàn PASS | task toàn FAIL | task có cả hai |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for (model, diff), g in sorted(groups.items()):
        graded = g["runs"] - g["errors"]
        pts = g["per_task"].values()
        all_p = sum(1 for p, n in pts if n and p == n)
        all_f = sum(1 for p, n in pts if n and p == 0)
        mixed = sum(1 for p, n in pts if 0 < p < n)
        rate = g["pass"] / graded if graded else 0
        print(f"| {model} | {diff} | {len(g['per_task'])} | {g['runs']} | {g['errors']} | {graded} | {g['pass']} "
              f"| {rate:.1%} | {all_p} | {all_f} | {mixed} |")
        stats["groups"].append({"model": model, "difficulty": diff, "tasks": len(g["per_task"]),
                                "runs": g["runs"], "errors": g["errors"], "graded": graded, "pass": g["pass"],
                                "pass_rate": round(rate, 4), "tasks_all_pass": all_p, "tasks_all_fail": all_f,
                                "tasks_mixed": mixed, "fail_reasons_first": dict(g["reasons"].most_common())})
    print(f"\nGiữ sau dedupe (cùng task + cùng lịch): {len(kept)} mẫu -> {out / 'kept.jsonl'}")
    print("\nLý do FAIL (mã đầu tiên của mỗi lượt):")
    for gs in stats["groups"]:
        print(f"  {gs['model']} / {gs['difficulty']}: {gs['fail_reasons_first']}")
    (out / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
