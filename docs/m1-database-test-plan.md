# My Music DNA — M1 Database Foundation Test Plan (Task 2.5)

**Trạng thái:** DB-01–DB-28 đã đạt trên PostgreSQL 18.7 và Prisma 7.10.1. INT-01–INT-08 chưa chạy. Căn cứ Database Design V2 (C2/C4/C5/F và R-02/R-04/R-05/R-06), schema.prisma, m1-constraints.sql. Xem kết quả và điểm dừng trong [checkpoint](M1-CHECKPOINT.md).

Task 3.7 tách runner khỏi Express. Với ba URL tương ứng như bên dưới, có thể thêm `--verify-existing` để kiểm tra chỉ đọc checkpoint test version từ 2 trở lên và replay version 0. Mức tối thiểu cho phép các ca commit tổng hợp Task 4 trên test. Chế độ này kiểm tra catalog và quan hệ Prisma trên dữ liệu hiện hữu, không chạy lại 28 ca.

Task 4 đã kiểm chứng INT-01/02/03 và phần Catalog của INT-07 bằng `apps/api/tests/test_work_recording.py`. Các ca dùng savepoint và rollback ngoại trừ INT-03, ca opt-in commit hai Work tổng hợp để xác minh version tăng đúng hai lần. Phần Job/report của INT-07 và INT-04/05/08 thuộc Task 5. INT-06 thuộc Task 6. Task 7 chạy regression INT-01–08.

Task 5.1 đã kiểm chứng INT-04 và phần Job/report của INT-07 ở service nội bộ qua `apps/api/tests/test_job_lifecycle.py`. Suite dùng runtime role trên PostgreSQL test và rollback. INT-05 và INT-08 chờ runner ở các đợt sau.

Task 5.2 đã kiểm chứng INT-05 với hai kết nối runner thật bằng `apps/api/tests/test_job_runner.py`. Task 5.3 đã kiểm chứng INT-08 với Uvicorn localhost bằng `apps/api/tests/test_job_integrity.py`, đồng thời chạy audit chỉ đọc trên dev/test. Các ca runner có commit chỉ bật khi `MMD_TEST_DB=1` và `MMD_TEST_RUNNER_COMMITS=1`. INT-06 và regression toàn milestone vẫn để sau.

Runner `tests/m1-database-verification.ts` nhận ba URL qua môi trường tiến trình gồm `TEST_MIGRATOR_URL`, `TEST_RUNTIME_URL` và `REPLAY_MIGRATOR_URL`. Dùng tài khoản tương ứng trên `music_dna_m1_test` và `music_dna_m1_replay`, đã áp dụng migration và đã cấp quyền runtime trên test. Chạy từ root bằng `npm exec -- tsx tests/m1-database-verification.ts`. Runner yêu cầu test DB mới với DataState version 0, sau đó tự nạp fixture. DB-27 để lại mutation thử nghiệm đã commit. `--resume-fixture` chỉ dùng sau khi xác nhận fixture nguyên vẹn ở version 1 và các ca commit chưa làm đổi trạng thái. Không chạy lại fixture trên DB hiện đã ở version 2.

## Chuẩn bị và cô lập dữ liệu

1. Xác minh phiên bản Node, Prisma 7 và PostgreSQL tương thích trên Windows. Tạo database kiểm thử riêng **music_dna_m1_test**, dùng URL kết nối riêng; không dùng DB cá nhân/mặc định hoặc công khai secret.
2. Review migration do Prisma sinh, đưa Custom SQL của Task 2.4 vào lịch sử migration trước khi áp dụng (không chạy như bản vá tùy ý sau migration), chạy Prisma validation, migration, generate client. Kiểm tra 11 bảng M1, constraints/triggers và dòng data_state ở version 0.
3. Chạy `m1-fixtures.sql` bằng psql với ON_ERROR_STOP=1 trên DB kiểm thử. Số dòng dự kiến: works 3, recordings 3, artists 2, work_artists 3, recording_artists 2, provider_contents 5, metadata_sources 1, catalog_provenance 4, jobs 2, import_jobs 2, data_state 1/version 1.
4. Ký hiệu trong ca kiểm thử: W01–W03 = UUID 10000000…0001–0003; R01–R03 = 20000000…; A01–A02 = 30000000…; C01–C05 = 40000000…; P01–P04 = 50000000…; S01 = 60000000…; J01–J02 = 70000000…. UUID đầy đủ nằm trong fixture.
5. Mỗi ca bắt đầu từ fixture sạch hoặc rollback thay đổi. Khi dự kiến lỗi, kiểm tra mã phù hợp (23514: CHECK/trigger; 23505: unique; 23503: FK). Lỗi dự kiến chỉ được tính PASS nếu thao tác bị từ chối **và dữ liệu cuối cùng vẫn đúng**. Test lỗi lúc commit cần transaction/connection riêng; rollback transaction lỗi trước khi dùng lại. Nếu test thao tác thành công, kiểm tra kết quả rồi rollback hoặc tạo lại DB kiểm thử. Không DELETE/TRUNCATE data_state để dọn fixture.
6. Ghi kết quả thực tế, pass/fail, mã lỗi/thông báo đã loại thông tin nhạy cảm, ngày chạy, phiên bản DB/dependency và lệnh tái tạo.

