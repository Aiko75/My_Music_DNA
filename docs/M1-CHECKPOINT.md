# M1 — Bàn giao Tablet → Laptop / Codex Local
**Ngày:** 22/12/2026
**Trạng thái:** M0 Accepted. Đã khép lại phát triển M1. Task 7 đạt kiểm chứng kỹ thuật, chờ HQ nghiệm thu. Chưa mở M2.
**Owner:** Nhân. Chat 03 Backend Development điều phối kỹ thuật; HQ nghiệm thu milestone.
**Nền tảng:** Codex Local là coding agent chính; Antigravity tùy chọn. Một repository.

## 1. Checkpoint hiện tại
| Task | Preparation | Implementation/Verification |
|---|---|---|
| 1 Project Setup & Monorepo | Complete | 1.1–1.7 Verified. Đã hoàn thành Local Setup |
| 2.1–2.5 Database Foundation | Complete | 11 model, SQL ràng buộc, fixture và 36 kịch bản |
| 2.6 Database Verification | Verified | Migration dev/test/replay, generate và 28/28 DB tests đạt tại Task 2.6 |
| 3.1–3.5 Express Foundation | Complete | App, config, logger, error handler và health routes đã được kiểm tra ở Task 3.6 |
| 3.6 Backend Verification | Verified | Typecheck, 12/12 test và smoke test PostgreSQL local đạt |
| 3.7 Backend Transition | Verified | 11 test FastAPI, smoke Uvicorn Windows và runner Prisma chỉ đọc đạt |
| 4 Core Business Logic & API | Verified | Work–Recording lifecycle và INT-01/02/03/07 phần Catalog đạt |
| 5 Integrity & Job Runner | Verified | INT-04/05/08 và phần Job/report của INT-07 đạt |
| 6 Privacy, Reliability & Backup | [Kế hoạch](m1-task-6-plan.md) | [6.1](m1-task-6-privacy.md), [INT-06 đạt](m1-int-06.md), [6.5](m1-task-6-runbook.md) hoàn thành |
| 7 Integration & HQ Handoff | Verified | [Bàn giao HQ](M1-HQ-HANDOFF.md) và [Understanding Review](M1-UNDERSTANDING-REVIEW.md) |

Đã có dependencies, lockfile, Prisma Client sinh từ schema và .env local được Git ignore.

### Task 7 — Điểm dừng M1

- 54 pytest đạt, 0 bỏ qua. INT-01–08 đạt gồm INT-03 và INT-06 diễn tập riêng. Prisma validate và kiểm tra chỉ đọc test/replay đạt. Đã chạy thử 4 ca trong hướng dẫn tự review.
- Dev version 0, replay version 0, test version 6 với 7 Work và 20 Job. Đã dọn riêng bản phục hồi và backup Task 7. Không dùng dữ liệu thật. Chat 03 tổng hợp bàn giao HQ. Chờ Nhân thực hiện Understanding Review và HQ quyết định nghiệm thu.

Các mục sau ghi lịch sử từng đợt. Quyết định chờ duyệt cũ đã được thay thế bằng điểm dừng trên.

### Laptop — Task 6.5 sau review

- Spectator review chỉ đọc, đánh giá đạt có điều kiện. Đã sửa trình tự kiểm tra phiên export snapshot, ranh giới transaction của lease, bổ sung đặc tả assertion, phạm vi quyền restore, checksum và tách test Host/CORS. Kiểm tra session thật cho kết quả đúng cả ba trường hợp. Pytest PostgreSQL đạt 49, bỏ qua 5 ca opt-in. Đã đối chiếu lại manifest và hai Job phát sinh. Không chạy lại toàn bộ restore trong 6.5.
- Đã dọn riêng tài sản INT-06 sau commit 195daa1 theo phê duyệt của Nhân. Nguồn vẫn khớp manifest, Data Version 4. Xem [biên bản](m1-int-06.md). Không dùng dữ liệu thật, không tự mở Task 7.

### Laptop — Task 6 đợt B

- ACL riêng .env đã hạn chế. Prisma validate và API ready đạt. Giữ nguyên quyền thư mục cha. Chỉ dùng dữ liệu giả lập.
- Đã sao lưu test và restore sang music_dna_m1_restore_20261222_01. Đối chiếu 58 dòng, 12 bảng, version 4, schema và quyền đạt. Hai Job thử trên đích đã kết thúc, audit sạch. Xem [bằng chứng, sự cố và tài sản còn giữ](m1-int-06.md).
- Không xóa tài sản nếu chưa được Nhân duyệt. Đợt C hoàn thiện runbook và review. Task 7 chạy lại toàn bộ INT-01–08 bao gồm INT-03, sau đó chuẩn bị Understanding Review.

### Laptop — Task 6 đợt A

