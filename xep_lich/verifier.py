"""Verifier: đọc output của model, trả PASS/FAIL kèm mã lý do.

verify()     : bản dùng thật (v2), chặt.
verify_v1()  : bản ngây thơ, giữ lại để redteam.py cho thấy nó bị lừa ra sao.

Mã lý do (reason codes):
  NO_JSON, MULTI_JSON, DUP_KEY, NOT_OBJECT, MISSING, EXTRA, BAD_VALUE,
  PERSON_CONFLICT, UNAVAILABLE, ORDER, NOT_IN
"""
from __future__ import annotations

import json
import re

from env import Task, violations


def extract_objects(text: str) -> tuple[list[object], bool]:
    """Tìm mọi giá trị JSON cấp ngoài cùng bắt đầu bằng '{' trong text.
    Trả (danh sách object, có key trùng hay không)."""
    dup = [False]

    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            dup[0] = True
        return dict(pairs)

    dec = json.JSONDecoder(object_pairs_hook=hook)
    objs, i = [], 0
    while (i := text.find("{", i)) != -1:
        try:
            obj, end = dec.raw_decode(text, i)
            objs.append(obj)
            i = end
        except json.JSONDecodeError:
            i += 1
    return objs, dup[0]


def verify(task: Task, output: str) -> dict:
    def fail(code, msg, extra=None):
        reasons = [{"code": code, "msg": msg}] + (extra or [])
        return {"pass": False, "reasons": reasons, "assignment": None}

    objs, dup = extract_objects(output or "")
    if not objs:
        return fail("NO_JSON", "không tìm thấy đối tượng JSON nào")
    if len(objs) > 1:
        return fail("MULTI_JSON", f"có {len(objs)} đối tượng JSON; chỉ được nộp một lịch")
    if dup:
        return fail("DUP_KEY", "JSON có key trùng, lịch không rõ nghĩa")
    obj = objs[0]
    if not isinstance(obj, dict):
        return fail("NOT_OBJECT", "JSON không phải object")

    keys = set(obj)
    missing = [m for m in task.meetings if m not in keys]
    extra = sorted(keys - set(task.meetings))
    if missing:
        return fail("MISSING", f"thiếu cuộc họp: {', '.join(missing)}")
    if extra:
        return fail("EXTRA", f"có key lạ: {', '.join(map(str, extra))}")

    assign = {}
    for m in task.meetings:
        v = obj[m]
        # Quyết định thiết kế: chấp nhận khác hoa/thường và khoảng trắng ("s3 " -> "S3").
        if not isinstance(v, str) or v.strip().upper() not in task.slots:
            return fail("BAD_VALUE", f"{m} có giá trị không phải khung giờ hợp lệ: {v!r}")
        assign[m] = v.strip().upper()

    viol = violations(task, assign)
    if viol:
        return {"pass": False, "assignment": assign,
                "reasons": [{"code": c, "msg": msg} for c, msg in viol]}
    return {"pass": True, "assignment": assign, "reasons": []}


# --------------------------------------------------------------------------- v1
def verify_v1(task: Task, output: str) -> dict:
    """Bản ngây thơ (cố ý có lỗ hổng):
    - lấy mọi {...} bằng regex, PASS nếu BẤT KỲ cái nào không vi phạm ràng buộc
    - chỉ kiểm ràng buộc với các cuộc họp có mặt (thiếu thì bỏ qua)
    - json.loads: key trùng thì giá trị sau đè giá trị trước
    """
    idx = {s: i for i, s in enumerate(task.slots)}
    for chunk in re.findall(r"\{[^{}]*\}", output or ""):
        try:
            d = json.loads(chunk)
        except json.JSONDecodeError:
            continue
        d = {k: v for k, v in d.items() if k in task.meetings and isinstance(v, str) and v in idx}
        ok = True
        for a in d:
            for b in d:
                if a < b and d[a] == d[b] and set(task.attendees[a]) & set(task.attendees[b]):
                    ok = False
        for p, s in task.unavailable:
            ok &= not any(p in task.attendees[m] and d[m] == s for m in d)
        for a, b in task.before:
            if a in d and b in d:
                ok &= idx[d[a]] < idx[d[b]]
        for m, s in task.not_in:
            ok &= d.get(m) != s
        if ok:
            return {"pass": True, "reasons": [], "assignment": d}
    return {"pass": False, "reasons": [{"code": "V1_FAIL", "msg": "không có lịch hợp lệ"}], "assignment": None}
