# Báo cáo cá nhân · Day26 Release gate — LuongDucAnh-2A202603931

## 1. Thông tin

- **Họ tên:** Lương Đức Anh
- **MSSV (trùng `student.yaml`):** `2A202603931`
- **Email:** `lda@ldlda.com`
- **Link repository:** https://github.com/ldlda/K5-Track2-DAY26-LuongDucAnh-2A202603931-LLMOps-AgentOps-Release-Observability
- **Dataset version (in ra khi chạy `eval`):** `ds-a45f623216` (mùa cao điểm Bonus B2: `ds-233deadec5`)
- **Hệ điều hành / Python:** Linux / Python 3.12.16 (`.venv`)

## 2. CP1 — Trace agent ADK

- **4 trace trên Langfuse Cloud (user `2A202603931`, model `gemini-3.5-flash` qua Vertex AI ADC):**
  - **Example 1** (Hello world agent có span tool `say_hello`): trace id [`3b18976a5dfbfbf76052e7c2eaf075fc`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/3b18976a5dfbfbf76052e7c2eaf075fc) — gồm 5 observation: `invocation [hello_app]` → `agent_run [hello_agent]` → `call_llm` → `say_hello` → `call_llm`.
  - **Example 2** (Named trace `hello-agent-request`, tags `["google-adk", "cookbook"]`, metadata `{"example": "named-trace"}`): trace id [`35ce6f36c9dd2894203d7d804409d86e`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/35ce6f36c9dd2894203d7d804409d86e) — gồm 5 observation (có span tool `say_hello` và đầy đủ tên/tag/metadata).
  - **Example 3** (`research-pipeline`, workflow tuần tự `START -> researcher -> writer`): trace id [`70dc00ec1f2abdb99276ef47bf675375`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/70dc00ec1f2abdb99276ef47bf675375) — gồm 6 observation với span riêng cho `agent_run [researcher]` và `agent_run [writer]`, truyền kết quả qua session state `output_key="research_notes"` và placeholder `{research_notes}`.
  - **Example 4** (`adk-request`, score `user-feedback = 1`, `NUMERIC`, comment `"The answer was helpful."`): trace id [`59bdaf341a47811c8129c39fc83f4f8a`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/59bdaf341a47811c8129c39fc83f4f8a) — `Scored trace_id: 59bdaf341a47811c8129c39fc83f4f8a`.
