# Task 6.5 · Vận hành backup và restore M1 trên Windows

**Phạm vi** — Diễn tập thủ công với fixture giả lập trên PostgreSQL 18 local. Đọc [review 6.1](m1-task-6-privacy.md), [kế hoạch](m1-task-6-plan.md) và [bằng chứng INT-06](m1-int-06.md). Không dùng quy trình này cho dữ liệu thật. Các đoạn lệnh là mẫu cho từng bước có kiểm soát, không chạy nối tiếp tự động.

## 1. Chuẩn bị và dừng ghi

1. Ghi nhận người duyệt, mã lần chạy mới, thời gian, nguồn, tên đích và đường dẫn mới. Không tái sử dụng tài sản INT-06 cũ. Lấy thông tin xác thực riêng cho mỗi role từ DPAPI của tài khoản Windows hiện tại. Dùng prompt kín của công cụ hoặc tiến trình con chuyên biệt. Không ghi mật khẩu, URL, nội dung dump, query, stderr thô vào terminal, lịch sử hay báo cáo.
2. Dùng công cụ trong %LOCALAPPDATA%\MyMusicDNA\PostgreSQL18\pgsql\bin. Xác nhận phiên bản, địa chỉ 127.0.0.1, cổng 5433, data_directory đúng cluster dự án, database và role thật trên từng kết nối. Ghi OID nguồn, owner, encoding, locale, quyền và phiên bản dữ liệu. Đối chiếu migration đã hoàn tất và checksum với file trong Git.
3. Ghi PID và thời điểm khởi động của API, runner và writer test. Dừng nhận việc, cho phép kết thúc an toàn rồi dừng tiến trình trong terminal chủ quản. Kiểm cả tiến trình con, cổng API cấu hình và công cụ test. Không kill phiên lạ. Giữ cửa sổ bảo trì đến khi kiểm chứng xong.
4. Từ DB quản trị postgres ở chế độ autocommit, xác nhận hai truy vấn dưới trả 0 trước khi mở snapshot và sau khi đóng mọi kết nối dự án ngay trước restore. Khi snapshot đang mở, dùng ngoại lệ duy nhất tại mục 2. Nếu không đủ quyền quan sát, có writer tự khởi động lại hoặc không xác minh được PID cũ đã thoát thì dừng.

~~~sql
SELECT count(*) FROM pg_stat_activity
WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()
AND (datname LIKE 'music_dna%' OR usename IN ('music_dna_runtime','music_dna_migrator'));
SELECT count(*) FROM pg_locks WHERE locktype = 'advisory'
AND database IN (SELECT oid FROM pg_database WHERE datname LIKE 'music_dna%');
~~~

## 2. Snapshot và backup

- Chỉ dùng music_dna_m1_test. So dữ liệu với tests/fixtures/m1-fixtures.sql, thay đổi của tests/m1-database-verification.ts và các ca opt-in đã ghi nhận. Kiểm tra cả trường tự do, JSON, tham chiếu file, object ngoài public, large object và Job running. Dừng nếu không giải thích được nguồn gốc. Tên database tự nó không chứng minh dữ liệu giả lập.
- Thư mục mới trực tiếp dưới %LOCALAPPDATA%\MyMusicDNA\Backups, ngoài repo và đồng bộ cloud. Kiểm đường dẫn thực, không junction/symlink ở mọi cấp. Giới hạn ACL cho tài khoản hiện tại, SYSTEM và Administrators trước ghi. Không ghi đè. Xác minh lại ACL của cả hai file sau ghi.
- Migrator mở phiên SQL riêng, giữ mở cho đến khi dump hoàn tất. Dùng snapshot xuất ra làm biến $snapshot. Không chia sẻ ID ra ngoài lần chạy.

~~~sql
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL TIME ZONE 'UTC';
SELECT pg_export_snapshot();
SELECT pid, backend_start FROM pg_stat_activity WHERE pid = pg_backend_pid();
~~~

