# Task 5 — Integrity & Job Runner

**Trạng thái:** Task 5 đã kiểm chứng cả ba đợt. Dừng trước Task 6 theo yêu cầu của Nhân.

## Phạm vi

Runner M1 xử lý Job import giả lập, chạy như tiến trình riêng của backend. Dùng `jobs` và `import_jobs` hiện có. Chưa đọc tệp Takeout, gọi dịch vụ ngoài hoặc ghi Catalog. Dùng dấu hiệu nguồn dành riêng cho fixture của runner để không claim ngẫu nhiên Job `google_takeout` đã có trong DB test. Mục kiểm tra integrity chỉ đọc phát hiện Job thiếu subtype, báo cáo sai và trạng thái runner bất thường. Không tự sửa dữ liệu.

## Phương án đề xuất

1. Tạo Job pending và ImportJob cùng transaction. Đọc trạng thái và báo cáo qua DTO có allowlist. Phương thức gọi nội bộ trước, không tự mở endpoint hoặc chốt hợp đồng Job API mới.
2. Runner lấy PostgreSQL advisory lock cấp session theo một khóa cố định trong database đích. Claim Job pending theo thứ tự created_at/id. Commit đổi sang running và cập nhật started_at/heartbeat_at trước khi thực thi. Dùng transaction ngắn cho claim, heartbeat và kết thúc. Không giữ transaction mở suốt lúc chạy Job.
3. Giữ một kết nối vật lý riêng cho lock và mọi lần ghi trạng thái của attempt. Khi kết nối mất, attempt dừng và không nối lại để ghi kết quả cũ. Runner khác chỉ recovery sau khi lấy được cùng khóa. Nếu heartbeat quá hạn, đánh dấu Job cũ failed theo điều kiện status còn running. Retry tạo Job + subtype mới với retry_of_job_id. Không đưa Job cũ về pending hoặc sửa report đã kết thúc. Job kỹ thuật không tăng Catalog version.
4. Handler giả lập kiểm tra report shape và bộ đếm. Worker commit trạng thái cuối và report trong cùng transaction. Giữ nguyên constraint hiện có. Bất biến của report cuối được kiểm chứng ở service. Nếu cần cưỡng chế ở DB với mọi đường DML, review riêng một migration mới.

Khóa session tự giải phóng khi session PostgreSQL kết thúc. Nó chỉ phối hợp các runner tuân thủ cùng giao thức trong một database. Nếu runner bị treo nhưng session còn sống, runner khác vẫn chờ. Không cưỡng bức ngắt session từ runner. M1 chưa bảo đảm exactly-once cho side effect bên ngoài. Task 6 xử lý quy trình dừng/fence runner khi restore.

Sau review Task 5, retry qua service dùng khóa dòng Job cha và trả lại lần retry trực tiếp đầu tiên nếu đã có. Muốn thử lại sau khi Job con thất bại thì retry Job con đó. Dữ liệu retry cũ không bị tự hợp nhất. Dưới advisory lock, runner cũng recovery heartbeat nằm trong tương lai hoặc trước lúc bắt đầu nếu Job tổng hợp có started_at hợp lệ. Khi một Job running vẫn cần giữ nguyên, CLI ghi runner.queue_blocked kèm Job ID.

## Các đợt kiểm chứng

| Đợt | Nội dung | Bằng chứng yêu cầu |
|---|---|---|
| 5.1 | Mapping, lifecycle, retry và report | INT-04 và phần Job/report INT-07. Tạo parent/subtype cùng commit, báo cáo cuối giữ nguyên, lỗi và log được lọc |
| 5.2 | Claim, heartbeat và recovery | INT-05. Hai kết nối runner thật, tối đa một Job nặng có quyền thực thi, mất session và retry an toàn |
| 5.3 | Tích hợp và review | INT-08. API health vẫn phản hồi khi handler giả lập đang bận. Kiểm tra integrity chỉ đọc và ghi lại giới hạn |

Chỉ chạy trên PostgreSQL test với fixture tổng hợp. Chưa chạy INT-06 (backup/restore, Task 6) hoặc regression toàn milestone (Task 7).

## Kết quả đợt 5.1

