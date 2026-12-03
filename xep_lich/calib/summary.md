Nguồn: calib\gemma_easy.jsonl, calib\gemma_hard.jsonl, calib\gemma_medium.jsonl, calib\lfm_easy.jsonl

| model | độ khó | task | lượt | lỗi gọi | chấm | PASS | pass rate | task toàn PASS | task toàn FAIL | task có cả hai |
|---|---|---|---|---|---|---|---|---|---|---|
| google/gemma-4-26b-a4b-it:free | easy | 0 | 6 | 6 | 0 | 0 | 0.0% | 0 | 0 | 0 |
| google/gemma-4-26b-a4b-it:free | hard | 0 | 6 | 6 | 0 | 0 | 0.0% | 0 | 0 | 0 |
| google/gemma-4-26b-a4b-it:free | medium | 0 | 6 | 6 | 0 | 0 | 0.0% | 0 | 0 | 0 |
| liquid/lfm-3-1.7b:free | easy | 3 | 6 | 0 | 6 | 1 | 16.7% | 0 | 2 | 1 |

Giữ sau dedupe (cùng task + cùng lịch): 1 mẫu -> dataset/kept.jsonl

Lý do FAIL (mã đầu tiên của mỗi lượt):
  google/gemma-4-26b-a4b-it:free / easy: {}
  google/gemma-4-26b-a4b-it:free / hard: {}
  google/gemma-4-26b-a4b-it:free / medium: {}
  liquid/lfm-3-1.7b:free / easy: {'NO_JSON': 5}
