# My Music DNA · Bàn giao M1 cho Chat 03 và HQ

**22/12/2026 · Project Owner Nhân · Task 7 hoàn tất kiểm chứng kỹ thuật.** Đề nghị HQ nghiệm thu M1 trong phạm vi foundation chạy local với dữ liệu giả lập. Phát triển M1 dừng tại đây. Quyết định nghiệm thu và mở milestone tiếp theo thuộc HQ và Project Owner.

## Những gì đã bàn giao

| Mốc local | Kết quả |
|---|---|
| a499161, 34ebca2 | Môi trường Windows, monorepo, 11 model nghiệp vụ, PostgreSQL, ràng buộc SQL, phân quyền và Prisma Migrate. |
| f8374ec, 43dedea | Mốc Express để đối chiếu, sau đó chuyển sang FastAPI. Backend nghiệp vụ duy nhất dùng Pydantic, SQLAlchemy sync và psycopg. Có API Work–Recording, nhập thủ công và quản lý nguồn metadata. |
| af1516d, c5f1254 | Service Job, runner chạy từng lượt, khóa session, recovery và audit. Đã xử lý retry đồng thời, heartbeat bất thường và ký tự NUL. |
| 195daa1, 4699fe5 | Review privacy, quy trình backup/restore và kiểm chứng lần đầu. Đã xử lý phát hiện của Spectator về Task 6. |

Task 7 kiểm tra mã tại `4699fe5`. Thay đổi bàn giao chỉ gồm tài liệu. Không thay đổi schema, migration, quyền cấp cluster hoặc mã nghiệp vụ.

## Ma trận nghiệm thu kỹ thuật

Windows local, Node 24.24.0, PostgreSQL 18.7. Prisma validate và chế độ chỉ đọc `--verify-existing` đạt. Catalog test và replay khớp về cấu trúc, quan hệ Work–Recording qua Prisma đọc đúng. **54 pytest đạt, 0 bỏ qua** trong 4,93 giây. INT-06 chạy riêng ngoài pytest. DB-01–28 đã đạt trong Task 2.6, không chạy lại bộ khởi tạo dữ liệu trên DB đang dùng.

| ID | Bằng chứng Task 7 | Kết quả |
|---|---|---|
| INT-01 | Tạo, đọc Work và Recording, kiểm tra quan hệ, xử lý trùng và từ chối DTO/NUL sai qua HTTP. | Đạt |
| INT-02 | PATCH thay metadata và evidence, bỏ qua thay đổi rỗng, rollback khi lỗi. | Đạt |
| INT-03 | Hai kết nối tạo hai Work khác nhau. Số Work từ 5 lên 7, Data Version từ 4 lên 6. | Đạt |
| INT-04 | Vòng đời Job, report và retry giữ nguyên phiên bản Catalog. | Đạt |
| INT-05 | Tranh khóa, mất kết nối vật lý, từ chối ghi muộn, recovery và hai lời gọi retry cùng nhận một Job con. | Đạt |
| INT-06 | Backup và restore mới, đối chiếu dữ liệu, schema, quyền và mô phỏng gián đoạn trên cùng DB đích. | Đạt |
| INT-07 | Kiểm tra dữ liệu riêng tư trong lỗi và log ứng dụng, nguồn không hỗ trợ, report không hợp lệ và bất biến sau kết thúc. | Đạt trong phạm vi ứng dụng |
| INT-08 | Khi Job còn running, HTTP 200 cho /, /health/live, /health/ready lần lượt sau 2,57 / 1,97 / 2,60 ms. Một lần đo localhost, chưa có SLA. | Đạt |

## Biên bản INT-06 lần Task 7