Ngay trước khi khởi chạy pg_dump, chỉ giữ phiên snapshot nói trên. Từ phiên quản trị postgres kiểm tra số advisory lock vẫn bằng 0. Dùng psycopg truyền tuple (pid, backend_start) vừa lấy vào truy vấn sau, giữ nguyên độ chính xác thời gian. Bắt buộc kết quả (1, 1). Nếu khác, đóng snapshot và dừng. Không loại trừ tất cả session của migrator.

~~~sql
SELECT
 count(*) FILTER (WHERE (pid,datname,usename,backend_start) =
 (%s,'music_dna_m1_test','music_dna_migrator',%s)),
 count(*)
FROM pg_stat_activity
WHERE backend_type='client backend' AND pid <> pg_backend_pid()
AND (datname LIKE 'music_dna%%' OR usename IN ('music_dna_runtime','music_dna_migrator'));
~~~

Hai dấu % trong LIKE dùng cho psycopg khi truyền tham số. Đã kiểm tra trường hợp đúng (1, 1), PID sai (0, 1) và thêm phiên runtime (1, 2). pg_dump tự mở kết nối sau kiểm tra này.

Trong cùng phiên, lấy danh sách bảng public gồm _prisma_migrations. Đọc từng bảng bằng SELECT to_jsonb(t)::text FROM public.<bảng> AS t với tên đã kiểm tra và quote. Sắp chuỗi theo thứ tự Unicode trong Python, nối bằng LF không LF cuối, mã hóa UTF-8, lấy SHA-256 và số dòng. Chỉ lưu digest, số dòng và metadata. Không in dòng dữ liệu. Lấy thêm trạng thái sequence nếu có. Ghi Data Version riêng. Giữ writer dừng suốt quá trình.

~~~powershell
# $bin, $folder là đường dẫn tuyệt đối đã kiểm tra. $folder mới và rỗng.
$dump = Join-Path $folder 'test.dump'
if (Test-Path -LiteralPath $dump) { throw 'File exists' }
& "$bin\pg_dump.exe" -h 127.0.0.1 -p 5433 -U music_dna_migrator -d music_dna_m1_test -Fc "--snapshot=$snapshot" -f $dump 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Dump failed' }
$toc = & "$bin\pg_restore.exe" --list $dump 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Invalid archive' }
$sha = (Get-FileHash -LiteralPath $dump -Algorithm SHA256).Hash.ToLowerInvariant()
~~~

Đối chiếu danh sách TABLE DATA với bảng nguồn, kiểm tra kích thước và kết thúc phiên snapshot bằng ROLLBACK. Lưu manifest.json gồm sha, source_oid, target, tables và schema. Để so schema, dùng pg_dump --schema-only cùng phiên bản cho hai DB, bỏ dòng trống, comment tiêu đề và chỉ thị restrict/unrestrict ngẫu nhiên, nối LF rồi băm. Giữ owner và ACL. Digest phát hiện sai lệch, không chứng minh tính xác thực nếu cả dump lẫn manifest bị thay. Chỉ dùng bản tự tạo có nguồn gốc tin cậy.

## 3. Khôi phục cô lập

1. Kiểm lại SHA-256, nguồn, manifest, role cluster, dung lượng và cửa sổ dừng ghi. Từ apps/api gọi ops.restore_plan.validate_plan với nguồn, đích và danh sách datname vừa đọc từ pg_database. Helper chỉ kiểm tên. Từ chối đích tồn tại, dev, test, replay, shadow. Không dùng --clean, --create, --no-owner, --no-acl hay --disable-triggers.
2. Quản trị viên kết nối postgres, tạo DB mới từ template0, owner music_dna_migrator, ALLOW_CONNECTIONS false, sao chép encoding và locale đã đối chiếu. Lần INT-06 dùng UTF8, provider ICU, locale und, LC_COLLATE và LC_CTYPE C. REVOKE ALL trên DB mới khỏi PUBLIC, GRANT CONNECT cho music_dna_runtime rồi mới bật ALLOW_CONNECTIONS. Không cấp CREATEDB cho runtime. Dùng identifier đã quote. Ghi OID mới ngay khi tạo.
3. Kiểm tra lại current_database(), OID đích đúng với bản ghi tạo mới, khác nguồn, public trống và không có session cũ. Dùng quyền quản trị chỉ cho bản dump local đã xác minh để phục hồi owner và ACL. Không sửa .env hay allowlist ứng dụng.