- `apps/api/src/jobs/` có mapping hai bảng, DTO report và service nội bộ create/poll/start/heartbeat/finish/retry. Chỉ xử lý nguồn `m1_synthetic_runner`. `start_job` là thao tác chuyển trạng thái riêng lẻ, chưa thực hiện khóa toàn hệ thống.
- Service kiểm tra trạng thái dưới khóa dòng Job. Retry chỉ chấp nhận Job failed và tạo cặp Job/ImportJob mới. Khi đóng Job, trạng thái và report commit cùng nhau. Không cấp quyền mới hoặc sửa constraint. Bảo vệ report cuối thuộc service, không phải bất biến bổ sung ở PostgreSQL.
- `MMD_TEST_DB=1` và `MMD_TEST_COMMITS=0` với `npm run test:api` đạt 32 ca, bỏ qua INT-03 có commit. Ca Task 5.1 dùng PostgreSQL test và runtime role, rollback ở cuối. Đã kích hoạt các constraint deferred trong test, kiểm tra hai nhánh hoàn tất/thất bại, rollback khi tạo subtype hoặc ghi kết quả lỗi, loại metadata nhạy cảm khỏi DTO, và xác nhận Catalog version không đổi.
- 5.2 bổ sung cơ chế thực thi nêu dưới đây. INT-08 chờ đợt 5.3.

## Kết quả đợt 5.2

- `src/jobs/runner.py` giữ advisory lock trên một kết nối vật lý riêng bằng NullPool. Claim nguồn tổng hợp theo created_at/id. Runner không claim thêm nếu vẫn có Job import running. Recovery chỉ sửa Job tổng hợp có heartbeat quá hạn, mặc định 30 giây. Chờ khóa được giải phóng nếu session vẫn tồn tại.
- Attempt cũ không tự reconnect để heartbeat hoặc ghi kết quả. Job recovery kết thúc với RUNNER_INTERRUPTED và giữ nguyên report. Retry gọi riêng và có ID mới.
- `uv run --directory apps/api --locked --no-sync python -m src.jobs` chạy tối đa một Job tổng hợp. Dùng cấu hình runtime local. Chưa có vòng lặp daemon, API Job hay xử lý Takeout.
- INT-05 qua 3 test với PostgreSQL test và cờ MMD_TEST_DB=1, MMD_TEST_RUNNER_COMMITS=1. Hai runner tranh khóa khi có một và hai Job pending. Kiểm tra đóng kết nối vật lý, chặn ghi từ attempt cũ, giữ Job có heartbeat mới, recovery Job quá hạn, retry và kết thúc giả lập. Lỗi handler chỉ ghi mã công khai.
- Đợt kiểm tra để lại 5 Job tổng hợp ở trạng thái cuối (3 completed, 2 failed). DataState dev/test vẫn 0/4. Job google_takeout fixture vẫn pending. Hồi quy đạt 32 ca, 4 ca opt-in commit được bỏ qua. Chưa chạy INT-08.

## Kết quả đợt 5.3

- INT-08 đạt trên Uvicorn thật qua localhost. API và runner chạy trên hai luồng trong harness, với hai kết nối DB riêng. Handler giả lập giữ advisory lock và vẫn ở trạng thái running khi ba endpoint trả HTTP 200. Một lượt đo từ HTTP client cho root/live/ready lần lượt 2.89/2.42/2.94 ms. Đây là phép đo smoke, chưa phải benchmark hay SLA.
- Audit đọc một snapshot PostgreSQL trong transaction REPEATABLE READ READ ONLY. Kiểm tra subtype bị thiếu, report/bộ đếm sai, heartbeat thiếu/quá hạn/sai thứ tự và có nhiều import running. Output chỉ chứa mã finding và Job ID. Audit không sửa trạng thái và bỏ qua payload lỗi legacy.
- Test audit kiểm tra cả DB sạch và các dị thường tổng hợp trong transaction rollback. Lệnh thực tế trên dev/test đều trả status ok với 0 finding. Dev/test DataState vẫn 0/4. Test hiện có 6 Job runner ở trạng thái cuối, 4 completed và 2 failed. INT-08 thêm đúng một Job tổng hợp completed.
- Ba ca 5.3 đạt. Hồi quy cuối với DB test và tắt các ca opt-in commit đạt 34 ca, bỏ qua 5 ca có commit. INT-04/05/08 và phần Job/report của INT-07 có bằng chứng sau ba đợt.
- Lệnh audit từ root: `uv run --directory apps/api --locked --no-sync python -m src.jobs.audit`. Mã thoát 0 khi sạch, 1 khi có finding, 2 khi audit không chạy được. Dùng role runtime theo cấu hình local.
- Đã dừng ở Task 5. Task 6 còn backup/restore và quy trình ngăn runner cũ publish sau restore. Task 7 còn regression tổng. Sau M1, cùng Nhân review luồng Job, transaction, lock và recovery dựa trên code thực tế.
