# Xếp lịch họp có ràng buộc · LAB 19

## Làm gì

Environment sinh bài xếp lịch họp từ seed: N cuộc họp (`M1…`), N khung giờ (`S1…`, theo thứ tự thời gian), người tham dự, và các ràng buộc (người bận ở khung giờ, cuộc họp A trước B, cuộc họp không được ở khung giờ X, một người không dự hai cuộc họp cùng lúc). Model nộp **một** lịch dạng JSON `{"M1": "S3", ...}`. Verifier chấm bằng code.

- `reset(seed, difficulty)` ([env.py](env.py)): cùng seed thì cùng task. Generator sinh lời giải ẩn trước, rồi chỉ thêm những ràng buộc mà lời giải ẩn thỏa mãn, nên task **luôn giải được**. Ràng buộc chỉ được thêm khi nó loại bớt lời giải, nên không có ràng buộc thừa. Bộ giải brute-force đếm số lời giải của mỗi task (`n_solutions`).
- Độ khó: `easy` 4 họp/4 slot (≤6 lời giải), `medium` 5/5 (≤3), `hard` 6/6 (≤2).
- Task có **nhiều lời giải đúng**, nên verifier kiểm từng ràng buộc chứ không so với một đáp án duy nhất.

## Verifier kiểm gì ([verifier.py](verifier.py))

Theo thứ tự, gặp lỗi đầu tiên ở tầng parse thì dừng:
1. Có đúng **một** đối tượng JSON trong output (0 → `NO_JSON`, >1 → `MULTI_JSON`). Văn bản xung quanh và khối ```` ```json ```` được chấp nhận.
2. Không có key trùng (`DUP_KEY`). Mặc định `json.loads` lấy giá trị sau cùng, nên key trùng sẽ âm thầm che lịch sai.
3. Đủ mọi cuộc họp (`MISSING`), không có key lạ (`EXTRA`).
4. Mỗi giá trị là một khung giờ hợp lệ (`BAD_VALUE`). *Quyết định:* chấp nhận khác hoa/thường và khoảng trắng (`"s3 "` → `S3`).
5. Mọi ràng buộc thỏa (`PERSON_CONFLICT`, `UNAVAILABLE`, `ORDER`, `NOT_IN`). Liệt kê **tất cả** vi phạm.

## Đã thử lừa verifier thế nào ([redteam.py](redteam.py) → [redteam_results.md](redteam_results.md))

Tôi viết 21 loại output của một "model lười" và chạy chúng trên 90 task (seed 0–29 × 3 độ khó). Với mỗi ca, đáp án đúng lấy từ ý định của ca đó, hoặc từ tập lời giải brute-force nếu ca chỉ có một lịch.

- **v1 (bản đầu, ngây thơ, vẫn giữ trong code):** lấy mọi `{...}` bằng regex, cho PASS nếu *bất kỳ* object nào không vi phạm, và chỉ kiểm các cuộc họp có mặt. v1 bị lừa ở **10 loại** output, mỗi loại 90/90 task: `{}`, thiếu cuộc họp, chỉ nộp một cuộc họp, key lạ, slot không tồn tại, giá trị là danh sách slot, lịch lồng trong key khác, nộp nhiều lịch, sai trước đúng sau, key trùng.
- Ở ca chữ thường `"s3"`, v1 cho PASS **đúng nhưng vì lý do sai**: v1 bỏ qua mọi giá trị không hợp lệ, nên thực ra nó đang chấm một lịch rỗng.
- **v2 (bản dùng thật):** chấm đúng ý định ở 21/21 loại, trên mọi task thử. Ca "lời giải hợp lệ khác" chỉ áp dụng được cho 78/90 task có nhiều hơn một lời giải.
- **Giới hạn của phần red team:** ràng buộc trong verifier và trong bộ giải brute-force dùng chung hàm `violations()`. Nếu hàm đó sai thì red team không bắt được. Phần red team chủ yếu kiểm tầng parse và tính đầy đủ.

## Số liệu

**Baseline đoán ngẫu nhiên** (`--backend random`, seed 0–29, k=8, [baseline/summary.md](baseline/summary.md)): easy 8/240 PASS (3.3%), medium 0/240, hard 0/240. Đoán bừa không qua được task.

**Model:** `liquid/lfm-3-1.7b:free` qua OpenRouter (miễn phí, model 1.7B có reasoning), temperature 0.8, `max_tokens` 8192, chạy ngày 2026-12-03. Phần reasoning của model được lưu trong trường `reasoning` của mỗi lượt.

| độ khó | task (seed) | lượt | lỗi gọi | PASS | pass rate | task toàn PASS | task toàn FAIL | task có cả hai |
|---|---|---|---|---|---|---|---|---|
| easy | 20 (0–19) | 40 (k=2) | 0 | 17 | 42.5% | 6 | 9 | 5 |

Giữ sau dedupe (cùng task + cùng lịch): **13** mẫu, bỏ 4 lượt PASS trùng lịch. Xem [dataset/kept.jsonl](dataset/kept.jsonl). Bảng gốc ở [dataset_summary.md](dataset_summary.md). Mẫu bị loại kèm lý do: [dataset/rejected_samples.jsonl](dataset/rejected_samples.jsonl).

Lý do FAIL: 22/23 lượt FAIL là `NO_JSON`, và cả 22 lượt này đều có `finish_reason = length`: model suy nghĩ hết 8192 token, chưa kịp viết đáp án. Chỉ 1 lượt nộp lịch mà vi phạm ràng buộc (`NOT_IN`). Mọi lượt kết thúc bình thường (`stop`) thì 17/18 PASS. Nghĩa là với model này, cái khó là **giải trong giới hạn token**, chứ không phải nộp sai lịch. Pass rate 42.5% đo khả năng giải easy *trong 8192 token*.

**Hiệu chỉnh** ([calib/summary.md](calib/summary.md)):
- `lfm-3-1.7b`, easy, `max_tokens` 4096: 1/6 PASS, 5 lượt bị cắt. Lần thử đầu với 256 token cho output rỗng, vì toàn bộ token dành cho reasoning; file của lần đó đã xoá trước khi sửa code. Vì vậy lần chạy chính tăng lên 8192.
- `gemma-4-26b-a4b-it:free` ở cả 3 mức: 18/18 lượt lỗi HTTP 429 (rate limit phía nhà cung cấp). Không có số liệu nào về model này.
- Không kịp hiệu chỉnh mức medium/hard với `lfm`.

**Một lỗi đã sửa trong dữ liệu:** bản `generate.py` lúc chạy ghi nhầm `model = "random"` cho mọi backend khác Ollama. Sau khi sửa code, trường `model` của các file `runs/lfm_*`, `calib/lfm_*`, `calib/gemma_*` được gán lại theo đúng lệnh đã chạy, và mỗi bản ghi có cờ `model_field_fixed: true`. Output và kết quả chấm không đổi.

## Chạy lại

Chỉ cần Python ≥ 3.10 (thư viện chuẩn), và một key OpenRouter miễn phí (hoặc [Ollama](https://ollama.com) với `--backend ollama`).

Mọi lệnh chạy bên trong thư mục `xep_lich`.

```bash
cd xep_lich
# 1) Tính lại số liệu từ dữ liệu đã nộp (không cần model, không cần key)
python build_dataset.py                                      # chấm lại runs/: 40 lượt, 17 PASS, giữ 13
python redteam.py --seeds 0-29 --difficulty all              # bảng v1/v2