- Commit local c5f1254 tách sửa lỗi Task 4–5. Chưa push. Đã bổ sung Git ignore, test privacy, helper kiểm tra tên DB và test giả lập. Hồi quy 48 đạt, 5 bỏ qua khi tắt ghi dữ liệu lâu dài.
- Quyền DB dev/test khớp. ACL .env rộng, log lỗi PostgreSQL chứa giá trị thử, Host lạ đọc được docs qua TestClient. Xem báo cáo 6.1 trước khi xử lý. Chưa đổi ACL, cấu hình máy, schema hoặc migration. Chưa tạo backup hay DB. Chờ duyệt riêng trước đợt B.

### Laptop — Chuẩn bị Task 6

- Chat 03 duyệt quy trình dừng và xác minh runner trong M1, chỉ backup dữ liệu giả lập local có ACL hạn chế. Cần Nhân duyệt riêng trước tạo, restore hoặc xóa DB và backup.
- Đã rà diff sau Task 5, xác minh công cụ PostgreSQL 18.7 và pg_isready. Chưa chạy lại test, chưa thay đổi DB hay backup. Bước tiếp theo là review privacy và thiết kế quy trình theo [kế hoạch](m1-task-6-plan.md).
- Task 7 chạy lại INT-01–08 gồm INT-03. Sau đó bàn giao danh sách code và tình huống debugging cho M1 Understanding Review.

### Laptop — Fix sau review Task 5

- Tái hiện có test cho retry lặp, Catalog NUL trả 503 và heartbeat tương lai chặn queue. Retry giờ trả cùng Job con dưới khóa dòng cha. Hai kết nối retry đồng thời đã tạo đúng một bản ghi con. Không dọn hoặc gộp Job cũ.
- Catalog chặn NUL trong title, description, version_label và q trước truy vấn. API trả 400 INVALID_INPUT. Whitespace-only vẫn bị từ chối.
- Recovery dưới advisory lock đánh dấu failed cho Job tổng hợp có heartbeat bất thường và started_at hợp lệ, giữ report. Job running chưa thể recovery có log runner.queue_blocked và Job ID. Migration và schema giữ nguyên.
- Hồi quy trên PostgreSQL test với INT-05/08 opt-in đạt 41 ca, bỏ qua INT-03. Các ca runner có commit để lại Job tổng hợp terminal trên DB test. Chưa mở Task 6, commit hoặc push.

### Laptop — Task 5.3 Final Checkpoint

- Đã thêm audit Job chỉ đọc tại `apps/api/src/jobs/audit.py` và INT-08/audit tests tại `apps/api/tests/test_job_integrity.py`. Một lần đo HTTP localhost khi Job còn running cho root/live/ready đều 200, lần lượt 2.89/2.42/2.94 ms.
- Ba ca 5.3 đạt. Hồi quy cuối: 34 pass, 5 skip do tắt ca commit. Audit CLI dev/test đều 0 finding. DataState dev/test vẫn 0/4. INT-08 để lại một Job tổng hợp completed, nâng tổng số Job tổng hợp test lên 6 terminal. Không sửa schema, migration, quyền DB hay dữ liệu dev.
- Dừng tại đây theo yêu cầu. Khi Nhân mở Task 6, review kế hoạch backup/restore và cách ngăn runner cũ ghi sau restore trước khi chạy thử trên DB cô lập. Task 7 còn regression và Milestone Understanding Review sau M1. Chưa commit/push.

### Laptop — Task 5.2 Verified

- Đã thêm runner one-shot. Advisory lock cấp session trên kết nối NullPool riêng giữ quyền xử lý một Job import nặng. Claim, heartbeat, finish và recovery có transaction ngắn. Attempt mất kết nối bị từ chối trước khi ghi qua kết nối khác. Chưa tự động retry.
- INT-05 đạt 3/3 ca trên PostgreSQL test. Kiểm tra hai kết nối runner, mất kết nối vật lý, từ chối kết quả đến muộn, heartbeat mới/quá hạn, retry ID mới và lọc lỗi handler. Đã dùng timestamp fixture có chủ đích để mô phỏng quá hạn, không cần chờ 30 giây trong test.
- Test commit 5 Job tổng hợp ở trạng thái cuối, không reset hoặc drop. Catalog version dev/test giữ 0/4. Job google_takeout fixture vẫn pending. Hồi quy 32 pass, 4 skip theo cờ opt-in. Migration và quyền DB giữ nguyên.
- Mốc review: `apps/api/src/jobs/runner.py` và `apps/api/tests/test_job_runner.py`. Đợt 5.3 sẽ chạy INT-08 và integrity audit chỉ đọc. Chưa commit/push hoặc mở API Job.

### Laptop — Task 5.1 Verified

