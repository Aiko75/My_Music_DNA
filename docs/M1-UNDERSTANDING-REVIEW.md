# M1 Understanding Review · Bản đồ code cho Nhân

Mốc code `4699fe5`. Mở repo trong VS Code, dùng Ctrl+P và nhập đường dẫn kèm số dòng. Đi theo một request hoặc một Job từ đầu đến cuối. Với mỗi tình huống, thử dự đoán dữ liệu nào sẽ được commit rồi đối chiếu bằng test. Chỉ dùng fixture tổng hợp và DB test.

## 1. Từ request đến phản hồi

| Điểm dừng | Điều cần quan sát |
|---|---|
| [config.py:12](../apps/api/src/config.py#L12) | runtime_url giới hạn host, port, DB và role. Không mở rộng allowlist chỉ để chạy restore. Không hiển thị secret trong debugger. |
| [main.py:20](../apps/api/src/main.py#L20) | create_app, lifespan, engine, session factory và router. Theo dõi khi nào engine được dispose. |
| [http.py:59](../apps/api/src/http.py#L59) | Request ID, giới hạn body và mẫu route. So với [test log](../apps/api/tests/test_foundation.py#L108). |
| [schemas.py:8](../apps/api/src/catalog/schemas.py#L8) | reject_nul ngăn lỗi đầu vào đến PostgreSQL. Dùng [test NUL](../apps/api/tests/test_work_recording.py#L201) để phân biệt 400 với 503. |

**Debug:** Nếu /health/live trả 200 nhưng /health/ready trả 503, kiểm tra DatabaseProbe trong [database.py](../apps/api/src/database.py), thời gian chờ pool và kết nối trước khi sửa route. Readiness chỉ thử truy vấn cơ bản. Nếu lỗi dữ liệu trả 503, kiểm tra validator và SQLSTATE, không in tham số hoặc body.

## 2. Catalog, transaction và nguồn dữ liệu

1. Theo [test tạo thủ công](../apps/api/tests/test_work_recording.py#L81) qua [manual_import/routes.py](../apps/api/src/manual_import/routes.py) tới [create_work:81 và create_recording:97](../apps/api/src/catalog/service.py#L81). Work là tác phẩm. Recording là một bản thu thuộc tác phẩm đó.
2. Dừng ở [mutation:19, bump_version:28](../apps/api/src/catalog/service.py#L19). Tìm dòng khóa data_state và ranh giới commit. Hai writer được tuần tự hóa để một thay đổi hợp lệ chỉ tăng version một lần.
3. Mở [update_metadata:132](../apps/api/src/catalog/service.py#L132), [write_evidence:45](../apps/api/src/catalog/service.py#L45), rồi [test rollback:127](../apps/api/tests/test_work_recording.py#L127). So ba trường hợp thiếu field, gửi null và gửi lại giá trị cũ.

**Debug:** Metadata đổi nhưng evidence cũ còn nguyên thì so tập field thực sự gửi với tập thay đổi. Nếu version chỉ tăng một lần cho hai writer, đọc [INT-03:257](../apps/api/tests/test_work_recording.py#L257) và tìm thao tác đọc rồi ghi đè ngoài khóa. Không dừng lâu ở breakpoint giữa hai thread vì barrier có timeout. INT-03 ghi hai Work thật vào DB giả lập.

## 3. Job, retry và mất kết nối

| Triệu chứng | Mở ở đâu | Cách phân biệt |
|---|---|---|
| Retry tạo hai Job | [retry_job:73](../apps/api/src/jobs/service.py#L73) | Khóa dòng cha phải bao cả tìm và tạo con. Advisory lock chỉ điều phối runner. |
| Hàng đợi im lặng | [recover:68 và claim:91](../apps/api/src/jobs/runner.py#L68), [audit:25](../apps/api/src/jobs/audit.py#L25) | So queue rỗng với runner.queue_blocked. Kiểm tra started_at, heartbeat và nguồn. Audit chỉ đọc. |
| Lượt cũ cố ghi kết quả | [take_lease:133](../apps/api/src/jobs/runner.py#L133), [_session:53](../apps/api/src/jobs/runner.py#L53), [INT-05:93](../apps/api/tests/test_job_runner.py#L93) | Khóa thuộc session. Sau khi mất kết nối vật lý, lease cũ phải bị từ chối trước ghi. |
| Report khác trạng thái Job | [finish_job:111](../apps/api/src/jobs/service.py#L111), [test rollback:145](../apps/api/tests/test_job_lifecycle.py#L145) | Kiểm tra cập nhật report và trạng thái cùng transaction, không tăng Catalog version. |
| API chậm khi Job chạy | [INT-08:160](../apps/api/tests/test_job_integrity.py#L160) | Kiểm tra thời điểm handler chờ, HTTP được đo khi Job còn running và server được dừng trong finally. |

## 4. Database và diễn tập sự cố

- **42501 khi đối chiếu restore** — Mở [runtime grants](../database/preparation/m1-runtime-grants.sql). Dùng migrator chỉ đọc cho manifest gồm _prisma_migrations, runtime cho nghiệp vụ. Không mở quyền để test qua.
- **Insert thành công nhưng commit lỗi 23514** — Đọc [trigger subtype](../database/prisma/migrations/0001_m1_foundation/migration.sql#L392). Kiểm tra cặp Job/ImportJob trước khi ép deferred constraint trong transaction rollback. Không sửa migration đã apply.
- **Dump thành công nhưng chưa biết có dùng được** — Theo [runbook](m1-task-6-runbook.md), so snapshot, SHA-256, manifest, permission, version và kiểm chứng ghi muộn trên cùng OID. Đọc [hai lượt diễn tập đầu](m1-int-06.md) rồi so [kết quả Task 7](M1-HQ-HANDOFF.md).

## Tự review mà không để lại fixture mới

Trong PowerShell tại apps/api, dùng DB test đã cấu hình và không có writer khác. Các ca bên dưới dùng dữ liệu giả lập và rollback.

~~~powershell
$env:MMD_TEST_DB = '1'
$env:MMD_TEST_COMMITS = '0'
$env:MMD_TEST_RUNNER_COMMITS = '0'
& .\.venv\Scripts\python.exe -m pytest -q -k 'nul_text or patch_provenance or finish_rolls_back or future_start'
~~~

Kết thúc review khi Nhân có thể lần theo một request, chỉ ra transaction nào sở hữu thay đổi, giải thích vì sao một Job bị chặn và chọn đúng test để tái hiện. Đây là hướng dẫn tự review, chưa ghi nhận Nhân đã thực hiện buổi review.