~~~powershell
# Chỉ sau khi đối chiếu đích vừa tạo và xác minh lại archive.
& "$bin\pg_restore.exe" -h 127.0.0.1 -p 5433 -U postgres -d $target --single-transaction --exit-on-error $dump 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Restore failed' }
~~~

## 4. Tiêu chí đạt và mở lại dịch vụ

| Kiểm tra | Điều kiện đạt |
|---|---|
| Migrator chỉ đọc | Manifest từng bảng, quan hệ fixture, schema, checksum và trạng thái migration, sequence nếu có, Data Version khớp trước mọi ghi thử. |
| Catalog PostgreSQL | So pg_database, pg_namespace, pg_class, pg_constraint, pg_trigger và hàm liên quan. Kiểm tra owner, quyền hiệu lực, trạng thái validate và enable. Không suy diễn trigger đã chạy khi COPY. |
| Runtime trên đích | Transaction rollback riêng cho từng ca. UPDATE data_version được phép. Đọc _prisma_migrations, DELETE Job, sửa khóa data_state bị từ chối 42501. Insert Job import thiếu subtype rồi SET CONSTRAINTS ALL IMMEDIATE phải bị chặn 23514. |
| Runner | Làm theo trình tự bên dưới. Không dùng CLI app trỏ vào DB phục hồi. |
| Đối chiếu cuối | Nguồn nguyên vẹn. Đích chỉ khác đúng Job và ImportJob có ID ghi nhận trong phép thử. Audit sạch, Data Version không đổi. |

**Runner** — Dùng harness cục bộ có người giám sát. Chưa có lệnh tự động đi kèm. Xem [RunnerLease](../apps/api/src/jobs/runner.py) và [test mất kết nối](../apps/api/tests/test_job_runner.py) để dựng lại. Không chạy nguyên suite trên đích.

1. Kiểm tra OID trên mọi kết nối. Chạy inspect_jobs trong transaction chỉ đọc. Không có Job giả lập khác đang chờ hoặc chạy. Runtime dùng NullPool. Theo mẫu take_lease, trong một khối connection.begin() kiểm tra OID, lấy PID và gọi pg_try_advisory_lock với HEAVY_JOB_LOCK. Nếu không lấy được lock thì dừng. Thoát khối để COMMIT trước khi tạo RunnerLease, giữ nguyên kết nối vật lý vì khóa thuộc session. Kiểm tra connection.in_transaction() là false. Không bọc lease bằng transaction ngoài. Tạo Job bằng service.create_job trong Session gắn với connection, đóng Session rồi claim đúng ID và heartbeat. Mỗi bước phải commit riêng. Giữ kết quả chưa ghi.
   - Dùng kết nối migrator độc lập, read only, autocommit hoặc transaction mới cho từng lần quan sát. Trước khi ngắt phải thấy đúng ID, trạng thái running, started_at và heartbeat_at khác null, một ImportJob và report đúng với lúc tạo. Lưu digest toàn bộ bảng và Data Version. Nếu chưa thấy thay đổi thì dừng. Không dùng lại snapshot cũ để so sau khi ngắt.