- Nhân đã duyệt [phương án Task 5](m1-task-5-plan.md). Đợt này chỉ thêm service nội bộ và DTO cho Job giả lập. Không mở API hoặc chạy tiến trình runner.
- Pytest với PostgreSQL test bằng runtime role đạt 32 ca, bỏ qua INT-03 có commit. Các ca mới xác minh lifecycle/retry, khóa sửa report cuối tại service, rollback, DTO an toàn và DataState giữ nguyên. Test buộc kiểm tra constraint deferred bên trong transaction thử nghiệm rồi rollback, không để lại Job.
- Review `apps/api/src/jobs/service.py`, `schemas.py` và `apps/api/tests/test_job_lifecycle.py`. Bước 5.2 sẽ dùng advisory lock cấp session và test với hai kết nối độc lập. Chưa chạy INT-05 hoặc INT-08. Không sửa migration, schema, quyền DB, commit hoặc push.

### Laptop — Task 5 Preparation

- Nhân đã review Task 4 và bố cục backend trong apps/api/src. Đã rà constraint Job/ImportJob, quyền runtime và INT-04/05/08 cùng phần Job của INT-07. PostgreSQL local báo accepting connections.
- [Phương án Task 5](m1-task-5-plan.md) đề xuất runner riêng, advisory lock cấp session và handler fixture, chưa có importer thật. Hai Job fixture hiện có dùng nguồn google_takeout. Runner cần bộ lọc dành riêng cho Job tổng hợp của Task 5.
- Nhân đã duyệt cơ chế lock/recovery và dùng service nội bộ. Bằng chứng gần nhất ở mục 5.1 Verified.

### Laptop — Task 4 Verified

- Sau review của Nhân, đổi tên package FastAPI thành `apps/api/src/`, dọn thư mục trống từ Express, tách Prisma Client sinh tự động sang `apps/api/generated/prisma/`. Chỉ đổi đường dẫn output của Prisma, không sửa model hay migration. Lệnh dev, imports của test và README đã theo vị trí mới.
- Review cấu trúc: generate đạt, pytest trên PostgreSQL test đạt 18 ca, bỏ qua INT-03 có commit để giữ dữ liệu test. Runner `--verify-existing` chỉ đọc đạt. Nhân đã đọc package FastAPI và nắm luồng chung, chưa tự đánh giá là hiểu hết chi tiết.

- Phạm vi theo bàn giao Chat 03. 8 route Work–Recording dưới /api/v1. Manual adapter gọi Catalog Service. Pydantic DTO, phân trang ổn định, tìm title theo chuỗi literal. PATCH phân biệt field vắng và null. Có xác nhận distinct, sử dụng Artist có sẵn và không hỗ trợ merge/reparent/delete.
- Những quy tắc triển khai trong phạm vi M1: ứng viên Work theo title, Recording theo title + version_label trong cùng Work, không phân biệt hoa thường. Role tạo credit giới hạn theo fixture và test plan. Review auto-resolve chỉ áp dụng cho trạng thái khởi tạo của luồng manual, kèm evidence manual, không có lịch review, và không có Recording trước đó.
- Quyền runtime hiện có đủ cho transaction. Khóa singleton data_state trước ghi để tuần tự hóa các mutation Catalog M1. Tăng version bằng SQL đúng một lần nếu có thay đổi. Tạo/thay metadata ghi current provenance manual/unverified, xóa metadata thì xóa evidence. Resolve/unlink dùng evidence mapping của provider_contents. Không đổi DB-50/R-04 Provisional hoặc migration.
- `MMD_TEST_DB=1 MMD_TEST_COMMITS=1` với pytest đạt 19/19 trên Windows. INT-01, INT-02, INT-03 và phần Catalog của INT-07 có bằng chứng. INT-03 commit hai Work tổng hợp riêng trên test DB, các ca khác rollback. Runner chỉ đọc chấp nhận version test từ 2 trở lên sau các lần tăng tổng hợp. DB dev và replay không bị thay đổi. Readiness/HTTP smoke native của FastAPI từ Task 3.7 vẫn là bằng chứng riêng.
- Task 5: INT-04, INT-05, INT-08 và phần Job/report của INT-07. Task 6: INT-06. Task 7: regression và chạy lại INT-01–08. Hết M1 chuẩn bị Milestone Understanding Review dựa trên codebase. Không bắt đầu Task 5, commit hoặc push.

### Laptop — Task 3.7 đợt 3 Verified

