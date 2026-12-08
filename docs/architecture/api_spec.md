# API SPECIFICATION (FastAPI)

Base URL: `https://api.example.com/api`  
Xác thực: JWT (Bearer token) trong header `Authorization: Bearer <token>`

## 1. Xác thực (Auth)

| Method | Endpoint | Mô tả | Request Body | Response |
|--------|----------|-------|--------------|----------|
| POST | `/auth/register` | Đăng ký giảng viên | `{email, password, full_name}` | `{user_id, email}` |
| POST | `/auth/login` | Đăng nhập | `{email, password}` | `{access_token, token_type}` |
| POST | `/auth/logout` | Đăng xuất | - | `{message}` |

**Mã lỗi:** 400 (dữ liệu không hợp lệ), 401 (sai email/mật khẩu), 409 (email đã tồn tại), 500 (lỗi server).

---

## 2. Quản lý nhóm (Groups)

| Method | Endpoint | Mô tả | Request Body | Response |
|--------|----------|-------|--------------|----------|
| POST | `/groups` | Tạo nhóm mới | `{name}` | `{group_id, name, owner_user_id}` |
| GET | `/groups` | Danh sách nhóm của giảng viên | - | `[{id, name, member_count, created_at}]` |
| GET | `/groups/{id}` | Chi tiết nhóm | - | `{id, name, members: [...]}` |
| PUT | `/groups/{id}` | Cập nhật tên nhóm | `{name}` | `{id, name}` |
| DELETE | `/groups/{id}` | Xóa nhóm | - | `{message}` |

**Mã lỗi:** 401 (chưa đăng nhập), 403 (không phải chủ sở hữu nhóm), 404 (không tìm thấy nhóm), 400 (tên nhóm trùng).

---

## 3. Thành viên nhóm (Members)

| Method | Endpoint | Mô tả | Request Body | Response |
|--------|----------|-------|--------------|----------|
| POST | `/groups/{id}/members` | Thêm thành viên | `{full_name, mssv, class, github_username}` | `{member_id, ...}` |
| PUT | `/members/{member_id}` | Cập nhật thành viên | `{full_name, mssv, class, github_username}` | `{member_id, ...}` |
| DELETE | `/members/{member_id}` | Xóa thành viên | - | `{message}` |

**Mã lỗi:** 401, 403 (không quyền), 404 (không tìm thấy thành viên), 400 (github_username trùng trong nhóm).

---

## 4. Repository (Repositories)

| Method | Endpoint | Mô tả | Request Body | Response |
|--------|----------|-------|--------------|----------|
| POST | `/repositories` | Thêm repository GitHub | `{group_id, repo_url, is_private}` | `{repo_id, repo_url, sync_status}` |
| GET | `/repositories` | Danh sách repository của nhóm | `?group_id=` | `[{id, repo_url, sync_status, last_synced_at}]` |
| GET | `/repositories/{id}` | Chi tiết repository | - | `{id, repo_url, sync_status, ...}` |
| POST | `/repositories/{id}/sync` | Kích hoạt đồng bộ dữ liệu | - | `{job_id, status: "started"}` |
| GET | `/repositories/{id}/sync-status` | Xem trạng thái đồng bộ | - | `{status, last_synced_at, error_message}` |

**Mã lỗi:** 401, 403, 404, 422 (URL repository không hợp lệ), 502 (lỗi gọi GitHub API).

---

## 5. Thống kê & Đồ thị (Stats & Graph)

| Method | Endpoint | Mô tả | Query Params | Response |
|--------|----------|-------|--------------|----------|
| GET | `/repositories/{id}/stats` | Thống kê commit/tệp theo tuần, theo thành viên | `week_start`, `week_end` | `[{member_id, commit_count, file_changed_count}]` |
| GET | `/repositories/{id}/graph` | Dữ liệu đồ thị (nodes, edges) cho tuần | `week_start` | `{nodes: [...], edges: [...]}` |
| GET | `/repositories/{id}/metrics` | Degree Centrality, Betweenness Centrality | `week_start` | `[{member_id, degree_centrality, betweenness_centrality}]` |
| GET | `/repositories/{id}/export-csv` | Xuất bảng thống kê CSV | `week_start`, `week_end` | File CSV (attachment) |

**Mã lỗi:** 401, 403, 404, 400 (tham số tuần không hợp lệ), 500 (lỗi tính toán NetworkX).

---

## 6. Mã lỗi phổ biến

| Mã | Ý nghĩa | Khi nào xảy ra |
|----|---------|----------------|
| 400 | Bad Request | Thiếu trường bắt buộc, định dạng sai |
| 401 | Unauthorized | Chưa đăng nhập, token hết hạn |
| 403 | Forbidden | Không có quyền truy cập nhóm/repository |
| 404 | Not Found | Không tìm thấy nhóm/thành viên/repository |
| 422 | Unprocessable Entity | Lỗi validation (ví dụ: URL GitHub sai format) |
| 500 | Internal Server Error | Lỗi xử lý nội bộ backend |
| 502 | Bad Gateway | Lỗi khi gọi GitHub API (rate limit, token hết hạn, repo không tồn tại) |

---

## 7. Ví dụ payload

**GET /repositories/{id}/graph?week_start=2026-11-02**
```json
{
  "nodes": [
    {"id": 1, "label": "Nguyễn Văn A", "github_username": "nguva"},
    {"id": 2, "label": "Trần Thị B", "github_username": "thitb"}
  ],
  "edges": [
    {"source": 1, "target": 2, "weight": 3}
  ]
}
```

**GET /repositories/{id}/metrics?week_start=2026-11-02**
```json
[
  {"member_id": 1, "degree_centrality": 0.5, "betweenness_centrality": 0.2, "commit_count": 12, "file_changed_count": 8},
  {"member_id": 2, "degree_centrality": 0.5, "betweenness_centrality": 0.2, "commit_count": 5, "file_changed_count": 3}
]
```

**GET /repositories/{id}/export-csv?week_start=2026-11-02&week_end=2026-11-08**
```
Tuần,Nhóm,Repository,Thành viên,Số commit,Số tệp,Degree Centrality,Betweenness Centrality
2026-11-02,CNTT01,repo-x,Nguyễn Văn A,12,8,0.50,0.20
2026-11-02,CNTT01,repo-x,Trần Thị B,5,3,0.50,0.20
```
