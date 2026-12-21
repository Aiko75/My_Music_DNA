# My Music DNA — Express + Prisma starter (Task 3.5)

**Task 2.6 đang thực hiện.** Prisma đã xác nhận schema hợp lệ. Chưa tạo hay áp dụng migration, chưa kiểm thử ràng buộc trên PostgreSQL. API vẫn là bản nháp.

Đọc `AGENTS.md` và [checkpoint M1](docs/M1-CHECKPOINT.md) để biết điểm dừng và cách bật PostgreSQL.

## Cấu trúc

- apps/api/src/app.ts: tạo Express Application; JSON parser giới hạn 100kb, GET / smoke test, 404 và error handler.
- apps/api/src/shared/validate-input.ts: runtime validation bằng Zod; shared/app-error.ts: mã lỗi và thông báo công khai.
- apps/api/tests/foundation.test.ts: 12 test độc lập với DB, chưa chạy.
- apps/api/src/shared/logger.ts, middleware/request-logger.ts: JSON log mức debug/info/warn/error, request ID do server tạo và route template. Không log raw URL, query, body, headers, credential hay raw error.
- apps/api/src/health/routes.ts: /health/live và /health/ready (SELECT 1 qua Prisma khi chạy server; nếu thiếu/không kết nối DB trả 503).
- apps/api/src/server.ts: đọc cấu hình, thử kết nối DB, mở HTTP Server local, đóng HTTP/DB khi dừng.
- apps/api/src/config/env.ts: nạp .env từ thư mục root và validate cấu hình lúc startup.
- apps/api/src/database/client.ts: khởi tạo Prisma 7 với adapter-pg một lần cho API process.
- prisma.config.ts: cấu hình CLI migration, tách connection URL migration và runtime.
- database/prisma/schema.prisma: 11 model M1 từ Task 2.3; chỉ bổ sung tùy chọn ESM/đuôi import cho tsx.
- database/preparation/m1-constraints.sql: SQL nháp Task 2.4. **Không phải migration đã áp dụng.**
- tests/fixtures/m1-fixtures.sql, docs/m1-database-test-plan.md: dữ liệu và test plan Task 2.5, chưa chạy.

## Môi trường Windows đã kiểm chứng

1. Tại thư mục gốc, kiểm tra `node -v` và `npm.cmd -v`. Phiên bản đã thử là Node 24.24.0 x64 và npm 11.21.3. NVM for Windows dùng chung phiên bản đang chọn giữa các dự án.
2. Khi cần cài lại, chạy `npm.cmd ci` từ root. Lệnh này thay thế node_modules theo package-lock.json. Dùng `npm.cmd ls --depth=0 --workspaces --include-workspace-root` để xem các gói. Giữ override Effect 3.22.1 cho @prisma/config 7.10.1 và rà soát lại khi nâng Prisma.

PostgreSQL 18.7 chỉ nghe tại 127.0.0.1:5433, khởi động thủ công. pgAdmin 4 Desktop 9.20 dùng hồ sơ quản trị riêng của tài khoản Windows.

## Các bước tiếp theo khi từng task được duyệt

Các bước 3–7 dưới đây là tài liệu tham khảo. Theo thứ tự trong checkpoint, hoàn thành kiểm chứng database ở Task 2.6 trước khi chạy kiểm thử API ở Task 3.6.

3. Chuẩn bị DB phát triển cô lập và hai role: migration (quản lý schema, đủ quyền shadow DB theo cấu hình Prisma); runtime (quyền tối thiểu cho API, không DDL/TRUNCATE/disable triggers). Khi cấp quyền, không cấp runtime role quyền sở hữu schema; dùng dữ liệu giả lập cho đến khi xác thực/bảo vệ phù hợp. Chưa có script phân quyền chính thức, xác minh ở Task 6. Nếu cần shadow database riêng, cấu hình đường dẫn kết nối sau khi kiểm tra môi trường. Không dùng credential superuser cho server.
4. Copy .env.example thành .env, thay placeholder bằng thông tin DB local thật. Root CLI dùng MIGRATION_DATABASE_URL; API dùng DATABASE_URL. Không commit .env, không log secret và không mở DB/API ra mạng.

```powershell
Copy-Item .env.example .env
npm run db:validate
npm run db:migrate:prepare
```

5. Review file migration.sql được sinh trong database/prisma/migrations. Bổ sung nội dung Custom SQL trong database/preparation/m1-constraints.sql vào migration chưa áp dụng sau khi phần CREATE TABLE đã xuất hiện. Không chạy patch hai lần. Kiểm tra lại constraint, trigger, cách tạo singleton và quyền. Sau đó:

```powershell
npm run db:migrate
npm run db:generate
npm run typecheck
npm run test:api
npm run dev:api
```