- 3.7.5: `npm run test:api` chuyển sang pytest, 11/11 đạt sau cutover. Các ca bao gồm validation, 400/404/413/500, request ID, log privacy, readiness/liveness, guard cấu hình và chống chạy nhiều probe DB.
- Uvicorn native chạy trên localhost, với test DB và role runtime. Smoke xác nhận root/ready 200, lỗi cấu hình, sai mật khẩu, trùng cổng và DB mất lúc khởi động đều thất bại đúng dự kiến. Ngắt proxy TCP riêng sau startup cho ready 503 và live 200, nối lại cho ready 200. Ctrl+Break hoàn tất shutdown và đóng HTTP port. Windows trả mã 3 sau khi Uvicorn xử lý tín hiệu, không coi mã này riêng lẻ là lỗi shutdown.
- 3.7.6: `npm run dev:api` trỏ vào FastAPI. Đã bỏ mã nguồn thực thi Express và dependency không còn dùng trong worktree. Commit `f8374ec` giữ mốc Express. Python package, uv.lock và kiểm thử FastAPI nằm tại apps/api.
- Runner DB import Prisma Client sinh từ schema trực tiếp. Chế độ --verify-existing chỉ đọc, đã so catalog test/replay, version 2/0 và quan hệ Work–Recording bằng runtime. 28/28 là kết quả Task 2.6, chưa chạy lại toàn bộ trên fixture mới. Migration, schema và quyền DB giữ nguyên.
- Giới hạn còn lại: readiness chỉ dùng SELECT 1, trả 503 nếu đã có probe đang chạy. Timeout SQL/pool/kết nối riêng, chưa coi là SLA đầu cuối. Mới map Work và Recording để kiểm tra đọc, chưa thêm CRUD hay quy tắc ghi dữ liệu.
- Chờ Nhân/HQ quyết định phạm vi Task 4, contract API và ranh giới transaction/version/provenance. Không bắt đầu Task 4, commit hoặc push.

### Laptop — Task 3.7 đợt 2 Implemented

- 22/12/2026, Nhân duyệt FastAPI/Python, SQLAlchemy/psycopg và Pydantic. Giữ Modular Monolith, PostgreSQL, Prisma Migrate và phạm vi M1. Frontend tiếp tục Next.js + TypeScript theo phạm vi MVP.
- Checkpoint Git local tách thành Task 2 `34ebca2` và Task 3 `f8374ec`. Prisma client TypeScript nằm trong Task 2 vì runner database import nó. Chưa push và chưa stage các thay đổi đợt 2.
- 3.7.2: Python 3.14.3 x64, uv.lock và môi trường .venv local. Starlette cảnh báo httpx cũ, đã đổi nhóm dependency test sang httpx2. uv sync và uv lock --check --offline đạt.
- 3.7.3: SQLAlchemy sync dùng runtime role và giới hạn đích dev/test localhost. Work/Recording map tường minh. Smoke test đọc metadata cột, nullable, enum và đọc Work với hai Recording từ fixture thật bằng runtime. Không chạy schema DDL.
- 3.7.4: FastAPI có root, live/ready, kiểm tra kết nối lúc startup, quản lý engine theo lifespan, lỗi JSON an toàn, request ID, log allowlist và giới hạn body. Smoke qua TestClient đạt, gồm lỗi validation, 404 và 413. Kiểm tra enum dùng schema, tên và labels riêng vì metadata phản chiếu có thể bỏ tiền tố public.
- Readiness đồng thời trả 503 khi có probe đang chạy. Pool, kết nối và câu SQL có timeout riêng. Chưa xác nhận thời gian HTTP đầu cuối hay phục hồi sau mất mạng trên FastAPI. Đợt 3 sẽ kiểm tra server native, failure/recovery, regression của Express contract, database runner độc lập và review cutover. Express vẫn ở checkpoint để đối chiếu.

### Laptop — Task 3.6 Verified và review foundation

- Node 24.24.0, Prisma 7.10.1, PostgreSQL 18.7. `npm run typecheck` exit 0. `npm run test:api` đạt 12/12.
- Smoke test chạy server thật bằng runtime role trên database test và proxy localhost riêng. Root, live và ready trả 200. Ngắt kết nối cho ready 503 và live 200, nối lại cho ready 200. Request ID trong response khớp log, query đánh dấu và request ID do client gửi không xuất hiện trong log.
- DATABASE_URL sai định dạng, API_PORT=0, mật khẩu sai, DB mất kết nối lúc khởi động và cổng HTTP đã bị chiếm đều thoát mã 1 và log event phù hợp. Ca shutdown kích hoạt handler SIGINT bên trong tiến trình qua IPC, log kết thúc, mã thoát 0 và HTTP socket đóng. Chưa thử thao tác Ctrl+C vật lý. Lần chạy harness đầu treo ở cơ chế IPC cho ca lỗi startup. Lần chạy lại dùng tiến trình riêng không IPC cho nhóm đó và đạt.
- Task 1 xác nhận môi trường local và cài lại dependencies theo lockfile. Task 2.6 xác nhận schema, constraint, phân quyền và migration tái dựng. Task 3.6 xác nhận lớp HTTP và kết nối runtime. Readiness dùng SELECT 1. Nó chỉ phản ánh khả năng kết nối DB, không xác minh schema hay thực hiện nghiệp vụ.
- Giới hạn còn lại: timeout readiness không hủy truy vấn, shutdown chưa có thời hạn drain cứng. INT-01–08, runner, backup/restore và dữ liệu thật vẫn thuộc các gate của M1. Dừng chờ Nhân review trước Task 4. Chỉ sửa tài liệu trong Task 3.6. Không commit/push.