# 2) Sinh lại từ đầu bằng model (cần OPENROUTER_API_KEY=... trong file .env)
#    Ghi ra thư mục mới để không trộn với runs/ và không ghi đè dataset/.
#    Lần chạy chính chia seed thành 10 tiến trình song song; một tiến trình cũng ra cùng loại kết quả.
python generate.py --backend openrouter --model liquid/lfm-3-1.7b:free --difficulty easy --seeds 0-19 --k 2 --max-tokens 8192 --out runs_new/lfm_easy.jsonl
python build_dataset.py runs_new/*.jsonl --out-dir dataset_new
```

`generate.py` ghi **mọi** lượt vào `runs/` (output thô, cả lượt FAIL và lượt lỗi), và chạy lại thì tiếp tục từ chỗ dừng. `build_dataset.py` luôn chấm lại từ output thô, nên khi vá verifier thì chạy lại lệnh này là cả pool được chấm lại.

## Còn thiếu / giới hạn

- Chỉ có một dạng bài: ràng buộc cố định 4 loại, tối đa 6 họp/6 slot, tên người và khung giờ lặp lại giữa các task. Độ đa dạng thấp.
- Single-turn: model không nhận phản hồi để sửa. Dataset không có trajectory nhiều bước.
- `response` là output thô của model nhỏ, có thể kèm văn bản thừa. Chưa chuẩn hoá cho SFT.
- Bài được sinh để luôn giải được, nên dataset không có ca "không có lời giải" (model nên trả lời "không xếp được").
- Dataset nhỏ: 13 mẫu, chỉ ở mức easy, một model. Không kịp chạy medium/hard.
- Model và nhà cung cấp trên OpenRouter có thể đổi, và tham số `seed` không đảm bảo lặp lại đúng output. Chạy lại sẽ cho số gần giống chứ không trùng khớp.
- 22 lượt bị cắt vẫn nằm trong `runs/`. Muốn biết model có giải được không nếu cho nhiều token hơn thì phải chạy lại với `max_tokens` lớn hơn.
- Chưa chấm tay mẫu thật để đo tỉ lệ đồng ý giữa người và verifier.

*Có dùng AI coding assistant (Claude Code) để viết code, chạy pipeline và viết README. Tôi chọn đề tài, chọn model/backend và duyệt kết quả.*
