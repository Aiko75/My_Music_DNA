# My Music DNA — hướng dẫn cho coding agent

## Cách làm việc
- Nhân là Project Owner. Giải thích bằng tiếng Việt, ngắn gọn và theo tiến độ; mục tiêu là sản phẩm hoạt động **và** Nhân hiểu code đủ để duy trì.
- Làm việc trên repository local Windows, PowerShell, native localhost. Codex là coding agent chính; không mặc định cloud runtime giống laptop.
- Đọc `docs/M1-CHECKPOINT.md` để biết task đang hoạt động; `README.md` cho setup; `docs/m1-database-test-plan.md` khi kiểm thử database.
- Các bản thiết kế Project (Handbook, Roadmap, Architecture Decisions, Data Source Analysis, Database Design V2) thuộc HQ; nếu cần thay đổi baseline đã duyệt, giải thích blocker và trade-off rồi xin phê duyệt. Không tự thiết kế lại M0.
- Trước khi sửa, kiểm tra hiện trạng repo và môi trường. Chia theo task nhỏ, chỉ thay đổi phần thuộc scope, review diff, chạy kiểm thử phù hợp. Không tuyên bố đã chạy hoặc pass nếu không có kết quả thực.
- Khi cần lựa chọn quan trọng, giải thích đủ để Nhân quyết định; các quyết định ít rủi ro có thể gộp. Củng cố kiến thức khi đọc, sửa và debug code, không bắt học lý thuyết toàn bộ trước.
- Checkpoint & Resume (trial): ghi trạng thái, blocker, file thay đổi, test evidence, bước tiếp theo; không cần hoàn thành task đang dở trước khi quay lại gỡ blocker ưu tiên. Không tích lũy nhiều code chưa kiểm chứng.

## Ranh giới kỹ thuật và an toàn
- Theo phê duyệt 22/12/2026, backend nghiệp vụ chuyển sang FastAPI Modular Monolith feature-first, Python/SQLAlchemy/psycopg và Pydantic. PostgreSQL và Prisma Migrate giữ nguyên trong M1. Chỉ Backend sở hữu truy cập DB nghiệp vụ. Frontend dùng Next.js + TypeScript khi đến phạm vi đã duyệt.
- Express là mốc đối chiếu trong Task 3.7. Sau cutover chỉ vận hành FastAPI làm backend nghiệp vụ. Không dùng SQLAlchemy create_all hoặc Alembic để đổi schema trong M1.
- M1 chỉ foundation 11 thực thể logic, API cơ sở, integrity/runner/backup theo roadmap. Không tự triển khai importer thật, Classification, History, Preference, Analytics, Player, Recommendation, frontend hoàn chỉnh hoặc deployment sớm.
- Chỉ sử dụng dữ liệu giả lập, DB local cô lập. Không truy cập/đưa raw Takeout, lịch sử nghe, secret vào Git, log, request, hay agent context nếu không cần thiết. Không in nội dung .env/connection URL. Migration role tách runtime role. Không mở API ra mạng.
- Không reset/drop dữ liệu hiện hữu, thay đổi cấu hình toàn máy, tạo tài khoản/role có quyền cao, commit/push, publish hay deploy khi chưa được Nhân xác nhận riêng. Không tự lách check/constraint để test pass.
- Khi kết thúc một task, báo phần đã làm, kết quả kiểm chứng, giới hạn và checkpoint; chờ Nhân đồng ý trước khi mở task kế tiếp.

## Bắt đầu
Đọc docs/M1-CHECKPOINT.md trước khi tiếp tục. M1 đã kết thúc phát triển và chờ HQ nghiệm thu. Xem docs/M1-HQ-HANDOFF.md và docs/M1-UNDERSTANDING-REVIEW.md. Chưa mở M2 hoặc dùng dữ liệu thật.