## A. Database và dữ liệu fixture — Task 2.6

| ID | Thao tác | Kết quả dự kiến |
|---|---|---|
| DB-01 | Migration trên DB cô lập rỗng; kiểm tra bảng, khóa, tên constraint/trigger và singleton; generate Prisma Client. | Migration và generate thành công, đủ 11 bảng, data_state đúng một dòng id=1/version 0. |
| DB-02 | Áp dụng fixture trong một transaction, đối chiếu số dòng. | Đủ số dòng ở trên, version=1, J02 tham chiếu J01. Không phát sinh Listening History. |
| DB-03 | Truy vấn Work trùng title, Artist trùng name; Prisma findUnique W01 với include recordings, sau đó W03. | W01/W02 và A01/A02 vẫn riêng biệt; W01 có R01/R02; W03 có mảng recordings rỗng. |
| DB-04 | Truy vấn C01/C02 cùng đến R01 và W01, so sánh C03→R02. | Hai Content của một Recording; R02 là Recording khác thuộc cùng Work. Chưa kết luận event dedup/Preference. |
| DB-05 | Thêm Recording với Work UUID không tồn tại; thử FK bắt buộc NULL trong ca riêng. | Cả hai bị từ chối, fixture không đổi. |
| DB-06 | Thêm lại credit W01/A01/composer; ca riêng thêm vai trò hợp lệ khác của cùng cặp với nguồn/verification phù hợp. | Trùng bị từ chối; khác role được chấp nhận. Hai credit composer/lyricist cũ cùng tồn tại. |
| DB-07 | Thêm Content trùng (youtube, fixture-only-mv); ca riêng dùng cùng external ID với provider giả lập khác. | Cùng namespace bị từ chối; khác namespace có thể tồn tại ở DB (validation provider ở Backend kiểm tra riêng). |
| DB-08 | Đổi title W01 và name A01 chỉ còn khoảng trắng, ở hai ca riêng. | Mỗi ca bị từ chối. |
| DB-09 | Đặt duration_ms R01 lần lượt -1, 0 và NULL, ở các ca riêng. | Âm/0 bị từ chối, NULL được chấp nhận. |
| DB-10 | Đặt C05 resolved nhưng không có Recording; ca riêng đổi C01 thành collection hoặc non_music nhưng giữ liên kết. | Mỗi ca bị từ chối. |
| DB-11 | Trong một câu lệnh, resolve C05 với R01, single_recording và resolved; ca riêng kiểm tra C04 collection vẫn hợp lệ khi Recording NULL. | Tổ hợp hợp lệ được chấp nhận (rollback test DB; evidence/version ở service kiểm sau). |
| DB-12 | Đổi credit composer của W02 đang unverified và không nguồn thành verified; ca riêng đổi inferred. | Cả hai bị từ chối vì thiếu nguồn. |
| DB-13 | Thêm provenance không target; ca riêng thêm provenance có cả W01 và R01, ID mới. | Cả hai bị từ chối bởi XOR. |
| DB-14 | Thêm provenance W01/title thứ hai; đối chiếu W02/title hiện có. | Trùng target/field bị từ chối; target khác cùng field được phép với NULL-distinct. |
| DB-15 | Xóa S01 còn được tham chiếu; ca riêng xóa W01 còn Recording. | PostgreSQL 18 trả 23001 cho ON DELETE RESTRICT, dữ liệu liên quan giữ nguyên. |
| DB-16 | Xóa trực tiếp R01 chưa unlink C01/C02. | Bị từ chối vì SET NULL tự động làm sai logic mapping, không mất dữ liệu đã commit. |
| DB-17 | Trong một transaction, unlink C01/C02 (recording_id=NULL, resolution_status=unresolved, bỏ evidence mapping cũ, xử lý review rõ ràng); xóa R01 rồi kiểm tra W01, C01/C02, Artist và nguồn. Rollback. | Đường xóa hợp lệ; chỉ credit/provenance của R01 bị xóa cùng R01, nội dung còn tồn tại. Service tăng data_version kiểm riêng. |
| DB-18 | Trong một transaction tạo Job import J03 và ImportJob, commit trên DB dùng riêng rồi kiểm tra cả hai. | Cả hai được lưu, đúng một subtype. |
| DB-19 | Tạo J03 nhưng không tạo subtype; thử commit rồi kiểm tra từ connection mới. | Commit lỗi, không tồn tại J03. |
| DB-20 | Xóa ImportJob J02 nhưng giữ J02; commit; kiểm tra từ connection mới. | Commit lỗi, subtype cũ vẫn còn. |
| DB-21 | Thử tạo Job analysis ở M1; completed thiếu result; running thiếu started_at, ở các ca riêng. | Mỗi ca bị từ chối. Không vô tình mở scope M3. |
| DB-22 | Tạo retry tham chiếu ID không tồn tại hoặc chính nó; thử sửa retry_of_job_id của J02 sau khi tạo. | Mỗi ca bị từ chối, chuỗi retry giữ nguyên. |
| DB-23 | Đặt processed_count=1 mà không tăng bộ đếm kết quả; ca riêng count âm, total thấp hơn processed, hoặc tổng resolution sai. | Mỗi ca bị từ chối, report không sai lệch. |
| DB-24 | Test DB sẽ rollback: total=4, processed=3, imported=2, duplicate=1, skipped=0, failed=0, resolved=1, unresolved=1, ambiguous=0. | Các phương trình count chấp nhận. Chỉ là test số học giả lập; không chứng minh import thật hoặc event/report M2. |
| DB-25 | Thử thêm data_state id=2, version âm, DELETE và TRUNCATE trong DB cô lập ở các ca riêng. | Mỗi ca bị từ chối, singleton và version không đổi. |
| DB-26 | Transaction cập nhật metadata Work liên quan + provenance, tăng version, sau đó cố ý vi phạm CHECK và rollback. So sánh bằng connection mới. | Work, evidence và version cũ đều được giữ nguyên. |
| DB-27 | Thực hiện mutation Work + evidence + increment hợp lệ trong cùng transaction; xác minh version và value. | Tăng đúng +1 cho thao tác này; commit đồng thời. Test tay ở DB không chứng minh Backend tự đảm bảo. |
| DB-28 | Tạo lại DB cô lập thứ hai từ lịch sử migration, inspect constraint/trigger và lặp các test âm trọng yếu. Đặt tên DB khác và chỉ chỉnh guard fixture có chủ đích nếu cần tải fixture. | Schema tái lập được, Custom SQL còn hiệu lực; ghi nhận mọi drift. |