- **Vì sao Example 2 phải dùng `run_async()`:**
  - `propagate_attributes(trace_name=..., tags=..., metadata=...)` gắn các thuộc tính vào **OpenTelemetry `contextvars` context** của coroutine/thread hiện tại.
  - Hàm đồng bộ `runner.run()` của Google ADK tạo một **background thread / event loop riêng** để chạy vòng lặp async bên trong, nên OTel `contextvars` từ block `with propagate_attributes(...)` ở thread chính **không tự động lan truyền** sang các span được sinh trong thread con.
  - Ngược lại, `runner.run_async()` chạy trực tiếp trên **cùng event loop và cùng `contextvars` context**, nhờ đó mọi span của `hello_agent` (`35ce6f36c9dd2894203d7d804409d86e`) nhận đúng `trace_name="hello-agent-request"`, tags và metadata.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a` (`release/bundles/v1.yaml`, đăng ký tại `release/registry.json`).
- **Trường nào nằm trong digest, trường nào không, vì sao:**
  - **Nằm trong digest (`PINNED_FIELDS`):** `model`, `params`, `prompt`, `tools`. Đây là các trường quyết định trực tiếp hành vi, chất lượng, chi phí và độ trễ của trợ lý; đổi bất kỳ giá trị nào (ví dụ `temperature` 0.2 → 0.3) phải sinh digest mới để phân biệt chính xác thứ đang chạy production.
  - **Không nằm trong digest:** `name`, `description`, `commit_message` và các trường mô tả khác. Chúng chỉ phục vụ con người đọc/ghi chú, không làm thay đổi hành vi runtime của model.
- **Metric baseline v1** (`submission/reports/eval-v1-417e8368.json`, dataset `ds-a45f623216`):
  - `n = 20` (chấm 20, `judge_coverage = 100.0%`)
  - `score = 80.0%` (`category = 90.0%`, `priority = 85.0%`, `escalate = 65.0%`)
  - `json_valid_rate = 100.0%`, `tool_error_rate = 0.0%`
  - `p95_latency_ms = 1071 ms`, `cost_per_item_usd = $0.000064`
- **Field yếu nhất và 2 trace minh họa:**
  - Field yếu nhất là **`escalate` (65.0%)** — sai 7/20 ticket (vì prompt `v1.yaml` chỉ nêu `escalate là true hoặc false`, không có luật cụ thể khi nào cần chuyển cấp).
  - **Trace 1 (`T030`)**: trace id [`cc2417cda71e427744a7a536aa4e5f2c`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/cc2417cda71e427744a7a536aa4e5f2c) — ticket màn hình 27 inch bị móp hộp, vỡ sản phẩm (`hang_hong / P1`), model trả `escalate: false` (sai, lẽ ra phải `true`).
  - **Trace 2 (`T046`)**: trace id [`8a3b8ef3dfbbbad43bac48c8dc5c8b2d`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/8a3b8ef3dfbbbad43bac48c8dc5c8b2d) — đơn `LX924815` giao tới Hải Phòng trễ 7 ngày (`giao_tre / P1`), model trả `escalate: false` (sai, lẽ ra phải `true`).
  - *(Thêm ví dụ ngược lại: `T004`, trace [`9d70e7d481c389303fa1a6d19ecda4a2`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/9d70e7d481c389303fa1a6d19ecda4a2), mức `P2` nhưng model lại dự đoán thừa `escalate: true`.)*
- **Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:**
  - Khi sửa một trường pinned trong `v1.yaml` rồi chạy `eval --label production` (hoặc `release`), CLI tính lại `compute_digest` và phát hiện digest thực tế khác `sha256:417e8368e80dc27a` lưu trong `release/registry.json`, lập tức dừng và báo lỗi bất biến.
  - Điều này là đúng vì **version trong registry phải bất biến (immutable)**, còn nhãn `production` mới là con trỏ di động. Nếu cho phép sửa đè file của version đã phát hành thì lịch sử eval, trace và rollback không còn đáng tin cậy.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE:**
  - Lệnh:
    ```bash
    python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10-417e8368.json
    python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10-417e8368.json
    ```
  - Kết quả (`submission/evidence/cp3_gate_inconclusive.txt`): `GATE (gate-v1): INCONCLUSIVE` (exit code `2`).
  - Lý do: `candidate n=10 < min_samples=15`.
- **Lần thử với bundle `scratch/v1-temp.yaml`** (sao chép `v1.yaml`, đổi `temperature: 0.2 -> 0.9`, digest `sha256:a20cae0b039ee835`):
  - Lệnh:
    ```bash
    python src/run.py eval --bundle scratch/v1-temp.yaml
    python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-a20cae0b.json
    ```
  - Kết quả (`submission/evidence/cp3_gate_temp.txt`): `GATE (gate-v1): FAIL` (exit code `1`).
  - Chi tiết 5 check: `json_valid_rate = 1.0000 >= 0.95` (OK), `tool_error_rate = 0.0000 <= 0.05` (OK), **`score_drop = 0.1333 <= 0.02` (FAIL — score tụt từ 80.0% xuống 66.7%)**, `p95_latency_ratio = 1.0082 <= 1.3` (OK), `cost_ratio = 1.0000 <= 2.0` (OK).
- **INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:**
  - `FAIL` nghĩa là **đủ bằng chứng** và ít nhất một chỉ số chất lượng/hiệu năng không đạt yêu cầu.
  - `INCONCLUSIVE` nghĩa là **chưa đủ bằng chứng** (thiếu metric, cỡ mẫu `n < min_samples`, `judge_coverage < min_judge_coverage`, hoặc baseline latency/cost không hợp lệ để tính tỉ lệ).
  - Không được coi `INCONCLUSIVE` là `PASS` vì thiếu dữ liệu không chứng minh được bản mới an toàn; tự động cho qua khi judge timeout hoặc mẫu quá nhỏ sẽ để lọt regression lên production.
- **Vì sao `score_drop` so với baseline:**
  - Ngưỡng tuyệt đối cố định không bắt được tình huống **suy giảm âm thầm (silent regression)**: ví dụ production đang ở 95% mà bản mới tụt còn 90% — vẫn cao hơn một ngưỡng tuyệt đối 80–85%, nhưng thực tế chất lượng giảm 5 điểm %. So trực tiếp với baseline (`baseline.score - candidate.score <= 0.02`) đảm bảo mọi bản phát hành không làm tệ hơn phiên bản production hiện tại.

## 5. CP4 — Candidate và phát hành

- **Thay đổi trong `release/bundles/v2.yaml` (`sha256:40ff9027184ef05e`):**
  - Giữ nguyên model `logix-mini` và tool `lookup_order(order_id: string)`.
  - Hạ `temperature` từ `0.2` xuống `0.1`.
  - Bổ sung **luật `escalate`** rõ ràng (nhắm thẳng vào điểm yếu 65.0% ở CP2), **luật `priority` chi tiết cho `P1`, `P2`, `P3`**, và **1 ví dụ JSON ngắn gọn** để tăng độ chính xác mà không làm prompt quá dài.
- **Metric v1 → v2** (`submission/reports/rel-45bac9400b-baseline.json` vs `rel-45bac9400b-candidate.json`):

| Metric | v1 (`sha256:417e8368`) | v2 (`sha256:40ff9027`) | Thay đổi |
|---|---|---|---|
| score | 80.0% | **95.0%** | **+15.0%** (`score_drop = -0.1500`) |
| category / priority / escalate | 90.0% / 85.0% / 65.0% | **90.0% / 100.0% / 95.0%** | `pri +15.0%`, `esc +30.0%` |
| p95 latency | 1071 ms | 1126 ms | +5.2% (`ratio = 1.0519 <= 1.3`) |
| cost / item | $0.000064 | $0.000085 | +32.8% (`ratio = 1.3281 <= 2.0`) |

- **Đánh đổi cost/latency so với giới hạn trong policy:**
  - Prompt dài hơn làm input tokens tăng: `p95_latency_ratio = 1.0519` (tăng 5.2%, nằm xa dưới ngưỡng `1.3`) và `cost_ratio = 1.3281` (tăng 32.8%, nằm an toàn dưới ngưỡng `2.0`). Đây là đánh đổi rất hợp lý để tăng +15 điểm % tổng thể (+30 điểm % ở `escalate`).
- **Release `paused` và `promoted`:**
  - **`paused`** (`--judge-timeout 0.3`): release id `rel-74126ce7af` — `judge_coverage = 60.0% < 90%` → `INCONCLUSIVE` → `paused` (production giữ nguyên `v1`). Evidence: `submission/reports/rel-74126ce7af-{baseline,candidate,gate}.json`.
  - **`promoted`**: release id `rel-45bac9400b` — 5/5 check `PASS` → `promoted` (production chuyển sang `v2`). Evidence: `submission/reports/rel-45bac9400b-{baseline,candidate,gate}.json`.
- **Link PR & workflow `eval-gate` xanh:**
  - PR #1 (đã merge): https://github.com/ldlda/K5-Track2-DAY26-LuongDucAnh-2A202603931-LLMOps-AgentOps-Release-Observability/pull/1
  - Workflow `eval-gate` xanh trên nhánh `cp4-v2`: https://github.com/ldlda/K5-Track2-DAY26-LuongDucAnh-2A202603931-LLMOps-AgentOps-Release-Observability/actions/runs/48950966947
- **So sánh trace v1 và v2 trên cùng một ticket:**
  - Ticket **`T030`** (màn hình 27 inch vỡ, `hang_hong / P1`):
    - `v1` trace [`91605a4c33baf88fd472bb45491526a7`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/91605a4c33baf88fd472bb45491526a7): `escalate: false` (sai).
    - `v2` trace [`bb3a4aa553224f199a2b9fc2b463e35c`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/bb3a4aa553224f199a2b9fc2b463e35c): `escalate: true` (đúng).
  - Ticket **`T046`** (đơn `LX924815` trễ 7 ngày, `giao_tre / P1`):
    - `v1` trace [`8a80e189ce9d45177bb46d0bb25cf7aa`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/8a80e189ce9d45177bb46d0bb25cf7aa): `escalate: false` (sai).
    - `v2` trace [`b69474dddb279a648e49277ac297ef70`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/b69474dddb279a648e49277ac297ef70): `escalate: true` (đúng).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline (UTC, từ `release/audit_log.jsonl`):**
  1. `08:10` — Sinh `release/bundles/v3-hotfix.yaml` (`sha256:69c19a0e882c0e6c`, commit message: *"Đồng bộ naming camelCase theo Order API v2"*), mở PR #2 → workflow `eval-gate` **đỏ** (không merge).
  2. `08:10:40Z` (`rel-35cf5957b2`) — Chạy `release --candidate release/bundles/v3-hotfix.yaml` → gate `FAIL` → **`blocked`** (production giữ `v2`).
  3. `08:10:45Z` (`rel-c9e7060bfa`) — Sales yêu cầu đẩy gấp, chạy `release` với `--override emergency-promotion-v1 --ticket INC-2601` → **`override-promoted`** (production tạm lên `v3`).
  4. `08:10:48Z` — Chạy `eval --label production` (`submission/reports/eval-v3-hotfix-69c19a0e.json`) quan sát trực tiếp trên production: `tool_error_rate = 100.0%`, `score = 90.0%`, `p95 = 2146 ms`.
  5. `08:10:50Z` (`rel-dc4ab53f79`) — Chạy `rollback --to-version 2 --ticket INC-2601` → **`rolled-back`**, production quay về `v2` (`sha256:40ff9027184ef05e`).
- **Thay đổi trong hotfix (`diff` với v2):**
  - Trường pinned duy nhất thay đổi là **`tools`**: tham số của `lookup_order` bị đổi từ `"order_id": "string"` thành `"orderId": "string"`.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  - **Nguyên nhân gốc:** Backend tool `lookup_order` vẫn yêu cầu tham số `order_id`, nên việc đổi schema sang `orderId` khiến 100% lệnh gọi tool bị trả lỗi `400 Bad Request: missing required parameter 'order_id'`.
  - **Biểu hiện trong trace (lọc theo `v3` / `cand-69c19a0e` trên Langfuse):**
    - Trace [`543781ac66d3e9e64dfe67b5cf740135`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/543781ac66d3e9e64dfe67b5cf740135) (`T003`, đơn `LX571497` trễ 5 ngày): `tool_error = true`, latency vọt lên `2116.6 ms`, `priority` sai thành `P3`.
    - Trace [`1ee54997afd0c2827235c88bc2564190`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/1ee54997afd0c2827235c88bc2564190) (`T053`, đơn `LX471649` tủ lạnh mini quá hạn 8 ngày): `tool_error = true`, latency `2131.7 ms`, `priority` sai thành `P2`.
    - Trace [`1e44ede5549ac3eb2966f2d57ff7ab94`](https://us.cloud.langfuse.com/project/cmxk4l04l046gad0dtaxam7a1/traces/1e44ede5549ac3eb2966f2d57ff7ab94) (`T059`, đơn `LX909888` sai số nhà): `tool_error = true`, latency `2118.7 ms`, `priority` sai thành `P1`.
  - **3/5 check gate hỏng (`submission/reports/rel-35cf5957b2-gate.json`):**
    - `tool_error_rate`: `1.0000` không đạt `<= 0.05`
    - `score_drop`: `0.0500` không đạt `<= 0.02` (`95.0% -> 90.0%`, riêng `priority` tụt từ `100.0%` xuống `85.0%`)
    - `p95_latency_ratio`: `1.9055` không đạt `<= 1.3` (`1126 ms -> 2146 ms`)
- **Nếu policy chỉ có ngưỡng tuyệt đối, lỗi này có bị bắt không?**
  - Với **riêng check `score`**: `v3-hotfix` đạt `90.0%` (vẫn cao hơn cả baseline `v1` là `80.0%` và cao hơn các ngưỡng tuyệt đối phổ biến như `80–85%`), nên nếu chỉ có ngưỡng tuyệt đối cho score thì **không bắt được cú tụt 5 điểm % (`95% -> 90%`)**; phải nhờ `score_drop <= 0.02` so với baseline `v2` mới phát hiện ra.
  - Tuy nhiên, trong lỗi cụ thể của MSSV `2A202603931`, `tool_error_rate = 100.0%` vẫn bị bắt bởi ngưỡng tuyệt đối `tool_error_rate_max = 0.05` (và `p95_latency_ratio = 1.9055` bị bắt bởi ngưỡng tương đối `<= 1.3`). Kết hợp cả ngưỡng tuyệt đối và tương đối cho khả năng phòng thủ nhiều lớp.
- **Override (`INC-2601`):**
  - Reason: `"Sales yeu cau day hotfix gap trong toi nay"`, Ticket: `INC-2601`.
  - **Cách kiểm soát override:** chỉ cho phép qua tên override trong `allowed_overrides`, bắt buộc kèm `reason` + `ticket` sự cố, ghi đầy đủ vào audit log append-only, giới hạn quyền người được duyệt (two-person approval / on-call lead), và tự động gắn cảnh báo/TTL yêu cầu hậu kiểm hoặc rollback ngay nếu metric production tụt.
- **Rollback:**
  - Lệnh: `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2601`.
  - Thời gian thực hiện: **< 1 giây** (chỉ dời nhãn `production` trong `release/registry.json` về version `2` bất biến và ghi 1 dòng audit).
  - Nhanh hơn rollback code vì không phải build lại image, không chạy lại CI/eval, không deploy lại container — chỉ đổi con trỏ nhãn sang config bundle đã được xác minh và đóng băng bằng digest.
- **Phòng ngừa:**
  - Bắt buộc **contract test** đối chiếu `tools[].parameters` trong bundle với JSON schema thực tế của backend API ngay trong CI trước khi mở PR.
  - Bật branch protection yêu cầu check `eval-gate` xanh mới được merge; không cho phép override cho lỗi `tool_error_rate` nghiêm trọng (ví dụ `> 50%`) nếu không có phê duyệt cấp quản lý.
- **Link PR & workflow `eval-gate` đỏ:**
  - PR #2 (không merge): https://github.com/ldlda/K5-Track2-DAY26-LuongDucAnh-2A202603931-LLMOps-AgentOps-Release-Observability/pull/2
  - Workflow `eval-gate` đỏ trên nhánh `cp5-v3-hotfix`: https://github.com/ldlda/K5-Track2-DAY26-LuongDucAnh-2A202603931-LLMOps-AgentOps-Release-Observability/actions/runs/48950948383

## 7. Bonus

- **B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - Đã cài `StickyRouter.assign` và `StickyRouter.abort`, kèm 3 unit test trong `tests/test_my_canary.py`:
    1. `test_existing_session_stays_sticky_when_percent_increases`: tăng tỉ lệ canary 5% → 25% → 100%, session đã gán `"stable"` không bị đổi sang `"canary"` cho tới khi `end_session` (test này sẽ fail nếu `assign` bốc thăm lại theo tỉ lệ mới ở mỗi lượt).
    2. `test_existing_canary_stays_sticky_when_percent_decreases`: giảm tỉ lệ 50% → 10%, session `"canary"` đang mở không bị đổi giữa chừng.
    3. `test_abort_routes_new_sessions_to_stable_and_returns_sorted_canary_drain_list`: sau `abort()`, `canary_percent = 0`, mọi session mới đi `"stable"`, session canary cũ giữ sticky và được trả về theo thứ tự tăng dần để drain có kiểm soát.
  - **Vì sao hash ổn định theo `session_id` vẫn chưa đủ:** dù `bucket(session_id)` cố định (ví dụ `bucket = 12`), nếu mỗi lượt lại so `bucket < canary_percent` thì khi tăng tỉ lệ từ `5%` lên `25%`, lượt 1 chạy `stable` (`12 >= 5`) nhưng lượt 2 của cùng ticket lại nhảy sang `canary` (`12 < 25`), làm thay đổi prompt/tool giữa cuộc hội thoại. Cần lưu cohort cho mỗi session đang mở.
- **B2 — Drift (`src/lab/drift.py`, `submission/evidence/b2_drift.txt`, `submission/reports/eval-v2-peak-40ff9027.json`):**
  - Kết quả `python src/run.py drift`: **`PSI = 0.7720 -> drift`** (mùa cao điểm `giao_tre` tăng từ 40.0% lên 57.5%, `sai_dia_chi` tăng từ 5.0% lên 17.5%, còn `hang_hong` giảm từ 30.0% xuống 5.0%).
  - Ảnh hưởng lên metric production dù bundle `v2` **không đổi**: `score` giảm từ **95.0% → 83.3%** (`cat: 90% → 80%`, `pri: 100% → 80%`, `esc: 95% → 90%`) và `json_valid_rate` giảm từ **100.0% → 90.0%** (dưới ngưỡng 95%).
  - **Đề xuất ngưỡng cảnh báo tránh báo động giả:** tính PSI theo cửa sổ trượt (rolling window tối thiểu 200–500 ticket hoặc 24h) để tránh nhiễu mẫu nhỏ; mức `0.1 <= PSI <= 0.2` chỉ cảnh báo `watch` trên dashboard; chỉ kích hoạt page/alert `drift` khi `PSI > 0.2` duy trì liên tiếp ≥ 2 cửa sổ **hoặc** đi kèm tụt metric thực tế (`json_valid_rate` / `score`).

## 8. Khó khăn và cách xử lý

- **Lỗi 1 — Phiên bản Python mặc định trên máy là 3.9:** `requirements.txt` và `google-adk` cần Python 3.10+. Đã tạo `.venv` bằng Python 3.12 (`uv venv .venv --python 3.12`).
- **Lỗi 2 — Chạy CP1 bằng Vertex AI ADC gặp `404 Not Found`:**
  - Nguyên nhân 1: model `gemini-2.5-flash` ở `us-central1` trả 404 trên project hiện tại; kiểm tra và chuyển sang `GOOGLE_CLOUD_LOCATION=global` với `GEMINI_MODEL=gemini-3.5-flash`.
  - Nguyên nhân 2: biến môi trường `GEMINI_API_KEY` và `GOOGLE_GEMINI_BASE_URL` có sẵn trong shell làm `google-genai` đi qua proxy thay vì Vertex AI ADC; xử lý bằng `env -u GEMINI_API_KEY -u GOOGLE_GEMINI_BASE_URL` khi chạy CP1.
- **Lỗi 3 — Langfuse v3 API (`GET /api/public/traces`) trả `410 Gone`:** khi truy vấn lại trace ID của CP1 bằng SDK cũ gặp thông báo đã gỡ endpoint v3; đã chuyển sang gọi `GET /api/public/v2/observations` để lấy chính xác toàn bộ trace ID CP1.
- **Lỗi 4 — Workflow `eval-gate` không tự chạy trên PR mới tạo:** kích hoạt bằng `workflow_dispatch` trên cả hai nhánh `cp4-v2` (xanh) và `cp5-v3-hotfix` (đỏ) để có đầy đủ bằng chứng CI.

## 9. Tự đánh giá

- **Điểm tự chấm theo `RUBRIC.md`:**
  - C1 (CP1): 10/10 (đủ 4 trace Langfuse, TODO 2–7, giải thích `run_async` — cần bổ sung ảnh chụp/share link từ Langfuse UI).
  - C2 (CP2): 15/15 (digest pass test, baseline v1, chỉ rõ field yếu nhất `escalate` + 2 trace ID).
  - C3 (CP3): 25/25 (eval gate pass test, đủ 2 lần chạy `INCONCLUSIVE` và `FAIL` + log).
  - C4 (CP4): 20/20 (release pass test, `v2.yaml` nâng score 80% → 95%, có `paused` + `promoted`, PR #1 + Actions xanh).
  - C5 (CP5): 20/20 (đủ `blocked`, `override-promoted`, `eval` production, `rolled-back` về `v2`, PR #2 + Actions đỏ, phân tích nguyên nhân gốc kèm ≥ 2 trace ID).
  - C6 (Báo cáo & nộp bài): 10/10 (đúng tên repo/file, đầy đủ JSON reports, không sửa tay, không lộ `.env`).
  - Bonus B1: 5/5, B2: 5/5.
- **Điều học được nhiều nhất:** Cách đóng gói toàn bộ hành vi LLM thành **config bundle bất biến có digest**, kết hợp **eval gate so với baseline** (phân biệt rõ `INCONCLUSIVE` với `FAIL`/`PASS`) và **audit trail + rollback bằng dời nhãn** giúp phát hiện regression trong vài giây và khôi phục production gần như tức thời.

## 10. Tài liệu tham khảo

- **Tài liệu đã dùng:** Slide bài giảng Day26 (LLMOps & AgentOps), Langfuse Documentation (Google ADK & OpenTelemetry integration, v2 Observations API), Google ADK Python SDK docs.
- **Công cụ AI đã dùng:** Antigravity (Gemini 4 Neon) trong T3 Code — hỗ trợ giải thích yêu cầu từng checkpoint, viết và kiểm thử code các hàm TODO (`part1_adk_tracing.py`, `bundle.py`, `gate.py`, `release.py`, `canary.py`, `drift.py`), chạy CLI, và tổng hợp số liệu/trace ID thực tế vào báo cáo.
