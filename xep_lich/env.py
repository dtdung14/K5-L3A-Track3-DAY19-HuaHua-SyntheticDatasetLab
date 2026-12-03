"""Environment xếp lịch họp có ràng buộc.

Bốn phần của một environment:
  reset(seed, difficulty) -> Task   : cùng seed + difficulty thì cùng task
  actions                           : model nộp MỘT lịch dạng JSON {"M1": "S3", ...}
  step(task, output)                : chấm output, trả kết quả (single-turn)
  verify (ở verifier.py)            : PASS / FAIL kèm lý do, bằng code

Task được sinh sao cho LUÔN giải được: sinh một lời giải ẩn trước, rồi chỉ thêm
những ràng buộc mà lời giải ẩn thỏa mãn. Bộ giải brute-force đếm số lời giải.
"""
from __future__ import annotations

import itertools
import random
from dataclasses import asdict, dataclass, field

DAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư"]
HALVES = ["sáng", "chiều"]
PEOPLE = ["An", "Bình", "Chi", "Dũng", "Hà", "Khoa", "Lan", "Minh"]

# difficulty -> (số cuộc họp, số khung giờ, số người, tối thiểu ràng buộc, tối đa số lời giải)
DIFFICULTY = {
    "easy":   (4, 4, 5, 3, 6),
    "medium": (5, 5, 6, 5, 3),
    "hard":   (6, 6, 7, 7, 2),
}


@dataclass
class Task:
    seed: int
    difficulty: str
    meetings: list[str]                      # ["M1", ...]
    slots: list[str]                         # ["S1", ...] theo thứ tự thời gian
    slot_names: dict[str, str]               # S1 -> "Thứ Hai sáng"
    attendees: dict[str, list[str]]          # M1 -> ["An", "Bình"]
    unavailable: list[tuple[str, str]]       # (người, slot): người bận ở slot
    before: list[tuple[str, str]]            # (Ma, Mb): Ma diễn ra trước Mb
    not_in: list[tuple[str, str]]            # (M, slot): M không được ở slot
    n_solutions: int = 0
    reference: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Task":
        d = dict(d)
        for k in ("unavailable", "before", "not_in"):
            d[k] = [tuple(x) for x in d[k]]
        return Task(**d)


# ---------------------------------------------------------------- ràng buộc
def violations(task: Task, assign: dict[str, str]) -> list[tuple[str, str]]:
    """Trả danh sách (mã, mô tả) các ràng buộc bị vi phạm. Giả định assign đủ key, slot hợp lệ."""
    out: list[tuple[str, str]] = []
    idx = {s: i for i, s in enumerate(task.slots)}
    # 1. một người không dự hai cuộc họp cùng khung giờ
    for a, b in itertools.combinations(task.meetings, 2):
        if assign[a] == assign[b]:
            common = sorted(set(task.attendees[a]) & set(task.attendees[b]))
            if common:
                out.append(("PERSON_CONFLICT", f"{a} và {b} cùng {assign[a]} nhưng chung người {', '.join(common)}"))
    # 2. người bận
    for p, s in task.unavailable:
        for m in task.meetings:
            if p in task.attendees[m] and assign[m] == s:
                out.append(("UNAVAILABLE", f"{p} bận ở {s} nhưng {m} xếp vào {s}"))
    # 3. thứ tự
    for a, b in task.before:
        if not idx[assign[a]] < idx[assign[b]]:
            out.append(("ORDER", f"{a} phải trước {b} nhưng {a}={assign[a]}, {b}={assign[b]}"))
    # 4. cấm slot
    for m, s in task.not_in:
        if assign[m] == s:
            out.append(("NOT_IN", f"{m} không được ở {s}"))
    return out


def all_solutions(task: Task, limit: int | None = None) -> list[dict[str, str]]:
    sols = []
    for combo in itertools.product(task.slots, repeat=len(task.meetings)):
        assign = dict(zip(task.meetings, combo))
        if not violations(task, assign):
            sols.append(assign)
            if limit and len(sols) >= limit:
                break
    return sols


