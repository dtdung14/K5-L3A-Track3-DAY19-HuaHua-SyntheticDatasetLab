Nguồn: runs\lfm_easy_s0.jsonl, runs\lfm_easy_s10.jsonl, runs\lfm_easy_s12.jsonl, runs\lfm_easy_s14.jsonl, runs\lfm_easy_s16.jsonl, runs\lfm_easy_s18.jsonl, runs\lfm_easy_s2.jsonl, runs\lfm_easy_s4.jsonl, runs\lfm_easy_s6.jsonl, runs\lfm_easy_s8.jsonl

| model | độ khó | task | lượt | lỗi gọi | chấm | PASS | pass rate | task toàn PASS | task toàn FAIL | task có cả hai |
|---|---|---|---|---|---|---|---|---|---|---|
| liquid/lfm-3-1.7b:free | easy | 20 | 40 | 0 | 40 | 17 | 42.5% | 6 | 9 | 5 |

Giữ sau dedupe (cùng task + cùng lịch): 13 mẫu -> dataset/kept.jsonl

Lý do FAIL (mã đầu tiên của mỗi lượt):
  liquid/lfm-3-1.7b:free / easy: {'NO_JSON': 22, 'NOT_IN': 1}