2. Invalidate kết nối vật lý. Từ phiên quan sát kiểm tra backend PID và lock cũ biến mất. Chính lease cũ gọi heartbeat và finish phải cùng báo RunnerConnectionLost. Manifest không đổi, Job vẫn running trên cùng OID.
3. Lease mới lấy lock nhưng chưa recovery hoặc claim khi heartbeat còn hạn. Đợi STALE_AFTER cộng một giây. Recovery trả đúng ID một lần rồi rỗng. Job failed với RUNNER_INTERRUPTED, report nguyên vẹn. Đóng session, đối chiếu cuối. Không coi kết nối sang DB khác là bằng chứng.
4. Chỉ sau khi mọi bước đạt mới mở lại dịch vụ đã chạy trước đó với cấu hình ban đầu. Kiểm readiness và audit. Nếu trước đó đã dừng thì giữ dừng. Ghi giới hạn M1 nếu người vận hành bỏ sót writer. Đánh giá fencing tại M3.

**Đặc tả đối chiếu cho lần chạy lại** — Ghi kết quả đạt/trượt từng nhóm kèm run ID, OID nguồn/đích, SHA-256 archive, phiên bản, số bảng và số dòng. Không ghi dữ liệu thô. Mỗi điều kiện sai đều phải dừng, không phụ thuộc assert Python bị tắt bởi chế độ tối ưu.

- Trước ghi, hai tập tên bảng và mọi cặp [số dòng, digest] phải bằng manifest. So cả số bản ghi migration, tên, checksum, finished_at có giá trị, rolled_back_at rỗng và không có lỗi. So định nghĩa constraint theo tên và bảng, convalidated, trigger không nội bộ theo bảng và tên, tgenabled và pg_get_triggerdef, cùng owner, ACL object và quyền hiệu lực từng role.
- Trước và sau lời gọi muộn, yêu cầu cùng OID, PID cũ vắng mặt, không có khóa cũ, hai ngoại lệ đúng loại và manifest bằng nhau kể cả Job thử. Lease mới dùng PID khác, recover trả tuple rỗng rồi claim trả None khi heartbeat còn hạn. Sau timeout, recover trả tuple chỉ chứa ID thử, lần kế tiếp rỗng. Poll trả failed, RUNNER_INTERRUPTED và report gốc.
- Cuối cùng yêu cầu tập ID mới của jobs và job_id mới của import_jobs bằng đúng tập ID đã ghi nhận. Chỉ loại các ID đó khi tính lại digest hai bảng này. Mọi bảng còn lại và nguồn phải khớp manifest đầy đủ. Kiểm tra inspect_jobs trả danh sách rỗng. Không dùng số liệu của lần trước thay cho manifest mới.

## 5. Khi có sự cố và khi dọn

- Sai cluster, checksum, ACL, snapshot hết hạn, permission, restore lỗi hoặc dữ liệu lệch → dừng, giữ hiện trường, không mở dịch vụ. Ghi bước và SQLSTATE đã lọc. Không tự nâng quyền hay chạy lại trên đích cũ. Xác minh nơi thất bại trước khi quyết định tạo đích mới.
- Job dở → kiểm đúng OID, ID và tuổi heartbeat. Dùng recovery dưới lock sau timeout khi đủ điều kiện. Không sửa timestamp thủ công. Ghi lại mọi cặp Job phát sinh. Xin duyệt nếu cần thêm Job.
- Chỉ sau review, xử lý phát hiện, commit và có duyệt dọn cho đúng lần chạy. Xác minh lại cluster, tên, OID, owner, không session, không thay đổi ngoài dự kiến. Không FORCE. Chỉ dọn DB phục hồi đã xác minh, test.dump, manifest.json đúng checksum và thư mục lần chạy nếu rỗng. Nếu có file lạ, reparse point hoặc sai định danh thì dừng. Kiểm lại nguồn và ghi biên bản.

## 6. Trước dữ liệu thật và Task 7

Chưa cho phép dữ liệu thật. Cần kiểm soát quyền thay thế .env ở thư mục cha, tách secret, lọc lỗi PostgreSQL, giới hạn log, mã hóa lưu trữ và backup, chính sách retention, xác thực một người dùng và bảo vệ Host/Origin/CSRF theo [review privacy](m1-task-6-privacy.md). Task 7 chạy lại INT-01–08 trên fixture tái lập, gồm INT-03. Sau đó lập bản đồ file, dòng code và tình huống debugging cho Understanding Review.