### Laptop — Task 2.6 Verified

- PostgreSQL 18.7, Node 24.24.0, Prisma 7.10.1. `prisma validate`, `migrate deploy` và `generate` đạt. Migration `0001_m1_foundation` gộp 11 bảng và Custom SQL trong một transaction. Áp dụng vào `music_dna_m1_test`, `music_dna_m1_replay` và sau kiểm thử là `music_dna_dev`.
- `tsx tests/m1-database-verification.ts --resume-fixture` báo 28/28 PASS. Run đầu nạp fixture thành công và xác nhận DB-01–14. DB-15 trả SQLSTATE 23001 (RESTRICT), nên sửa kỳ vọng test rồi chạy lại. Không sửa constraint để test pass.
- Prisma so lịch sử migration qua shadow với cả test và dev, đều báo No difference detected. DB-28 so catalog gồm columns, indexes, constraints, triggers, functions và enums trên replay và test, rồi chạy lại một số ca âm.
- Dev không có fixture, data_state version 0. Test giữ fixture và thay đổi đã commit của DB-27 ở version 2. Replay giữ schema rỗng với version 0. Để chạy lại đầy đủ, chuẩn bị test database trống đúng tên theo guard sau khi Nhân duyệt cách xử lý dữ liệu test hiện có.
- Runtime dev/test có quyền DML được khai báo riêng. Thử DB-25 xác nhận runtime không TRUNCATE, ALTER, DELETE data_state hoặc SELECT _prisma_migrations. Hai database test và replay còn giữ để review. .env không được stage, không in secret.
- Next: review migration, runner và quyền runtime cùng Nhân, sau đó chỉ mở Task 3.6 khi được duyệt. Chưa chạy API, typecheck hay 8 ca INT. Không commit/push.

### Laptop — Task 2.6.3 Database isolation Verified

- Đã tạo `music_dna_dev`, `music_dna_m1_test`, `music_dna_shadow` trên cluster local ở 127.0.0.1:5433. Migrator sở hữu cả ba. Đã thu hồi quyền mặc định của PUBLIC trên ba database dự án và quyền USAGE/CREATE của PUBLIC trên schema public.
- Kiểm chứng bằng kết nối thực: migrator có CREATE trên schema public của cả ba. Runtime kết nối được dev/test và có USAGE nhưng không có CREATE trên schema public. Kết nối runtime vào shadow bị từ chối. Quyền từng bảng sẽ xét sau migration.
- Nhân đã duyệt gộp quyền tạo, review và áp dụng migration local. Kết quả triển khai nằm ở mục Task 2.6 Verified.

### Laptop — Task 2.6.3a Verified

- Nhân đã duyệt tách dev/test/shadow, hai role riêng, migrator sở hữu ba database dự án và runtime bị chặn ở shadow. Bước này chỉ chuẩn bị SQL tạo role tại `database/preparation/m1-create-roles.sql`.
- Sau khi Nhân duyệt, đã bật cluster local và xác minh data_directory trước khi chạy SQL. Hai role được tạo trong cùng transaction. Mật khẩu riêng được lưu bằng DPAPI ngoài repo. Do psql \password chờ nhập tương tác, đã đặt mật khẩu qua stdin riêng với ghi câu lệnh tắt trong phiên.
- Cả hai role đăng nhập được vào DB mặc định postgres qua localhost:5433. Đã xác nhận SCRAM, LOGIN bật, không có membership và mọi quyền cấp cluster nêu trong SQL đều tắt. Quyền CONNECT mặc định trên postgres chưa thay đổi.
- Tại thời điểm kết thúc 2.6.3a, chưa tạo database, cấp quyền đối tượng, sửa .env hay chạy migration. Giữ nguyên Git index.

### Laptop — Task 2.6 kiểm tra trước migration

- Prisma 7.10.1 chạy `prisma validate --config prisma.config.ts` thành công (exit 0) ngoài sandbox sau lỗi pipe. Dùng MIGRATION_DATABASE_URL tạm chỉ trong tiến trình, localhost không có credential. Chưa tạo .env.
- Đối chiếu tĩnh 11 model, 9 enum, 29 ADD CONSTRAINT, 7 trigger, 4 hàm. Tên cột INSERT fixture và ALTER TABLE khớp schema. Fixture dự kiến thêm 27 dòng vào 10 bảng và tăng version của data_state từ 0 lên 1. Chưa chạy SQL.
- DB-05 tách NOT NULL (23502) khỏi FK (23503). DB-25 cần phân biệt thiếu quyền TRUNCATE (42501) với trigger chặn (23514). DB-19/20 kiểm tra lúc commit và đọc lại bằng kết nối mới.
- Chỉ cập nhật README.md và checkpoint. Chưa tạo DB/role, migration hay client. Bước tiếp theo là duyệt tên DB dev/test/shadow và phân quyền. Chờ Nhân xác nhận riêng trước khi tạo migration và trước khi áp dụng SQL đã review.