## B. Integration và xử lý đồng thời — phần M1 sau

Các test thiết kế ngay nhưng chỉ chạy khi có Backend/Job Runner tương ứng. Tiếp tục dùng fixture cô lập.

| ID | Thao tác | Kết quả dự kiến |
|---|---|---|
| INT-01 | Qua API/service Express: tạo, lấy Work + Recording; DTO và role không hợp lệ. | Đầu vào lỗi bị chặn, thao tác hợp lệ trả relationship đúng, không lộ lỗi nội bộ nhạy cảm. |
| INT-02 | Service đổi field liên quan + evidence; gây lỗi trước increment hoặc sau write, thử field provenance ngoài allowlist. | Rollback đồng bộ; một thao tác hợp lệ tăng đúng một lần; field không hợp lệ bị từ chối. |
| INT-03 | Hai connection đồng thời cập nhật hai Catalog record khác nhau, cùng increment data_state một cách atomic. | Hai commit thành công đều được tính; version tăng +2, không mất lượt update. |
| INT-04 | Poll Job, sửa heartbeat/status; retry Job failed cùng type. | Không tăng Catalog version vì hoạt động kỹ thuật Job; retry tạo mới parent + subtype, giữ report cũ. |
| INT-05 | Hai runner cùng thử claim Job nặng (cùng Job rồi khác Job); mô phỏng gián đoạn và recovery được phép. | Tối đa một Job nặng toàn hệ thống chạy; không claim trùng; recovery/retry an toàn. Cơ chế claim/locking chi tiết ở M1 Task 5. |
| INT-06 | Backup DB test, restore sang DB cô lập khác, đối chiếu fixture/version và chạy integrity check; chặn runner cũ trước restore. | Dữ liệu phục hồi hợp lệ, Job cũ không publish được vào DB restore; ghi hành vi trigger/restore và quyền, không chỉ kiểm tra lệnh backup chạy. |
| INT-07 | Qua service thử sửa report đã kết thúc, role/source/JSON shape không hỗ trợ hoặc log token giả lập nhạy cảm. | Report được bảo vệ, validation và log phù hợp; không lộ token giả lập. |
| INT-08 | Trong lúc Job nặng giả lập chạy, gọi API cơ sở/health endpoint và đo khả năng phản hồi. | API vẫn phản hồi; ghi đo thực tế, không tự đặt SLA. |

## C. Các gate để đúng milestone

M2: Takeout thật, fingerprint/event identity, overlapping imports, dedup, partial import, event + report count + version trong cùng commit, privacy file thật. M3: input snapshot/version/stale profile, analysis subtype và audio subtype có điều kiện. Không coi những phần này đã được triển khai tại M1.

## Mẫu ghi kết quả khi chạy

| ID | Dự kiến | Thực tế | Pass/Fail/Blocked | Lỗi/bằng chứng | Phiên bản |
|---|---|---|---|---|---|
| | | Chưa chạy | Not run | | |

Kết quả Task 2.6 xác nhận phạm vi database foundation. Nghiệm thu M1 còn phụ thuộc vào các task tiếp theo.
