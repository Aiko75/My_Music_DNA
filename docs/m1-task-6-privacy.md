# Task 6.1 · Review local và thiết kế backup

**Cập nhật sau review** — Đã hạn chế ACL riêng .env và kiểm tra lại API cùng Prisma trong [đợt B](m1-int-06.md). Các phát hiện bên dưới mô tả thời điểm trước thay đổi.

**Kết luận** — Chỉ tiếp tục với dữ liệu giả lập. Chưa đủ điều kiện dùng dữ liệu thật. Đợt A không thay đổi ACL, cấu hình PostgreSQL hoặc quyền DB.

## Phát hiện theo mức ưu tiên

| Ưu tiên | Bằng chứng | Đề xuất |
|---|---|---|
| Cao | ACL .env kế thừa Modify cho Authenticated Users và ReadAndExecute cho BUILTIN Users. Đây là quyền được cấp, chưa có bằng chứng người khác đã đọc. | Xin duyệt hạn chế ACL riêng file cho chủ tài khoản, SYSTEM và Administrators. Kiểm tra quyền thay thế file qua thư mục cha, khả năng chạy API, Prisma và công cụ local. Dài hạn đưa secret ra ngoài repo, phân tách theo tiến trình. |
| Cao trước dữ liệu thật | PostgreSQL test trả lỗi ép kiểu chuỗi giả trong transaction chỉ đọc. Phần server.log mới có chính chuỗi đó dù log_statement=none và log_parameter_max_length_on_error=0. | Giới hạn người đọc, thời gian lưu và phạm vi log. Kiểm tra lại khi thiết kế chính sách log lỗi. Không dựa riêng vào ẩn tham số SQLAlchemy. Không sao chép log thô. |
| Trước dữ liệu thật | PostgreSQL chỉ nghe 127.0.0.1:5433. Không thấy listener API 3001 khi đo. TestClient đọc /docs với Host lạ được 200. Preflight thử bị từ chối và không thấy header cho phép origin lạ. Chưa có xác thực. | Giới hạn Host, Origin, kiểm soát docs và endpoint ghi. CORS không thay thế xác thực. |
| Đã giảm rủi ro | git check-ignore xác nhận .env, *.dump và *.backup. ACL thư mục MyMusicDNA, server.log và 3 tệp DPAPI không thấy Allow ngoài tài khoản hiện tại, SYSTEM và Administrators. | Kiểm lại ACL thực tế của thư mục và file backup sau khi được phép tạo. Git ignore không ngăn force-add. |

## Quyền hiệu lực

Đọc metadata qua runtime trên dev và test trong transaction read only. Kết quả giống nhau trên hai DB.

| Đối tượng | Quyền runtime |
|---|---|
| dev, test | CONNECT, không CREATE ở DB và schema public |
| replay, shadow | Không CONNECT. PUBLIC không được CONNECT ở cả bốn DB |
| 8 bảng Catalog | SELECT, INSERT, UPDATE, DELETE |
| jobs, import_jobs | SELECT, INSERT, UPDATE |
| data_state | SELECT, UPDATE riêng data_version và updated_at |
| _prisma_migrations | Không có quyền bảng |

Migrator sở hữu DB và các bảng đã xem. Cả hai role không có SUPERUSER, CREATEDB, CREATEROLE hoặc BYPASSRLS. Vì vậy cần thao tác quản trị riêng để tạo DB đích. Không cấp thêm quyền cho runtime. Kết quả giới hạn ở quyền đã kiểm tra, chưa diễn tập restore.

## Thiết kế single-user trước dữ liệu thật

Chốt một chủ máy. Đề xuất đăng nhập bằng bí mật riêng của ứng dụng, lưu bản kiểm chứng bằng thư viện băm mật khẩu, giới hạn thử sai. Không dùng mật khẩu DB cho đăng nhập. Backend cấp phiên ngẫu nhiên lưu phía server, hết hạn khi không hoạt động và có thời hạn tối đa. Đổi phiên sau đăng nhập, thu hồi khi logout hoặc đổi bí mật. Cookie HttpOnly, SameSite=Strict, Secure khi triển khai HTTPS. Ưu tiên frontend cùng origin. Kiểm Host, Origin và CSRF khi ghi. Giới hạn dữ liệu health công khai. Chờ duyệt phương thức đăng nhập, khôi phục quyền và HTTPS trước triển khai.

## Quy trình nháp 6.2

1. Dùng [quy trình đợt B](m1-task-6-plan.md) để duyệt nguồn, đích mới, ACL và cửa sổ dừng dịch vụ. Helper ops/restore_plan.py chỉ kiểm tên với danh sách được truyền vào. Phải kiểm tra cluster, OID, quyền và tên thực tế trước thao tác. Không mở rộng allowlist DB của API để test restore.
2. Sau phê duyệt, dùng migrator đọc snapshot test và pg_dump custom. Quản trị viên kiểm tra cluster, tạo DB đích và thiết lập quyền. Trong INT-06, postgres cũng chạy pg_restore để tái lập owner và ACL từ bản tự tạo đã xác minh. Không dùng quyền này cho archive bên ngoài hoặc nghiệp vụ. Không đưa mật khẩu vào dòng lệnh. Không ghi đè file đã có. Kiểm tra thư mục ngoài repo, không đồng bộ, không chuyển hướng qua junction. Lưu manifest và dump cùng ACL giới hạn.
3. Chỉ chấp nhận bản sao sau đối chiếu dữ liệu và kiểm chứng runner theo INT-06. Nếu lỗi, dừng và ghi mã bước, không in stderr thô. Giữ tài sản đến khi Nhân duyệt dọn. Cần mã hóa và retention riêng trước dữ liệu thật.

## Bằng chứng test

Chạy từ apps/api với python -m pytest -q -p no:cacheprovider, MMD_TEST_DB=1, MMD_TEST_COMMITS=0 và MMD_TEST_RUNNER_COMMITS=0. 48 đạt, 5 bỏ qua. Ba ca mới kiểm lỗi HTTP/SQL giả, CLI và trình duyệt. Tám ca kiểm tên restore không mở kết nối. Phép thử log server dùng riêng DB test và chỉ đọc phần log mới trong bộ nhớ. Chưa kiểm thử toàn bộ đường lỗi của Uvicorn hoặc xác nhận mọi log đều an toàn.