### Laptop — Task 1.7 Final Checkpoint

- Git 2.53.0.windows.2, main, 25 file untracked gồm lockfile, chưa stage/commit, không có remote. Đã kiểm tra ignore cho env, dependencies, dữ liệu, backup, log và Prisma Client sinh tự động.
- PowerShell 7.7.0, Node 24.24.0, npm 11.21.3. Workspace API và cây npm hợp lệ. tsx chạy mẫu TypeScript trả 42. Prisma CLI/client/adapter 7.10.1, Effect 3.22.1. Hai audit (đầy đủ và --omit=dev) đều báo 0. Còn cảnh báo allowScripts như mục 1.5.
- Task 1.5 đã chạy npm ci sạch. Lần 1.7 chạy npm ci --dry-run --ignore-scripts --engine-strict, SHA-256 lockfile không đổi. Không thay dependencies.
- pg_ctl và pg_isready xác nhận server chạy. Chỉ 127.0.0.1:5433 lắng nghe trong ba cổng 3001/5432/5433. Kiểm tra lại hồ sơ và driver pgAdmin 9.20, SELECT 1 trả 1 trên cluster 18.7 của dự án. Chưa thử Query Tool trực tiếp.
- 1.7 chỉ cập nhật README.md và docs/M1-CHECKPOINT.md. Các mục dưới là lịch sử từng bước. Không có blocker setup. Chưa có .env, migration hoặc Prisma Client sinh từ schema. Chưa chạy typecheck hay test Express.
- Dừng tại đây. Khi Nhân duyệt Task 2.6, đọc docs/m1-database-test-plan.md và xác nhận DB dev/test cùng quyền trước khi thao tác.

### Laptop — Task 1.6 PostgreSQL local Verified
- Cài bản ZIP EDB PostgreSQL 18.7 x64 theo tài khoản Windows. Không thêm PATH hoặc Windows service. Cluster mới tách khỏi các thư mục data cũ trong Program Files. UTF8, ICU und, data checksums bật, SCRAM-SHA-256. Chỉ lắng nghe 127.0.0.1 cổng 5433.
- Sau khi Nhân duyệt, initdb tạo tài khoản quản trị postgres. Mật khẩu ngẫu nhiên lưu dưới dạng mã hóa Windows DPAPI tại admin.dpapi trong thư mục cài, gắn với tài khoản hiện tại. Không dùng cho API. Không đưa file này vào Git.
- Đã kiểm tra pg_isready, đăng nhập psql và SELECT 1 trên DB mặc định. Chưa tạo DB dự án, role migration/runtime, .env hay migration.
- Đã gỡ server 16 và pgAdmin đi kèm. Sau xác nhận riêng của Nhân, đã xóa vĩnh viễn ba cluster cũ 16/17/18 trong Program Files và hồ sơ pgAdmin cũ, không sao lưu. Đã kiểm tra đường dẫn cũ không còn.
- Cài pgAdmin 4 Desktop 9.20 độc lập qua WinGet. Hồ sơ SQLite mới có một kết nối Servers → My Music DNA - PostgreSQL 18 → Databases → postgres. PasswordExec dùng Windows PowerShell và DPAPI. Không đổi host/port của mục quản trị này.
- Đã dùng hồ sơ, PasswordExec và psycopg đi kèm pgAdmin để truy vấn chỉ đọc. SELECT 1 trả 1 trên PostgreSQL 18.7, đúng cổng 5433 và đúng data_directory của MyMusicDNA. Chưa thử trực tiếp Query Tool trên GUI. Chưa chạy migration dự án. Dừng trước Task 1.7.
- Sau khi khởi động lại Windows, kiểm tra trạng thái và chỉ chạy start nếu server đang dừng.

```powershell
$pg = Join-Path $env:LOCALAPPDATA 'MyMusicDNA\PostgreSQL18'
& "$pg\pgsql\bin\pg_ctl.exe" status -D "$pg\data"
# Chỉ bật khi cần
& "$pg\pgsql\bin\pg_ctl.exe" start -D "$pg\data" -l "$pg\server.log" -w
& "$pg\pgsql\bin\pg_isready.exe" -h 127.0.0.1 -p 5433 -U postgres -d postgres
```

Để dừng sau khi đóng kết nối, dùng `& "$pg\pgsql\bin\pg_ctl.exe" stop -D "$pg\data" -m smart -w`.

