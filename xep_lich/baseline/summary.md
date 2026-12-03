Nguồn: baseline\random_easy.jsonl, baseline\random_hard.jsonl, baseline\random_medium.jsonl

| model | độ khó | task | lượt | lỗi gọi | chấm | PASS | pass rate | task toàn PASS | task toàn FAIL | task có cả hai |
|---|---|---|---|---|---|---|---|---|---|---|
| random | easy | 30 | 240 | 0 | 240 | 8 | 3.3% | 0 | 22 | 8 |
| random | hard | 30 | 240 | 0 | 240 | 0 | 0.0% | 0 | 30 | 0 |
| random | medium | 30 | 240 | 0 | 240 | 0 | 0.0% | 0 | 30 | 0 |

Giữ sau dedupe (cùng task + cùng lịch): 8 mẫu -> dataset/kept.jsonl

Lý do FAIL (mã đầu tiên của mỗi lượt):
  random / easy: {'PERSON_CONFLICT': 128, 'UNAVAILABLE': 80, 'ORDER': 19, 'NOT_IN': 5}
  random / hard: {'PERSON_CONFLICT': 170, 'UNAVAILABLE': 62, 'ORDER': 8}
  random / medium: {'PERSON_CONFLICT': 180, 'UNAVAILABLE': 46, 'ORDER': 14}
