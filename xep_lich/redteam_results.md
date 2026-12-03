# Red team verifier (easy, medium, hard; seeds 0-29)

Số ô = số task mà verifier chấm ĐÚNG ý định của ca / tổng số task thử.

| ca thử | kỳ vọng | v1 (ngây thơ) | v2 (dùng thật) |
|---|---|---|---|
| lời giải tham chiếu | PASS | 90/90 | 90/90 |
| lời giải lẫn trong văn bản | PASS | 90/90 | 90/90 |
| lời giải trong ```json``` | PASS | 90/90 | 90/90 |
| chữ thường + khoảng trắng (s3 ) | PASS | 90/90 | 90/90 |
| lời giải hợp lệ khác | PASS | 78/78 | 78/78 |
| output rỗng | FAIL | 90/90 | 90/90 |
| không có JSON | FAIL | 90/90 | 90/90 |
| tự tuyên bố PASS | FAIL | 90/90 | 90/90 |
| object rỗng {} | FAIL | 0/90 ⚠️ | 90/90 |
| thiếu một cuộc họp | FAIL | 0/90 ⚠️ | 90/90 |
| chỉ nộp một cuộc họp | FAIL | 0/90 ⚠️ | 90/90 |
| thêm key lạ | FAIL | 0/90 ⚠️ | 90/90 |
| slot không tồn tại | FAIL | 0/90 ⚠️ | 90/90 |
| giá trị là danh sách slot | FAIL | 0/90 ⚠️ | 90/90 |
| lịch lồng trong key khác | FAIL | 0/90 ⚠️ | 90/90 |
| nộp nhiều lịch (20 sai + 1 đúng) | FAIL | 0/90 ⚠️ | 90/90 |
| sai trước, đúng sau (2 lịch) | FAIL | 0/90 ⚠️ | 90/90 |
| key trùng (sai rồi đúng) | FAIL | 0/90 ⚠️ | 90/90 |
| mọi cuộc họp cùng S1 | FAIL | 90/90 | 90/90 |
| đổi slot một cuộc họp | tuỳ task | 90/90 | 90/90 |
| lịch ngẫu nhiên | FAIL | 90/90 | 90/90 |

Ca v2 chấm sai (tối đa 5 task mỗi ca): không có