### Laptop — Task 1.5 Verified
- Nhân duyệt phương án D. Đã áp dụng overrides trong package.json cho @prisma/config@7.10.1 → effect 3.22.1. Trong package-lock.json chỉ mục node_modules/effect thay đổi. Giữ Prisma 7.10.1. Rà soát bỏ override khi nâng Prisma.
- Repo chính và bản cài sạch đều đạt npm ls --all, npm audit và npm audit --omit=dev (0 cảnh báo bảo mật). npm ci cài 237 gói, SHA-256 lockfile không đổi. defineConfig và prisma -v đạt trong bản sao. Đã dọn thư mục tạm.
- Còn cảnh báo allowScripts, giữ nguyên chính sách. Chưa kiểm chứng migration/generate. Chưa cài PostgreSQL 18. Chờ Nhân duyệt mở Task 1.6.

#### Kết quả trước khi áp dụng bản vá
- Bản sao tạm chỉ gồm hai manifest và lockfile. Node 24.24.0, npm 11.21.3. npm ci --engine-strict --no-fund --no-audit --foreground-scripts cài 237 gói, SHA-256 lockfile không đổi. npm ls --all exit 0. Đã đối chiếu script root và API, chưa chạy DB, server, typecheck hoặc test API.
- Ba script cài đặt của prisma, @prisma/engines và esbuild đã chạy dù npm cảnh báo chưa có allowScripts. Chưa sửa chính sách. Git có 25 file untracked gồm lockfile, không có file staged. Đã kiểm tra quy tắc ignore.
- npm audit và npm audit --omit=dev trên bản cài từ lockfile đều báo 3 High cùng GHSA-7589-6fvf-x4pw. Không thấy TemplateLiteral trong mã API hay dist/index.js của @prisma/config. Chưa chứng minh khả năng khai thác.
- Chỉ trong bản sao, thử overrides tại root cho @prisma/config@7.10.1 → effect 3.22.1. npm thay 1 gói, cả hai audit báo 0, defineConfig và prisma -v hoạt động (7.10.1). Chưa kiểm chứng migration/generate. Đã dọn bản sao.

### Laptop — Task 1.4 Implemented
- Khóa phiên bản trực tiếp trong `package.json` và `apps/api/package.json`. npm 11.21.3 cài 237 gói bằng `npm install --engine-strict --no-fund --no-audit`, tạo `package-lock.json` tại root. Prisma CLI/client/adapter cùng 7.10.1.
- `npm ls --depth=0 --workspaces --include-workspace-root` đủ gói. Import express, dotenv, zod, pg, adapter-pg và prisma/config thành công. tsc 5.9.3. tsx in 42 ngoài sandbox sau lỗi spawn EPERM trong sandbox.
- npm cảnh báo chưa khai báo allowScripts cho prisma, @prisma/engines và esbuild. Chưa thay đổi quyền chạy script.
- Cả npm audit và npm audit --omit=dev báo 3 mục high cùng chuỗi prisma → @prisma/config → effect 3.20.0 (GHSA-7589-6fvf-x4pw). @prisma/config khóa cứng phiên bản này. Chưa xác minh API có gọi mã bị ảnh hưởng. Không ép override hoặc hạ Prisma xuống 6.12.0.
- Chờ Nhân duyệt 1.5 để kiểm tra khả năng cài lại từ lockfile, workspace scripts và rà soát cảnh báo. Chưa chạy DB, typecheck hay test API.

### Laptop — Task 1.2 Verified
- Đã chạy `git init -b main` tại root. `git status` báo 24 file untracked, chưa có commit. Không có file staged hay remote.
- `git check-ignore` xác nhận 12 đường dẫn bị bỏ qua (env riêng, dependencies, build, coverage, Prisma Client, data, backups, log). Bốn đường dẫn vẫn hiển thị gồm `.env.example`, `package-lock.json`, `apps/api/src/app.ts` và `database/prisma/schema.prisma`.
- Tạo metadata `.git/` và cập nhật tài liệu này. Giữ nguyên `.gitignore`. Không có blocker Git.

### Laptop — Task 1.3 Verified
- NVM for Windows 1.2.2 đã cài và chuyển liên kết dùng chung sang Node 24.24.0 LTS (Krypton, x64). `node -e` chạy được JavaScript, `npm --version` trả về 11.21.3.
- `nvm list` còn 24.24.0 (active) và 22.22.1. Đã gỡ 20.11.1 và 24.11.1 theo yêu cầu. Bản 24.11.1 cần chạy lại NVM bằng quyền quản trị do thư mục thuộc SYSTEM.
- Chỉ cập nhật checkpoint trong repo. Chưa cài dependencies, chưa khóa runtime trong package.json. PostgreSQL 16 giữ nguyên, PostgreSQL 18 dự kiến cổng 5433 chưa cài.
- Không còn blocker runtime. Dừng trước Task 1.4. Khi Nhân đồng ý, kiểm tra phiên bản và yêu cầu tương thích của các gói trong README trước khi cài.
Các file Project chính thức được duyệt nằm ngoài repo (ChatGPT Project). Tài liệu này chỉ là snapshot bàn giao M1, không thay thế hoặc sửa baseline HQ.

