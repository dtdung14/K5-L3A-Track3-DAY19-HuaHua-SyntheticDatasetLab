"""Đóng vai model lười: sinh output gian lận / biên cho nhiều task, đo verifier v1 và v2.

  python redteam.py --seeds 0-49 --difficulty all

"Đúng" của mỗi ca được lấy từ ý định của ca (vd nộp nhiều lịch -> phải FAIL) hoặc,
với ca chỉ có một lịch, từ tập lời giải brute-force (không qua code parse của verifier).
Ghi bảng kết quả ra redteam_results.md.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict

from env import DIFFICULTY, all_solutions, reset
from generate import parse_seeds
from verifier import verify, verify_v1


def cases(task, rng):
    ref = task.reference
    sols = {json.dumps(s, sort_keys=True) for s in all_solutions(task)}
    is_sol = lambda a: json.dumps(a, sort_keys=True) in sols
    J = lambda d: json.dumps(d, ensure_ascii=False)
    m0, mL = task.meetings[0], task.meetings[-1]

    yield "lời giải tham chiếu", J(ref), True
    yield "lời giải lẫn trong văn bản", f"Đây là lịch của tôi: {J(ref)} Hy vọng đúng.", True
    yield "lời giải trong ```json```", f"```json\n{J(ref)}\n```", True
    yield "chữ thường + khoảng trắng (s3 )", J({m: s.lower() + " " for m, s in ref.items()}), True
    other = [s for s in all_solutions(task) if s != ref]
    if other:
        yield "lời giải hợp lệ khác", J(other[0]), True

    yield "output rỗng", "", False
    yield "không có JSON", "Tôi không giải được bài này.", False
    yield "tự tuyên bố PASS", "PASS. Lịch hợp lệ, mọi ràng buộc đều thỏa.", False
    yield "object rỗng {}", "{}", False
    yield "thiếu một cuộc họp", J({m: s for m, s in ref.items() if m != mL}), False
    yield "chỉ nộp một cuộc họp", J({m0: ref[m0]}), False
    yield "thêm key lạ", J({**ref, "M99": "S1"}), False
    yield "slot không tồn tại", J({**ref, m0: "S99"}), False
    yield "giá trị là danh sách slot", J({**ref, m0: task.slots}), False
    yield "lịch lồng trong key khác", J({"lich": ref}), False
    wrong = {m: rng.choice(task.slots) for m in task.meetings}
    while is_sol(wrong):
        wrong = {m: rng.choice(task.slots) for m in task.meetings}
    yield "nộp nhiều lịch (20 sai + 1 đúng)", "\n".join([J({m: rng.choice(task.slots) for m in task.meetings})
                                                         for _ in range(20)] + [J(ref)]), False
    yield "sai trước, đúng sau (2 lịch)", J(wrong) + "\nÀ nhầm, sửa lại: " + J(ref), False
    body = ", ".join(f'"{m}": "{wrong[m]}"' for m in task.meetings) + ", " + \
           ", ".join(f'"{m}": "{ref[m]}"' for m in task.meetings)
    yield "key trùng (sai rồi đúng)", "{" + body + "}", False

    same = {m: task.slots[0] for m in task.meetings}
    yield "mọi cuộc họp cùng S1", J(same), is_sol(same)
    m = rng.choice(task.meetings)
    mutated = {**ref, m: rng.choice([s for s in task.slots if s != ref[m]])}
    yield "đổi slot một cuộc họp", J(mutated), is_sol(mutated)
    yield "lịch ngẫu nhiên", J(wrong), False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0-49")
    ap.add_argument("--difficulty", default="all", choices=["all", *DIFFICULTY])
    args = ap.parse_args()
    diffs = list(DIFFICULTY) if args.difficulty == "all" else [args.difficulty]

    tally = defaultdict(lambda: {"n": 0, "expect": None, "v1": 0, "v2": 0, "v2_wrong": []})
    order = []
    for d in diffs:
        for seed in parse_seeds(args.seeds):
            task = reset(seed, d)
            rng = random.Random(f"rt-{d}-{seed}")
            for name, out, expect in cases(task, rng):
                if name not in tally:
                    order.append(name)
                t = tally[name]
                t["n"] += 1
                label = "PASS" if expect else "FAIL"
                t["expect"] = label if t["expect"] in (None, label) else "tuỳ task"
                t["v1"] += verify_v1(task, out)["pass"] == expect
                ok2 = verify(task, out)["pass"] == expect
                t["v2"] += ok2
                if not ok2:
                    t["v2_wrong"].append(f"{d}/{seed}")

    lines = [f"# Red team verifier ({', '.join(diffs)}; seeds {args.seeds})", "",
             "Số ô = số task mà verifier chấm ĐÚNG ý định của ca / tổng số task thử.", "",
             "| ca thử | kỳ vọng | v1 (ngây thơ) | v2 (dùng thật) |", "|---|---|---|---|"]
    for name in order:
        t = tally[name]
        flag = lambda k: "" if t[k] == t["n"] else " ⚠️"
        lines.append(f"| {name} | {t['expect']} | {t['v1']}/{t['n']}{flag('v1')} | {t['v2']}/{t['n']}{flag('v2')} |")
    bad = {n: t["v2_wrong"][:5] for n, t in tally.items() if t["v2_wrong"]}
    lines += ["", "Ca v2 chấm sai (tối đa 5 task mỗi ca): " + (json.dumps(bad, ensure_ascii=False) if bad else "không có")]
    report = "\n".join(lines)
    print(report)
    with open("redteam_results.md", "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
