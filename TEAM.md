# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `HuaHua`
- Lớp: `L3A`
- Nơi nộp: https://github.com/dtdung14/K5-L3A-Track3-DAY19-HuaHua-SyntheticDatasetLab/tree/main/xep_lich (README: [xep_lich/README.md](xep_lich/README.md))
- Task nhóm chọn: Xếp lịch họp có ràng buộc. Model nộp một lịch JSON, verifier kiểm tra bằng code.

## Thành viên

Nhóm một người.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Đặng Thùy Dung | 2A202604116 | Environment, Verifier, Dataset và README |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

## DangThuyDung-2A202604116

### Phần việc phụ trách

Cả hai phần.
- Phần 1, environment và verifier: [xep_lich/env.py](xep_lich/env.py), [xep_lich/verifier.py](xep_lich/verifier.py), [xep_lich/redteam.py](xep_lich/redteam.py).
- Phần 2, sinh, chấm và lọc: [xep_lich/generate.py](xep_lich/generate.py), [xep_lich/llm.py](xep_lich/llm.py), [xep_lich/build_dataset.py](xep_lich/build_dataset.py), [xep_lich/README.md](xep_lich/README.md).

### Đóng góp cụ thể

- **Task:**
  - Bài xếp N cuộc họp vào N khung giờ, sinh từ seed.
  - Ràng buộc gồm: người bận ở một khung giờ, cuộc họp A trước B, cuộc họp không được ở khung giờ X, một người không dự hai cuộc họp cùng lúc.
  - Bài luôn giải được: sinh lời giải ẩn trước, rồi chỉ thêm ràng buộc mà lời giải ẩn thỏa.
  - Có 3 mức độ khó. Bộ giải brute-force đếm số lời giải của mỗi bài.
- **Verifier kiểm:**
  - Có đúng một object JSON, không có key trùng.
  - Đủ mọi cuộc họp, không có key lạ.
  - Mỗi giá trị là một khung giờ hợp lệ.
  - Mọi ràng buộc đều thỏa.
  - Khi FAIL, trả kèm mã lý do.
- **Thử lừa verifier:**
  - Viết 21 loại output gian lận hoặc ca biên, chạy trên 90 task.
  - Bản v1 ngây thơ cho PASS nếu bất kỳ object nào hợp lệ, và chỉ kiểm các cuộc họp có mặt. v1 bị lừa ở 10 loại, ví dụ `{}`, thiếu cuộc họp, nộp nhiều lịch, key trùng.
  - Bản v2 vá bằng cách bắt buộc đúng một object, đủ key, không key trùng. v2 chấm đúng cả 21 loại.
- **Dataset:**
  - `liquid/lfm-3-1.7b:free` (OpenRouter), mức easy, seed 0–19, k=2: sinh 40 lượt, 17 PASS (42.5%).
  - Giữ 13 mẫu sau dedupe.
  - Loại 23 lượt: 22 lượt `NO_JSON` vì model hết token trước khi trả lời, 1 lượt `NOT_IN`.
- **AI coding assistant:** dùng Claude Code để viết code, chạy pipeline và viết README. Tôi chọn đề tài, chọn model/backend và duyệt kết quả.

### Bằng chứng

- Commit: `ad9e0bc` (code, dữ liệu, README), `82c9ef0` (xoá log console), `e1e9a22` (thêm TEAM.md), `1c4b8b5` (sửa cách xưng hô và dòng về AI trong README).
- Tính lại số liệu từ dữ liệu đã có, không cần gọi model:
  ```bash
  cd xep_lich
  python build_dataset.py                              # 40 lượt, 17 PASS, giữ 13
  python redteam.py --seeds 0-29 --difficulty all      # bảng v1/v2
  ```
- Phần chưa làm:
  - Chưa chạy mức medium/hard với model thật.
  - Model `gemma-4-26b-a4b-it:free` bị rate limit 18/18 lượt nên không có số liệu.
  - Chưa chấm tay để đo tỉ lệ đồng ý giữa người và verifier.
  - Đã ghi trong README.
