# INT-06 · Bằng chứng kiểm chứng ngày 22/12/2026

**Đạt trong phạm vi M1 trên Windows local, PostgreSQL 18.7, dữ liệu giả lập.** Đây là diễn tập có người vận hành. Chưa có cơ chế tự động ngăn mọi tiến trình bỏ qua quy trình.

## Trước backup

- Tắt kế thừa ACL riêng .env, chỉ giữ tài khoản hiện tại, SYSTEM và Administrators. Hash nội dung không đổi. Prisma validate exit 0, TestClient gọi readiness được 200 rồi đóng. Thư mục cha vẫn có quyền Modify rộng. Không coi đây là giải pháp cuối cho secret thật.
- Không có API hoặc runner dự án đang chạy theo kiểm tra tiến trình, listener 3001, session nghiệp vụ và advisory lock. Kiểm tra lại trước restore. Không có dịch vụ cần dừng hay khởi động lại. Không diễn tập tắt một API đang phục vụ.
- Xác minh cluster dự án và DB nguồn music_dna_m1_test. Khi gặp tiêu đề khác fixture ban đầu đã dừng và đối chiếu hàm changeCatalog trong tests/m1-database-verification.ts. Xác nhận dữ liệu cập nhật từ test, hai Work INT-03, 12 Job runner tổng hợp và hai Job google_takeout từ fixture, không có file import đính kèm.

## Biên bản dọn sau commit 195daa1

Sau review Spectator và xử lý phát hiện, đã dọn theo phê duyệt của Nhân. Đã đối chiếu checksum, OID, owner, session, schema và hai Job phát sinh trước khi xóa DB phục hồi, không dùng FORCE. Sau đó xác nhận DB đích không còn và toàn bộ 58 dòng nguồn vẫn khớp, Data Version 4. Đã kiểm tra lại đường dẫn, ACL, checksum rồi xóa hai file và thư mục lần chạy trống. Đã xác nhận thư mục không còn. Bảng dưới mô tả trạng thái trước khi dọn.

| Tài sản | Trạng thái |
|---|---|
| %LOCALAPPDATA%\MyMusicDNA\Backups\int06_20261222_01 | test.dump custom 45.407 byte và manifest.json chứa SHA-256, số dòng, digest từng bảng và schema. Đã kiểm ACL thư mục và file. Chưa mã hóa. |
| music_dna_m1_restore_20261222_01 | OID 26416 của lần thử này. Có 58 dòng gốc và 2 cặp Job/ImportJob thử trên đích. Cả hai Job thử đều failed với RUNNER_INTERRUPTED theo kịch bản. |

## Đối chiếu

Lần chạy `int06_20261222_01`, OID nguồn 24579, đích 26416. SHA-256 của test.dump là `a6ddc2c0017b4a456c59136a4a0fc1b8c7223f53236627d16c4927d497976d1e`. Đã xác minh lại với manifest trước khi dọn. Không dùng các OID này cho lần chạy mới.

1. Migrator export snapshot từ transaction repeatable read, read only. pg_dump -Fc dùng cùng snapshot với manifest. Kiểm checksum và danh mục 12 TABLE DATA. Không có sequence ứng dụng. Không xuất bản ghi thô.
2. Tạo DB mới từ template0, ICU und, UTF8, LC_COLLATE và LC_CTYPE C. Tắt kết nối khi thiết lập owner migrator, thu hồi PUBLIC và cấp CONNECT cho runtime. Kiểm tra OID khác nguồn và đích trống. pg_restore dùng single transaction, exit on error, giữ owner và ACL. Không chạy migration hay tắt trigger bằng tay.
3. Trước phép thử ghi, 12 bảng với 58 dòng khớp digest SHA-256 trên toàn bộ dòng JSONB đã sắp xếp, giờ UTC. Data Version 4. Lịch sử Prisma khớp, một migration 0001_m1_foundation có checksum khớp file. Schema dump chuẩn hóa khớp, gồm hàm và index. Đối chiếu 116 constraint, 7 trigger người dùng đều bật, owner và ACL của DB, schema public và 33 đối tượng pg_class. Trigger được kiểm tra sau restore, không giả định đã thực thi trên từng dòng COPY.
4. Runtime bị từ chối đọc lịch sử Prisma, DELETE Job và sửa khóa data_state. UPDATE data_version hợp lệ. Insert Job thiếu ImportJob ban đầu được chấp nhận, khi ép kiểm tra deferred constraint thì bị từ chối với 23514. Rollback toàn bộ phép thử này.

## Runner trên chính đích đã khôi phục

- Lượt một dừng sau heartbeat vì bộ quan sát dùng runtime để đọc cả lịch sử Prisma (42501). Không nâng quyền. Khi hết hạn, lease mới recovery đúng một Job. Đối chiếu lại 58 dòng ban đầu và audit sạch. Nhân duyệt thêm một Job cho lượt hai.
- Lượt hai dùng migrator chỉ đọc cho quan sát, runtime cho thao tác Job. Harness local lấy advisory lock thật rồi dùng RunnerLease trên kết nối riêng với NullPool. Không nới allowlist dev/test của ứng dụng. Sau claim và heartbeat, giữ kết quả chưa publish, invalidate kết nối. Xác minh PID backend và advisory lock biến mất trước khi gọi lại heartbeat và finish trên cùng lease cũ. Cả hai báo RunnerConnectionLost. Digest toàn bộ dữ liệu không đổi và Job vẫn running.
- Lease mới chưa recovery hoặc claim khi heartbeat còn hạn. Đợi 31 giây thật với ngưỡng 30 giây. Recovery đúng một lần, lần sau không còn Job cần recovery. Report giữ nguyên. Audit sạch. Đối chiếu cuối xác nhận nguồn không đổi, đích chỉ thêm hai cặp Job/ImportJob và Data Version vẫn 4.
- Bằng chứng gồm kiểm tra không còn writer trước restore và phép thử mất session trên đích sau restore. Không mô phỏng tiến trình cố tình mở phiên mới. Chưa thêm fencing token. Xem lại ở M3. Task 7 cần chạy lại với tên và OID mới, dùng migrator cho manifest ngay từ đầu. Harness lần này chạy trực tiếp tại máy, chưa đóng gói thành lệnh tự động.
