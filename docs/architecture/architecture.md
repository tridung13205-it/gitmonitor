# KIẾN TRÚC HỆ THỐNG

Dự án: Xây dựng hệ thống giám sát và phân tích hoạt động nhóm sinh viên trên nền tảng điện toán đám mây sử dụng GitHub API và NetworkX  
Nhóm: 25 - Trường Đại học Thủ Dầu Một

## 1. Tổng quan kiến trúc

Hệ thống tuân theo mô hình **3 lớp (client - server - database)** và được đóng gói dưới dạng các container Docker, triển khai trên nền tảng Cloud.

```
+----------------+      HTTPS      +----------------------+      +------------------+
|   Next.js FE   | <=============> |   FastAPI BE         | <==> |  PostgreSQL DB   |
|  (Cloud/       |      JSON       |  (Cloud/Container)   |      |  (Managed DB)    |
|   Vercel-like) |                 |                      |      |                  |
+----------------+                 +----------------------+      +------------------+
                                                                   ^
                                                                   |
                                                             +-----+-----+
                                                             | NetworkX  |
                                                             | (Python)  |
                                                             +-----------+
```

## 2. Thành phần chính

| Thành phần | Công nghệ | Vai trò |
|------------|-----------|---------|
| **Frontend** | Next.js (App Router), TypeScript, Tailwind CSS | Giao diện quản lý nhóm, repository, dashboard thống kê, trực quan hóa đồ thị, xuất CSV |
| **Backend** | FastAPI (Python), SQLAlchemy/AsyncPG | Xác thực, CRUD nhóm/thành viên/repository, tích hợp GitHub REST API, worker đồng bộ, API tính toán |
| **Cơ sở dữ liệu** | PostgreSQL (managed on Cloud) | Lưu user, nhóm, thành viên, repository, commit, file_change, graph_edge, metrics |
| **Phân tích đồ thị** | NetworkX (Python) | Xây dựng đồ thị đồng sửa, tính Degree Centrality, Betweenness Centrality |
| **Container** | Docker, Docker Compose | Đóng gói FE, BE, DB cho phát triển local và triển khai Cloud |
| **Triển khai** | Cloud platform + GitHub Actions | CI/CD, HTTPS, PostgreSQL managed, biến môi trường |

## 3. Luồng dữ liệu chính

### 3.1 Luồng đồng bộ GitHub
1. Giảng viên nhấn nút "Đồng bộ" trên giao diện Frontend.
2. Frontend gọi API `POST /api/repositories/{id}/sync`.
3. Backend gọi GitHub REST API: `GET /repos/{owner}/{repo}/commits` (xử lý phân trang).
4. Với mỗi commit: lưu vào bảng `commits` (nếu chưa tồn tại theo khóa `repository_id + sha`).
5. Gọi `GET /repos/{owner}/{repo}/commits/{sha}` để lấy danh sách tệp thay đổi → lưu vào `commit_files`.
6. Cập nhật trạng thái `repositories.sync_status` và `last_synced_at` trong CSDL.
7. Xử lý lỗi: token không hợp lệ (401), rate limit (403) → retry hoặc thông báo lỗi.

### 3.2 Luồng tính toán đồ thị (tuần)
1. Giảng viên chọn repository và tuần (Thứ Hai–Chủ Nhật, múi giờ Asia/Ho_Chi_Minh).
2. Backend lấy commit trong tuần, ánh xạ thành viên qua `github_username`.
3. Xây dựng cạnh: hai thành viên sửa cùng ≥1 tệp, cách nhau ≤7 ngày, cả hai commit thuộc tuần đang xét.
4. Trọng số cạnh = số đường dẫn tệp khác nhau thỏa điều kiện.
5. Tính Degree Centrality, Betweenness Centrality bằng NetworkX (đồ thị vô hướng không trọng số).
6. Lưu kết quả vào `graph_edges` và `member_metrics`.
7. Trả về Frontend để hiển thị dashboard.

## 4. Ràng buộc kiến trúc (MVP)

- Đồng bộ chạy nền ở mức **1 tiến trình**; trạng thái lưu trong database, có thể chạy lại khi lỗi.
- **Không dùng Redis** hoặc hệ thống hàng đợi phân tán trong MVP.
- Dashboard phản hồi **dưới 3 giây** với dữ liệu đã xử lý (quy mô thử nghiệm: 3–5 nhóm, 4–8 tuần).
- Đường dẫn tệp dùng làm định danh, **chưa nối lịch sử** sau khi đổi tên tệp.
- Đồ thị **vô hướng không trọng số** khi tính Betweenness Centrality (để đơn giản, dễ đối chiếu).
- Token GitHub lưu **phía server**, mã hóa, không ghi vào mã nguồn hoặc log.

## 5. Bảo mật

- Truy cập qua **HTTPS**.
- Mật khẩu người dùng được **băm** trước khi lưu vào CSDL.
- Token GitHub được **mã hóa** trước khi lưu vào CSDL.
- API kiểm tra **quyền sở hữu nhóm**: giảng viên A không thể xem/sửa dữ liệu nhóm do giảng viên B quản lý.
- Không công khai thông tin cá nhân trong báo cáo; chỉ hỗ trợ giảng viên nhận xét, không tự suy ra điểm số.