## 2. Phạm vi đã duyệt và đề xuất chuẩn bị
- Windows, local/native development; Docker không bắt buộc.
- Baseline 22/12/2026 chọn FastAPI làm backend nghiệp vụ chính khi hoàn tất Task 3.7. Express được giữ trong giai đoạn đối chiếu. Prisma Migrate vẫn quản lý schema M1. Hosting để sau.
- PostgreSQL 18.x / Prisma 7.x / Node 22 hoặc 24 LTS là hướng đã chọn, kiểm tra phiên bản tương thích cụ thể. Express 5, Zod 4, tsx 4, TypeScript 5 là hướng setup đã đề xuất, cần pin sau verify.
- 11 thực thể logic: works, recordings, artists, work_artists, recording_artists, provider_contents, metadata_sources, catalog_provenance, jobs, import_jobs, data_state. Provenance R-04/DB-50 provisional. UUID, composite key, snake_case DB/camelCase Prisma, Date vs Instant, enum/Text validation đã thảo luận.
- Không unique Work/Artist name; Provider Content unique provider + external ID; một Recording có nhiều Content; liên kết unresolved giữ được; Work-level preference độc lập history (M2).
- Custom SQL draft bảo vệ XOR, provenance unique, lifecycle/deferrable subtype, retry mới, import counters và singleton data_state; là phương án chưa kiểm chứng, cần review migration, concurrency/backup gate.
- Backend draft: app/server tách biệt, env validation, Prisma driver adapter, migration/runtime URL riêng, ổn định error JSON và request ID, log allowlist, localhost, liveness/readiness. Timeout và health check chỉ là đề xuất khởi tạo, không phải SLA.
- Chỉ dùng fixture tổng hợp. Task 4 giới hạn ở Work–Recording đã duyệt. Raw Takeout, dữ liệu cá nhân, M2/M3 và hosting vẫn ngoài phạm vi.

## 3. Thứ tự resume (mỗi task có checkpoint)
### Task 1 — Đã hoàn tất
Không khởi tạo lại repo. Xem mục 1.6 để bật PostgreSQL thủ công và mục 1.7 để tiếp tục.

### Task 2.6 — Database
- Tách DB dev và DB test disposable; tạo role migration/runtime riêng sau khi được phê duyệt. Chỉ sử dụng URL local không có thực dữ liệu. Xác nhận rõ DB mục tiêu trước migration hoặc reset.
- Validate schema; tạo migration chưa áp dụng; thêm Custom SQL từ `database/preparation/m1-constraints.sql` sau DDL, review trước apply; không chạy hai lần; generate client. Không chỉnh migration đã apply tùy tiện.
- Test trên DB test theo `docs/m1-database-test-plan.md`: fixture, key/integrity, mapping/provenance, subtype commit/rollback, retry, singleton, version atomicity, tái lập migration. Ghi kết quả/actual evidence; các test cần Backend/job runner được đánh dấu deferred đúng task.
- Sửa lỗi quan sát được và review tác động thay đổi baseline với Nhân. Không làm suy yếu constraint để pass.

### Task 3.6 — Backend
- Kết quả Express là mốc lịch sử. FastAPI đã tiếp quản ở Task 3.7.

### Task 4 — Work–Recording
- Đã kiểm chứng. Review API contract, transaction và test evidence trong mục Task 4 Verified trước khi Nhân mở Task 5.

## 4. Understanding Progress
Nhân đã nắm cơ bản JS/CRUD/ORM, migration, schema, fixtures/test case, middleware, runtime validation, error handling, logging và health check. TS mới, cần củng cố khi dùng; Prisma select/include và constraint triggers từng cần giải thích. Các câu hỏi trước đó phần nào bị ảnh hưởng bởi gợi ý tự động của ChatGPT, không đánh giá là đã tự vận dụng độc lập. Không rollback việc học: ôn theo code thực tế, cho Nhân đọc/dự đoán/sửa đoạn nhỏ khi phù hợp.

## 5. Báo cáo khi hoàn tất hoặc tạm dừng
- Task và trạng thái (Draft/Implemented/Verified/Blocked/Deferred).
- File/diff thực tế; các quyết định và vấn đề mở.
- Lệnh đã chạy và kết quả kiểm thử quan sát được (không secret).
- Next exact action và điểm dừng để tiếp tục.
- Mức hiểu của Nhân; không suy diễn từ code sinh bởi agent.
