# Khai báo sử dụng AI

Bảng dưới đây ghi lại các phần có AI hỗ trợ trong dự án. Mỗi thành viên tự bổ sung dòng cho phần việc của mình và chịu trách nhiệm kiểm tra lại kết quả trước khi commit.

| Công cụ AI | Dùng cho phần việc nào | Ai kiểm tra lại | Kiểm tra bằng cách nào |
|---|---|---|---|
| ChatGPT/Claude | Soạn test `backend/tests/test_report_dates.py` và viết lại `README.md` đủ 8 mục | Hoàng Phước Minh | Đã đọc lại toàn bộ, chạy `python -m pytest backend/tests -q` được 17 passed; làm theo đúng các lệnh trong README để kiểm tra |
| ChatGPT/Claude | Rà soát cách trình bày bảng biến môi trường và liên kết CI trong README | Hoàng Phước Minh | Đối chiếu với `.env.example`, `docker-compose.yml` và trang GitHub Actions thật |
