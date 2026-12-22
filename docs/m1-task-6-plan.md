# M1 · Task 6 — Privacy, Reliability & Backup

**Trạng thái** — Xem [review privacy](m1-task-6-privacy.md), [kết quả đợt B](m1-int-06.md) và [runbook 6.5](m1-task-6-runbook.md). INT-06 đạt. Đã xử lý các phát hiện của Spectator.

## Hiện trạng và phạm vi

- Task 4 và 5 ở `43dedea` và `af1516d`. Commit local `c5f1254` tách 6 file API, 4 file test và 3 tài liệu sửa lỗi. Báo cáo Head còn ở ngoài Git.
- Validation NUL có test qua HTTP. Retry khóa dòng cha, hai session cùng nhận một ID con. Tính duy nhất phụ thuộc mọi writer đi qua service. Recovery chỉ xử lý Job giả lập đủ điều kiện. Job chưa thể đóng có chẩn đoán rõ. Test mất kết nối của INT-05 chưa chứng minh an toàn khi restore.
- Theo [checkpoint](M1-CHECKPOINT.md), hồi quy trước đây đạt 41, bỏ qua INT-03. Lượt lập kế hoạch chỉ rà tĩnh và kiểm tra công cụ. PostgreSQL trả lời trên loopback cổng 5433. Có pg_dump, pg_restore và psql 18.7 dưới thư mục pgsql/bin của dự án trong LocalAppData. Dùng đường dẫn đầy đủ.
- Không đổi schema, migration `0001_m1_foundation`, role cấp cluster hoặc cấu hình máy. Không dùng dữ liệu thật, cloud, đa người dùng hay lập lịch backup.

## Đợt A · 6.1 và thiết kế 6.2

1. Rà `apps/api/src/__main__.py`, `main.py`, `http.py`, `config.py` và CLI Job. Điểm vào chuẩn bind 127.0.0.1, tắt access log, middleware ghi mẫu route. Chưa thấy xác thực ở app. Kiểm tra thêm listener thực, Host/Origin, tài liệu API, lỗi khởi động, lỗi DB, stdout/stderr và log PostgreSQL. Dùng chuỗi đánh dấu giả để kiểm tra body, query, header và tham số SQL không lọt ra log hoặc phản hồi lỗi. Không in log thô.
2. Kiểm tra ACL Windows của .env, tệp DPAPI và thư mục dự kiến, chỉ báo đạt hoặc sai lệch. Git bỏ qua .env và backups/ nhưng chưa bỏ qua *.dump, *.backup ngoài thư mục đó. Đề xuất bổ sung hai mẫu và test bằng git check-ignore. Luôn từ chối đường dẫn trong repo hoặc thư mục đồng bộ.
3. Đối chiếu quyền thực tế với `database/preparation/m1-runtime-grants.sql`, kể cả quyền kế thừa và PUBLIC. Kiểm tra chủ sở hữu, CONNECT, CREATE, DDL, quyền theo cột của data_state và quyền trên lịch sử Prisma. Báo sai lệch trước khi cân nhắc sửa quyền.
4. Đề xuất trước dữ liệu thật dùng một tài khoản chủ máy với phiên cục bộ hết hạn, cookie HttpOnly, SameSite, kiểm tra Origin và chống CSRF cho thao tác ghi. Chốt phương thức đăng nhập, thu hồi phiên, kênh truyền và bảo vệ bí mật khi có thiết kế frontend. Loopback không xác thực người gọi. Đợt này chỉ lập thiết kế. Mã hóa lưu trữ, quyền truy cập và thời hạn giữ phải được duyệt trước dữ liệu thật.

**Review A** — Bảng rủi ro, test privacy, ma trận quyền, bản nháp quy trình và test từ chối nguồn/đích sai bằng giả lập. Không tạo DB, thư mục backup hay dump. Dừng để Nhân duyệt tên DB, đường dẫn, quyền và thao tác thử.

## Đợt B · 6.2–6.4 sau phê duyệt riêng

