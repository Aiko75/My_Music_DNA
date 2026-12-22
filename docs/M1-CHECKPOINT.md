# M1 — Bàn giao Tablet → Laptop / Codex Local
**Ngày:** 21/12/2026
**Trạng thái:** M0 Accepted. M1 đang thực hiện. Task 1, 2.6 và 3.6 Verified. Task 4 đang chuẩn bị, chờ chốt vai trò FastAPI.
**Owner:** Nhân. Chat 03 Backend Development điều phối kỹ thuật; HQ nghiệm thu milestone.
**Nền tảng:** Codex Local là coding agent chính; Antigravity tùy chọn. Một repository.

## 1. Checkpoint hiện tại
| Task | Preparation | Implementation/Verification |
|---|---|---|
| 1 Project Setup & Monorepo | Complete | 1.1–1.7 Verified. Đã hoàn thành Local Setup |
| 2.1–2.5 Database Foundation | Draft ready | 11 model, SQL ràng buộc, fixture và 36 kịch bản |
| 2.6 Database Verification | Verified | Migration dev/test/replay, generate và 28/28 DB tests đạt. INT-01–08 để sau |
| 3.1–3.5 Express Foundation | Complete | App, config, logger, error handler và health routes đã được kiểm tra ở Task 3.6 |
| 3.6 Backend Verification | Verified | Typecheck, 12/12 test và smoke test PostgreSQL local đạt |
| 4 Core Business Logic & API | Planning | Đề xuất FastAPI làm backend chính. Chờ duyệt phạm vi chuyển đổi baseline |
| 5 Integrity & Job Runner | Not started | Giữ scope nền tảng M1 |
| 6 Privacy, Reliability & Backup | Not started | Gate trước dữ liệu thật |
| 7 Integration & HQ Handoff | Not started | HQ nghiệm thu M1 sau kiểm chứng |

Đã có dependencies, lockfile, Prisma Client sinh từ schema và .env local được Git ignore.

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
- Baseline đã kiểm chứng dùng npm Workspaces, TypeScript/Express theo nghiệp vụ và PostgreSQL/Prisma. Nhân đã chốt dùng FastAPI trong dự án khi mở Task 4. Vai trò cụ thể và tác động lên baseline đang chờ xác nhận. Hosting để sau.
- PostgreSQL 18.x / Prisma 7.x / Node 22 hoặc 24 LTS là hướng đã chọn, kiểm tra phiên bản tương thích cụ thể. Express 5, Zod 4, tsx 4, TypeScript 5 là hướng setup đã đề xuất, cần pin sau verify.
- 11 thực thể logic: works, recordings, artists, work_artists, recording_artists, provider_contents, metadata_sources, catalog_provenance, jobs, import_jobs, data_state. Provenance R-04/DB-50 provisional. UUID, composite key, snake_case DB/camelCase Prisma, Date vs Instant, enum/Text validation đã thảo luận.
- Không unique Work/Artist name; Provider Content unique provider + external ID; một Recording có nhiều Content; liên kết unresolved giữ được; Work-level preference độc lập history (M2).
- Custom SQL draft bảo vệ XOR, provenance unique, lifecycle/deferrable subtype, retry mới, import counters và singleton data_state; là phương án chưa kiểm chứng, cần review migration, concurrency/backup gate.
- Backend draft: app/server tách biệt, env validation, Prisma driver adapter, migration/runtime URL riêng, ổn định error JSON và request ID, log allowlist, localhost, liveness/readiness. Timeout và health check chỉ là đề xuất khởi tạo, không phải SLA.
- Chỉ dữ liệu fixture, không raw Takeout hay dữ liệu cá nhân. Không thêm tính năng Task 4, M2/M3 hoặc hosting trong lần resume này.

## 3. Thứ tự resume (mỗi task có checkpoint)
### Task 1 — Đã hoàn tất
Không khởi tạo lại repo. Xem mục 1.6 để bật PostgreSQL thủ công và mục 1.7 để tiếp tục.

### Task 2.6 — Database
- Tách DB dev và DB test disposable; tạo role migration/runtime riêng sau khi được phê duyệt. Chỉ sử dụng URL local không có thực dữ liệu. Xác nhận rõ DB mục tiêu trước migration hoặc reset.
- Validate schema; tạo migration chưa áp dụng; thêm Custom SQL từ `database/preparation/m1-constraints.sql` sau DDL, review trước apply; không chạy hai lần; generate client. Không chỉnh migration đã apply tùy tiện.
- Test trên DB test theo `docs/m1-database-test-plan.md`: fixture, key/integrity, mapping/provenance, subtype commit/rollback, retry, singleton, version atomicity, tái lập migration. Ghi kết quả/actual evidence; các test cần Backend/job runner được đánh dấu deferred đúng task.
- Sửa lỗi quan sát được và review tác động thay đổi baseline với Nhân. Không làm suy yếu constraint để pass.

### Task 3.6 — Backend
- Đã kiểm chứng. Xem bằng chứng và review foundation ở mục Task 3.6 Verified. Task 4 chờ Nhân đồng ý.
- Xác nhận diff, nguyên nhân lỗi/fix, test rerun. Kết thúc bằng review foundation và đề xuất bước tiếp; **chưa triển khai Task 4**.

## 4. Understanding Progress
Nhân đã nắm cơ bản JS/CRUD/ORM, migration, schema, fixtures/test case, middleware, runtime validation, error handling, logging và health check. TS mới, cần củng cố khi dùng; Prisma select/include và constraint triggers từng cần giải thích. Các câu hỏi trước đó phần nào bị ảnh hưởng bởi gợi ý tự động của ChatGPT, không đánh giá là đã tự vận dụng độc lập. Không rollback việc học: ôn theo code thực tế, cho Nhân đọc/dự đoán/sửa đoạn nhỏ khi phù hợp.

## 5. Báo cáo khi hoàn tất hoặc tạm dừng
- Task và trạng thái (Draft/Implemented/Verified/Blocked/Deferred).
- File/diff thực tế; các quyết định và vấn đề mở.
- Lệnh đã chạy và kết quả kiểm thử quan sát được (không secret).
- Next exact action và điểm dừng để tiếp tục.
- Mức hiểu của Nhân; không suy diễn từ code sinh bởi agent.
