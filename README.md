# My Music DNA — M1 Foundation

FastAPI là backend nghiệp vụ chính trên Windows. PostgreSQL và Prisma Migrate quản lý schema M1. Phát triển M1 đã khép lại trên dữ liệu giả lập. Xem [bàn giao HQ](docs/M1-HQ-HANDOFF.md), [hướng dẫn review code](docs/M1-UNDERSTANDING-REVIEW.md) và [checkpoint M1](docs/M1-CHECKPOINT.md).

## Thiết lập local

Từ thư mục gốc, dùng CPython 3.14 qua uv và Node cho công cụ Prisma.

~~~powershell
uv sync --project apps/api --locked
npm.cmd ci
npm.cmd run db:generate
npm.cmd run test:api
npm.cmd run dev:api
~~~

Cần bật PostgreSQL 18.7 trên 127.0.0.1:5433 và chuẩn bị .env local theo .env.example trước khi generate hoặc chạy API. API mặc định chỉ nghe trên 127.0.0.1:3001. Không commit .env, .venv hay Prisma Client sinh tự động.

## Backend

- apps/api/src/ là mã nguồn FastAPI. main.py tạo ứng dụng, quản lý vòng đời engine và kiểm tra kết nối khi khởi động.
- apps/api/src/config.py dùng Pydantic Settings, chỉ chấp nhận role runtime và database dev/test local.
- apps/api/src/database.py dùng SQLAlchemy sync và psycopg. Endpoint bình thường chạy trong thread pool của FastAPI. Kết nối được hoàn trả cho pool sau mỗi probe.
- apps/api/src/http.py giới hạn body ở 100 KiB, tạo request ID và chỉ log trường cho phép. Không log raw URL, query, body, token hoặc lỗi database.
- apps/api/src/catalog/ chứa DTO, truy vấn, route và service Work–Recording. manual_import/routes.py là adapter tạo Work/Recording. Các route nghiệp vụ có prefix /api/v1 và xem được ở /docs.
- apps/api/generated/prisma/ chứa Prisma Client sinh cho runner kiểm thử DB, nằm ngoài mã nguồn và được Git bỏ qua.
- GET /health/live báo tiến trình còn phản hồi. GET /health/ready thực hiện SELECT 1 và trả 503 khi DB không sẵn sàng hoặc đang có probe khác. SELECT 1 chỉ kiểm tra khả năng truy vấn cơ bản. GET / là endpoint smoke test.

## Database và kiểm thử

- database/prisma/schema.prisma mô tả 11 model. Migration 0001_m1_foundation chứa DDL và Custom SQL. Giữ nguyên migration đã áp dụng. Mọi thay đổi schema đi qua Prisma Migrate.
- prisma.config.ts dùng role migrator và shadow riêng. Backend đọc DATABASE_URL bằng role runtime. Áp dụng quyền runtime theo database qua database/preparation/m1-runtime-grants.sql khi thiết lập môi trường.
- npm run test:api chạy pytest. Task 3.7 đã kiểm thử thêm Uvicorn native, gồm ngắt và khôi phục đường TCP riêng tới DB test.
- Chạy `npm run test:api` với `MMD_TEST_DB=1` để bật tích hợp Task 4 trên music_dna_m1_test. Test API và mapping thông thường rollback. Chỉ bật thêm `MMD_TEST_COMMITS=1` khi muốn chạy INT-03, vì ca này để lại hai Work tổng hợp có tiền tố MMD INT03 và tăng version của DB test đúng hai lần.
- tests/m1-database-verification.ts dùng Prisma Client sinh từ schema, độc lập với runtime HTTP. Cách chạy fixture và kiểm chứng lại nằm trong [test plan](docs/m1-database-test-plan.md).

## Giới hạn Task 4

- Manual Import tạo Work hoặc Recording và gắn credit cho Artist có sẵn. Catalog đọc và sửa metadata. PATCH bỏ qua field không gửi, còn null xóa metadata tùy chọn và provenance tương ứng.
- Work dò ứng viên bằng title không phân biệt hoa thường. Recording dò title và version_label trong cùng Work. Xác nhận distinct tạo ID riêng. Vai trò tạo credit hiện dùng composer, lyricist, arranger cho Work và main_artist cho Recording.
- Ghi Catalog lấy khóa dòng data_state trước khi thao tác để bảo vệ quyết định identity và version. Khóa tuần tự hóa ghi trên môi trường M1. Metadata, provenance, credits, mapping và version cùng transaction.
- Resolve/unlink chỉ ở service. Resolve explicit có thể đổi unknown thành single_recording, từ chối collection/non_music và từ chối ghi đè mapping. Chưa có API xóa hoặc mapping công khai.

## Task 5 — Runner và integrity

- `uv run --directory apps/api --locked --no-sync python -m src.jobs` thử xử lý tối đa một Job tổng hợp. Runner chỉ nhận nguồn `m1_synthetic_runner`, dùng advisory lock cấp session và chưa đọc Takeout.
- `uv run --directory apps/api --locked --no-sync python -m src.jobs.audit` kiểm tra Job bằng transaction chỉ đọc. Mã thoát 0 khi sạch, 1 khi có finding và 2 nếu audit không chạy được. Báo cáo chỉ chứa mã lỗi và Job ID.
- `MMD_TEST_DB=1` bật các ca PostgreSQL test. Bật thêm `MMD_TEST_RUNNER_COMMITS=1` để chạy INT-05 và INT-08 có commit Job giả lập. Xem [kế hoạch Task 5](docs/m1-task-5-plan.md) để biết bằng chứng và giới hạn.

## Task 6 — Privacy, Reliability & Backup

Chỉ diễn tập trên dữ liệu giả lập. Xem [hướng dẫn vận hành](docs/m1-task-6-runbook.md), [bằng chứng INT-06](docs/m1-int-06.md) và [giới hạn privacy](docs/m1-task-6-privacy.md). Pytest kiểm tra quy tắc tên DB và privacy. INT-06 cần diễn tập riêng trên đích cô lập.
