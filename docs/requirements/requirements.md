# YÊU CẦU HỆ THỐNG
Dự án: Xây dựng hệ thống giám sát và phân tích hoạt động nhóm sinh viên trên nền tảng điện toán đám mây sử dụng GitHub API và NetworkX
Nhóm: 25 - Trường Đại học Thủ Dầu Một

## 1. Yêu cầu chức năng (Functional Requirements)

| ID | Yêu cầu | Mô tả chi tiết |
|----|---------|----------------|
| FR-01 | Đăng nhập giảng viên | Cho phép giảng viên đăng nhập bằng email và mật khẩu để truy cập hệ thống quản lý nhóm. |
| FR-02 | Khai báo nhóm | Giảng viên có thể tạo nhóm sinh viên, đặt tên nhóm, thêm/sửa/xóa thành viên (họ tên, MSSV, lớp). |
| FR-03 | Ánh xạ tài khoản GitHub | Giảng viên ánh xéche từng thành viên nhóm với username GitHub tương ứng để hệ thống biết commit nào thuộc ai. |
| FR-04 | Thêm repository GitHub | Giảng viên nhập URL repository GitHub của nhóm để hệ thống theo dõi. Hệ thống kiểm tra quyền truy cập trước khi lưu. |
| FR-05 | Đồng bộ dữ liệu GitHub | Hệ thống thu thập lịch sử commit trên nhánh mặc định: SHA, tác giả, thời gian, đường dẫn tệp thay đổi. Xử lý phân trang, tránh trùng bản ghi (repository + SHA). |
| FR-06 | Thống kê theo tuần | Tính tổng số commit, số tệp đã thay đổi của từng thành viên theo tuần (Thứ Hai–Chủ Nhật, múi giờ Asia/Ho_Chi_Minh). |
| FR-07 | Đồ thị đồng sửa tệp | Xây dựng đồ thị: node = thành viên, cạnh = 2 thành viên sửa cùng ≥1 tệp trong tuần, cách nhau ≤7 ngày. Trọng số cạnh = số tệp khác nhau. Tính Degree Centrality, Betweenness Centrality (NetworkX, đồ thị vô hướng không trọng số). |
| FR-08 | Xuất CSV | Cho phép xuất bảng thống kê (tuần, thành viên, số commit, số tệp, chỉ số đồ thị) ra file CSV. |
| FR-09 | Bảo mật & quyền truy cập | Token GitHub lưu phía server, mã hóa, không ghi log. Chỉ giảng viên sở hữu nhóm mới xem/sửa dữ liệu nhóm đó. Truy cập qua HTTPS. |

## 2. Yêu cầu phi chức năng (Non-Functional Requirements)

| ID | Yêu cầu | Mô tả |
|----|---------|-------|
| NFR-01 | Hiệu năng | Dashboard phản hồi dưới 3 giây với dữ liệu đã xử lý (quy mô thử nghiệm: 4–8 tuần, 3–5 nhóm). |
| NFR-02 | Bảo mật | Token GitHub được mã hóa trước khi lưu vào CSDL; không hiển thị token trong giao diện hoặc log. |
| NFR-03 | Khả năng mở rộng | Hỗ trợ 3–5 nhóm, mỗi nhóm 3–6 thành viên, 1 repository mỗi nhóm. |
| NFR-04 | Triển khai | Ứng dụng web trên Cloud, đóng gói bằng Docker, sử dụng PostgreSQL managed. |
| NFR-05 | Ngôn ngữ | Giao diện tiếng Việt. |

## 3. Giới hạn (được nêu trong đề cương)
- Không tự động chấm điểm hoặc kết luận năng lực sinh viên.
- Không phân tích chất lượng code bằng AI.
- Không thu thập Pull Request / Review.
- Không thông báo real-time.
- Không xuất PDF.
- Không phục vụ nhiều trường đại học cùng lúc.
- Không dùng Redis hoặc hệ thống hàng đợi phân tán (MVP).