- Mã lần chạy `int06_t7_20261222_02`. Không phát hiện API/runner đang chạy, phiên nghiệp vụ hay khóa cũ. Đã kiểm đúng PID, DB, role và backend_start của phiên export snapshot. Không diễn tập tắt một API đang phục vụ.
- Nguồn `music_dna_m1_test` OID 24579. Đích mới `music_dna_m1_restore_t7_20261222_02` OID 26789. Archive custom 46.028 byte, SHA-256 `53046c13c1f2aaa7409bd48d63e80fa038cdd52f20e18d93b4a70a93da8e622a`.
- Khớp 74 dòng trên 12 bảng gồm lịch sử Prisma, Data Version 6, schema, 116 constraint, 7 trigger, owner và ACL. Runtime bị từ chối 3 thao tác, được phép cập nhật version trong transaction rollback. Trigger deferred chặn Job thiếu ImportJob. Audit sạch.
- Đã kết thúc transaction lấy khóa trước khi dùng RunnerLease. Phiên độc lập thấy Job running, heartbeat và report trước ngắt. Sau ngắt, backend và khóa cũ biến mất. Heartbeat và finish cùng bị từ chối, digest không đổi. Phiên mới chờ heartbeat hết hạn, recovery đúng một lần sau 31 giây, giữ report. Chỉ phát sinh một cặp Job/ImportJob trên đích.
- Đã xóa đúng DB phục hồi, archive, manifest và thư mục trống của lần này theo phê duyệt. Nguồn khớp manifest sau dọn. DB test giữ thêm 2 Work và 6 Job giả lập từ pytest, tổng 7 Work và 20 Job. Dev version 0, replay version 0. Không còn bản backup Task 7 để khôi phục.

## Cách kiểm chứng lại

1. Dùng [thiết lập local](../README.md) và đối chiếu [test plan](m1-database-test-plan.md). Cần fixture đúng nguồn, migration và runtime grants, DB replay tương ứng, không có writer cạnh tranh hoặc Job giả lập dở. Ghi version và số dòng ban đầu. Nếu dựng lại từ đầu, dùng quy trình DB-01–28 trên môi trường mới được duyệt. Không chạy chế độ nạp fixture lên DB hiện hành.
2. Từ thư mục gốc, sau khi được phép ghi dữ liệu giả lập, chạy các lệnh sau trong một phiên PowerShell riêng rồi đóng phiên để tránh giữ cờ ghi.

~~~powershell
npm.cmd run db:validate
$env:MMD_TEST_DB = '1'
$env:MMD_TEST_COMMITS = '1'
$env:MMD_TEST_RUNNER_COMMITS = '1'
npm.cmd run test:api -- -p no:cacheprovider
~~~

3. Kiểm delta version +2 và Job terminal. Dùng `node tests/m1-database-verification.ts --verify-existing` trong tiến trình có ba biến kết nối theo test plan. Không in URL. Dùng [runbook](m1-task-6-runbook.md) để chạy INT-06 riêng với mã mới. Số dòng tuyệt đối phụ thuộc các lần chạy trước. Không tái sử dụng OID hay checksum cũ.

## Quyết định đề nghị HQ

1. Xác nhận phạm vi M1 đã đạt trên dữ liệu giả lập. Chưa có importer thật, frontend hoàn chỉnh, phân tích hoặc deployment. Không có thay đổi baseline đang chờ giải quyết cho M1.
2. Giữ điều kiện trước dữ liệu thật theo [review privacy](m1-task-6-privacy.md). Cần xác thực single-user, Host/Origin/CSRF, quản lý secret và quyền thư mục cha, chính sách log PostgreSQL, mã hóa, kiểm soát truy cập và retention. Lỗi ép kiểu có thể ghi giá trị vào log DB dù API đã lọc.
3. Runner safety phụ thuộc quy trình dừng writer. Không có fencing token chống tiến trình tự kết nối lại. Đánh giá lại tại M3. Tính duy nhất retry phụ thuộc service. INT-06 hiện cần người vận hành, chưa đóng gói thành một lệnh.

Nhân có thể dùng [M1 Understanding Review](M1-UNDERSTANDING-REVIEW.md) để tự kiểm tra luồng và khả năng debug trước khi chuyển milestone.