6. Ở cửa sổ PowerShell khác, gọi `Invoke-RestMethod -Uri http://127.0.0.1:3001/` (hoặc port đã đổi). HTTP 200 và JSON service=my-music-dna-api, status=ok. Startup chạy SELECT 1 qua runtime URL trước khi listen. Dừng bằng Ctrl+C và kiểm tra process DB/HTTP đóng. Thử lỗi DATABASE_URL, API_PORT, DB không hoạt động, runtime credentials sai, port trùng; kỳ vọng lỗi an toàn và không mở server khi DB/config lỗi.

7. Chạy các ca Task 2.6 trên database riêng music_dna_m1_test (không phải dev DB). Đặt migration/runtime URL phù hợp và không trộn DB. Thực hiện theo docs/m1-database-test-plan.md. Không dùng lịch sử nghe nhạc cá nhân tại bước này.

## Quyết định và giới hạn kỹ thuật

- Root .env dùng chung cho các tiến trình local song migration URL và runtime URL tách biệt.
- Runtime connection timeout 5 giây là giá trị khởi tạo thử nghiệm, không phải SLA.
- Prisma client sinh TypeScript ESM; dùng importFileExtension=ts và allowImportingTsExtensions trong chế độ noEmit/tsx. Build sản xuất phải được thiết kế lại/kiểm chứng khi cần.
- SELECT 1 chỉ chứng minh truy vấn DB cơ bản, không chứng minh migration/schema đúng hoặc DB readiness liên tục.
- Một Prisma Client mỗi API process; khi có Job Runner riêng cần quản lý pool và tổng kết nối cụ thể.
- Basic shutdown chưa xử lý giới hạn thời gian drain, active Job, fencing hoặc recovery; các phần đó sẽ được làm đúng gate tại M1.
- Đã chuẩn bị JSON parser và validation helper. Chưa có request-level DB access cho nghiệp vụ, business CRUD, endpoint validation contract chính thức, CORS, auth hoặc Job Runner.
- Error body nháp: { error: { code, message } }, dùng allowlist thông báo công khai; không echo raw body/error/secret. Request ID bổ sung trong error.requestId và X-Request-Id. Logger ghi thông tin đã chọn, không ghi raw error.
- Zod 4 và kích thước JSON 100kb là đề xuất cần xác minh. Giới hạn này không áp dụng thay cho chiến lược upload file Takeout sau này.
- Khi có dependencies có thể chạy npm run test:api ngay cả khi PostgreSQL chưa chạy; tests không import server.ts hay generated Prisma Client. Typecheck toàn bộ project vẫn cần generate Prisma client trước.

## Logging & health (Task 3.5)

- LOG_LEVEL=info mặc định; có thể đặt debug, info, warn, error. JSON log một dòng/sự kiện, timestamp UTC, mức, event, request ID, status, duration và route template nếu phù hợp. Không lưu raw request/URL, query, secret, dữ liệu nghe, raw DB error hoặc stack. Chưa tích hợp hệ thống lưu/log rotation; Job ID và Job report tách biệt sẽ bổ sung khi triển khai Runner.
- Request ID mới sinh tại server; header X-Request-Id để nối phản hồi và log. Error JSON thêm error.requestId khi có. Không sử dụng ID này như xác thực.
- GET http://127.0.0.1:3001/health/live: HTTP 200 nếu Express phản hồi được. Không truy vấn DB.
- GET http://127.0.0.1:3001/health/ready: HTTP 200 nếu SELECT 1 hoàn thành; HTTP 503 nếu DB không khả dụng hoặc check quá 2 giây. Timeout là đề xuất; không coi là SLA. Check chia sẻ một query đang chạy, timeout chỉ giới hạn thời gian phản hồi, không hủy query bên DB.
- Nếu DB sai lúc startup, API fail fast như Task 3.3, nên cả hai URL chưa phục vụ; nếu DB mất sau khi startup, live vẫn có thể 200 và ready trả 503.
- Readiness hiện tại chỉ kiểm tra HTTP + DB cơ bản, không chứng minh migration, auth, Job Runner, tích hợp hoàn chỉnh. Nâng cấp khi cần. Không dùng Kubernetes ở M1.
- npm run test:api: 12 test tự động đã soạn, chưa thực thi với dependencies thật. Test readiness dùng hàm DB giả lập, không chứng minh PostgreSQL thật sẵn sàng.
- Task 3.6 trên Windows: chạy typecheck/test, startup, GET root/live/ready, thử DB mất kết nối sau startup, xác nhận log không lộ secret, request ID trùng với error response, dừng server; ghi kết quả.

Kiểm chứng ở Tablet Mode: đã chạy thử trực tiếp các hàm thuần logger và readiness trên Node 24 với DB giả lập (lọc level/trường, ready/unavailable, timeout và chia sẻ pending query) — đạt. Chưa chạy 12 test suite Express, chưa typecheck toàn bộ, chưa truy vấn DB thật.
