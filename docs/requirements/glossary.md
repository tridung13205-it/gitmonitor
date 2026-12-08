# GLOSSARY (TẪM NGỮ)

| Thuật ngữ | Ý nghĩa trong dự án |
|-----------|---------------------|
| **Commit** | Một lần lưu thay đổi mã nguồn vào GitHub, bao gồm mã danh sách (SHA), tác giả, thời gian, thông điệp và danh sách tệp đã sửa. |
| **SHA** | Mã băm định danh duy nhất cho mỗi commit trên GitHub (ví dụ: a1b2c3d...). Dùng làm khóa để tránh trùng dữ liệu khi đồng bộ. |
| **Tác giả (Author)** | Người thực hiện commit, được ghi trong thông tin commit trên GitHub. |
| **Repository (Kho lưu trữ)** | Nơi chứa mã nguồn và lịch sử thay đổi của một dự án trên GitHub. |
| **Đồng sửa tệp (Co-editing / Co-changing)** | Hai thành viên cùng sửa ít nhất một tệp giống nhau trong một khoảng thời gian (≤7 ngày, cùng tuần). Biểu diễn bằng cạnh trong đồ thị. |
| **Node (Đỉnh)** | Một thành viên nhóm trong đồ thị phân tích. |
| **Cạnh (Edge)** | Mối quan hệ đồng sửa giữa hai thành viên. Trọng số cạnh = số tệp khác nhau cả hai sửa cùng trong tuần. |
| **Degree Centrality** | Chỉ số đo số lượng cạnh trực tiếp kết nối với một node. Càng cao = thành viên đó phối hợp với nhiều người khác. |
| **Betweenness Centrality** | Chỉ số đo mức độ một node nằm trên đường đi ngắn nhất giữa các cặp node khác. Càng cao = thành viên đóng vai trò "nền tảng" kết nối các thành viên khác. |
| **NetworkX** | Thư viện Python dùng để xây dựng và phân tích đồ thị, tính các chỉ số mạng như Degree Centrality, Betweenness Centrality. |
| **Múi giờ Asia/Ho_Chi_Minh** | Múi giờ UTC+7, dùng để chia tuần (Thứ Hai–Chủ Nhật) khi thống kê hoạt động commit. |
| **Tuần (Week)** | Khoảng thời gian từ Thứ Hai 00:00 đến Chủ Nhật 23:59 múi giờ Asia/Ho_Chi_Minh. |
| **MVP** | Minimum Viable Product – phiên bản sản phẩm cơ bản nhất chạy được, tập trung vào các chức năng bắt buộc trong đề cương. |
| **Cloud** | Nền tảng điện toán đám mây dùng để triển khai ứng dụng và cơ sở dữ liệu (PostgreSQL managed, Docker container). |
| **API Key / Token GitHub** | Mã thông báo dùng để xác thực khi gọi GitHub REST API. Lưu mã hóa phía server, không hiển thị trước mặt người dùng. |
| **Rate limit** | Giới hạn số lượng yêu cầu API GitHub trong một khoảng thời gian. Hệ thống cần xử lý phân trang và tránh vượt quá hạn mức. |
| **Xuất CSV** | Lưu bảng thống kê ra định dạng Comma-Separated Values để mở bằng Excel hoặc các công cụ phân tích dữ liệu khác. |