1. **Khóa phạm vi.** Chỉ đọc nguồn `music_dna_m1_test` sau khi xác minh cluster, tên, OID, nguồn gốc fixture tổng hợp và migration. Nếu không xác nhận được toàn bộ dữ liệu là giả lập thì dừng. Đích mới `music_dna_m1_restore_<run_id>` phải chưa tồn tại. Cấm dùng lại dev/test/replay/shadow, cấm --clean và --create của pg_restore. Không đổi .env.
2. **Dừng ghi trước khi lấy mẫu.** Dừng có kiểm soát API, runner và writer test liên quan. Ghi PID và thời điểm khởi động trước khi dừng. Xác minh tiến trình đã thoát, listener đã đóng, không còn session nghiệp vụ hoặc advisory lock cũ qua pg_stat_activity và pg_locks. Không ghi query text. Không tự kill session lạ. Nếu không chứng minh được thì dừng. Kiểm tra lại ngay trước restore.
3. **Backup.** Dự kiến dùng thư mục riêng theo lần chạy dưới %LOCALAPPDATA%\MyMusicDNA\Backups, kiểm ACL hạn chế trước khi ghi. Dùng role đủ quyền đọc toàn bộ nguồn, không nâng quyền runtime. Không truyền mật khẩu qua đối số hoặc log. Lấy manifest và pg_dump -Fc từ cùng snapshot nhất quán bằng transaction đọc export snapshot giữ mở đến khi dump xong. Kiểm tra mã thoát, dung lượng, SHA-256 và danh mục pg_restore --list. Không xuất nội dung ra log. Backup giả lập chưa bắt buộc mã hóa.
4. **Restore.** Kiểm tra checksum, role có sẵn, owner, encoding và locale. Tạo đích trống riêng từ template0 với owner đã xác minh. Thiết lập và kiểm tra ACL cấp database riêng vì role cấp cluster và quyền DB đích không thể suy ra từ dump. Xác minh lại OID đích khác nguồn. Dùng pg_restore --single-transaction --exit-on-error vào đích chỉ định, giữ owner và ACL object, không tắt trigger để né lỗi. Lỗi thì giữ nguyên hiện trường, không tự xóa hoặc khởi động lại.
5. **Đối chiếu trước mọi phép thử ghi.** So từng bảng theo số dòng và digest dữ liệu chuẩn hóa có thứ tự khóa ổn định, đối chiếu fixture và quan hệ Work–Recording, Job–report, data_state.data_version, sequence nếu có. So định nghĩa schema, index, constraint và trạng thái validation, trigger và hàm liên quan, owner, quyền hiệu lực, lịch sử và checksum _prisma_migrations. Chạy audit chỉ đọc. Kiểm tra hành vi constraint deferred và quyền cho phép/từ chối trong transaction rollback trên đích. Ghi riêng hành vi trigger khi nạp và sau restore. Không suy ra tính toàn vẹn chỉ từ mã thoát.
6. **Chứng minh lượt cũ không ghi muộn.** Giữ bằng chứng tiến trình và backend cũ đã kết thúc ở bước 2. Bổ sung phép thử độc lập trên chính đích đã phục hồi, không bật dịch vụ. Harness dùng RunnerLease thật, tạo và claim một Job giả lập riêng trên đích, giữ kết quả chưa publish, đóng kết nối vật lý và xác minh backend cùng khóa đã biến mất. Gọi heartbeat và finish bằng chính lease cũ, yêu cầu RunnerConnectionLost. Session quan sát mới trên cùng OID phải thấy đúng Job vẫn running, heartbeat, report và Data Version không đổi. Kiểm tra đối chứng bằng lease mới có thể recovery hợp lệ sau timeout. Không sửa fixture gốc. Phép thử này để lại Job terminal trên đích, cần duyệt trước. Phân biệt bằng chứng dừng thật trước restore với mô phỏng mất session sau restore. Không coi đổi URL là bằng chứng.
7. **Quyết định mở lại.** So lại nguồn không đổi và đích chỉ lệch đúng fixture thử đã ghi nhận. Chỉ cho phép khởi động lại dịch vụ đã chạy trước đó khi tất cả kiểm tra đạt và cấu hình trỏ đúng DB dự kiến. Nếu thất bại, báo bước lỗi, giữ dịch vụ dừng và xin quyết định. Không tự xóa backup, DB thử hay tệp dở.

**Giới hạn** — Quy trình phụ thuộc người vận hành dừng đúng mọi writer. Không ngăn một tiến trình bị bỏ sót mở phiên mới bằng quyền hợp lệ. Không thêm generation ID hoặc fencing token trong M1. Đánh giá lại tại M3.

## Đợt C · 6.5 và bàn giao

- Ghi runbook Windows, bằng chứng INT-06 đã lọc, kết quả từng bước, sai lệch, cách xử lý khi lỗi và danh sách tài sản còn giữ. Xin Nhân duyệt riêng trước khi dọn. Cập nhật checkpoint local, Chat 03 tổng hợp HQ.
- Task 7 chạy lại INT-01–08 trên môi trường tái lập, bao gồm INT-03 có ghi dữ liệu. Sau Task 7 lập danh sách file, hàm, dòng code và bài debugging theo commit cuối cho M1 Understanding Review, gồm validation, transaction/version, retry đồng thời, mất session và restore sai quyền.

Tham chiếu [test plan INT-06](m1-database-test-plan.md) và [quy tắc runner](m1-task-5-plan.md).