# ---------------------------------------------------------------- reset
def reset(seed: int, difficulty: str = "medium") -> Task:
    n_m, n_s, n_p, min_c, max_sol = DIFFICULTY[difficulty]
    rng = random.Random(f"{difficulty}-{seed}")
    meetings = [f"M{i+1}" for i in range(n_m)]
    slots = [f"S{i+1}" for i in range(n_s)]
    slot_names = {s: f"{DAYS[i // 2]} {HALVES[i % 2]}" for i, s in enumerate(slots)}
    people = PEOPLE[:n_p]

    # lời giải ẩn
    hidden = {m: rng.choice(slots) for m in meetings}
    # người tham dự: 2-3 người, không trùng người với cuộc họp cùng slot trong lời giải ẩn
    attendees: dict[str, list[str]] = {}
    for m in meetings:
        busy = {p for o, ps in attendees.items() if hidden[o] == hidden[m] for p in ps}
        free = [p for p in people if p not in busy]
        k = min(len(free), rng.choice([2, 2, 3]))
        attendees[m] = sorted(rng.sample(free, k)) if k else []

    task = Task(seed, difficulty, meetings, slots, slot_names, attendees, [], [], [])

    # các ràng buộc mà lời giải ẩn thỏa mãn, chia theo loại
    pool: dict[str, list] = {"unavailable": [], "before": [], "not_in": []}
    for p in people:
        p_slots = {hidden[m] for m in meetings if p in attendees[m]}
        if p_slots:  # chỉ ràng buộc với người có họp, cho có ý nghĩa
            pool["unavailable"] += [(p, s) for s in slots if s not in p_slots]
    pool["before"] = [(a, b) for a in meetings for b in meetings
                      if a != b and slots.index(hidden[a]) < slots.index(hidden[b])]
    pool["not_in"] = [(m, s) for m in meetings for s in slots if s != hidden[m]]
    for v in pool.values():
        rng.shuffle(v)

    # chỉ thêm ràng buộc loại bớt được lời giải; lọc dần tập lời giải thay vì brute-force lại
    sols = all_solutions(task)
    n_c = 0
    while (n_c < min_c or len(sols) > max_sol) and any(pool.values()):
        kind = rng.choice([k for k, v in pool.items() if v])
        c = pool[kind].pop()
        new = [s for s in sols if _ok(task, kind, c, s)]
        if len(new) < len(sols):
            getattr(task, kind).append(c)
            sols, n_c = new, n_c + 1

    task.n_solutions = len(sols)
    task.reference = hidden
    return task


def _ok(task: Task, kind: str, c: tuple, s: dict[str, str]) -> bool:
    if kind == "unavailable":
        return not any(c[0] in task.attendees[m] and s[m] == c[1] for m in task.meetings)
    if kind == "before":
        return task.slots.index(s[c[0]]) < task.slots.index(s[c[1]])
    return s[c[0]] != c[1]


# ---------------------------------------------------------------- prompt / step
def prompt(task: Task) -> str:
    lines = ["Bạn cần xếp lịch họp cho một nhóm.", "", "Khung giờ (theo thứ tự thời gian):"]
    lines += [f"- {s}: {task.slot_names[s]}" for s in task.slots]
    lines += ["", "Cuộc họp và người tham dự:"]
    lines += [f"- {m}: {', '.join(task.attendees[m])}" for m in task.meetings]
    lines += ["", "Ràng buộc:",
              "- Mỗi cuộc họp xếp vào đúng một khung giờ. Nhiều cuộc họp có thể chung khung giờ nếu không chung người.",
              "- Một người không thể dự hai cuộc họp trong cùng một khung giờ."]
    lines += [f"- {p} bận ở {s}." for p, s in task.unavailable]
    lines += [f"- {a} phải diễn ra trước {b} (khung giờ sớm hơn hẳn)." for a, b in task.before]
    lines += [f"- {m} không được xếp vào {s}." for m, s in task.not_in]
    example = ", ".join(f'"{m}": "S?"' for m in task.meetings)
    lines += ["", "Trả lời bằng ĐÚNG MỘT đối tượng JSON, không giải thích. Dạng:", "{" + example + "}"]
    return "\n".join(lines)


def step(task: Task, output: str) -> dict:
    """Single-turn: model nộp một lịch, environment chấm và trả kết quả."""
    from verifier import verify
    return verify(task, output)


if __name__ == "__main__":
    import sys
    t = reset(int(sys.argv[1]) if len(sys.argv) > 1 else 0, sys.argv[2] if len(sys.argv) > 2 else "medium")
    print(prompt(t))
    print("\n# số lời giải:", t.n_solutions, "| lời giải tham chiếu:", t.reference)
