# GitHub Group Monitor

## Bài toán và sản phẩm

Giảng viên thường chỉ thấy sản phẩm cuối cùng của bài tập nhóm, khó biết trong tuần ai đã làm gì và bằng chứng nằm ở đâu. GitHub Group Monitor đọc các repository công khai, đồng bộ commit và tệp thay đổi theo từng tuần, rồi trình bày lại quá trình làm việc thay vì chỉ chấm kết quả cuối. Hệ thống trả lời ba câu hỏi: ai làm gì trong tuần, bằng chứng commit nào, và hai thành viên nào cùng sửa một tệp. Dashboard hiển thị thống kê theo người/ngày, danh sách commit kèm SHA, đồ thị đồng sửa tệp và các chỉ số mạng để minh hoạ mức độ phối hợp.

## Yêu cầu

- **Python 3.11** cho backend và phần phân tích.
- **Node.js 20** cho frontend Next.js.
- **Docker Desktop** nếu chạy bằng Docker Compose.
- **PostgreSQL 15** (Docker Compose đã cấu hình sẵn).
- Tài khoản **Render**, **Neon** và **Vercel** nếu muốn triển khai lên cloud.

## Cài đặt và chạy

### Cách 1 — Docker Compose

```bash
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Backend API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

### Cách 2 — Chạy trực tiếp

Backend (cổng 8000):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (cổng 3000):

```bash
cd frontend
npm ci
npm run dev
```

Sau khi chạy, mở <http://localhost:3000/register> để tạo tài khoản giảng viên rồi đăng nhập.

## Biến môi trường

Sao chép `.env.example` thành `.env` ở thư mục gốc rồi điền giá trị thật. **Không commit `.env`** hay bất kỳ khoá bí mật nào.

| Biến | Ý nghĩa | Ví dụ |
|---|---|---|
| `DATABASE_URL` | Chuỗi kết nối PostgreSQL cho SQLAlchemy async | `postgresql+asyncpg://app_user:app_password@db:5432/gitmonitor` |
| `SECRET_KEY` | Khoá ký JWT cho đăng nhập giảng viên | chuỗi ngẫu nhiên tối thiểu 32 ký tự |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | Khoá Fernet mã hoá GitHub token lưu trong DB | khoá base64 hợp lệ |
| `GITHUB_TOKEN` | Token GitHub phía máy chủ, không bắt buộc, dùng để tăng hạn mức API | `ghp_...` (để trống nếu không dùng) |
| `NEXT_PUBLIC_API_URL` | Gốc backend mà frontend gọi tới, không thêm `/api` | `http://localhost:8000` |

Ngoài ra có `TZ=Asia/Ho_Chi_Minh` và `ENV` trong `.env.example`. Frontend có thể dùng `frontend/.env.local.example` nếu chạy tách riêng.

## Chạy test

Backend dùng pytest. Chạy từ thư mục gốc repo (PowerShell):

```powershell
$env:PYTHONPATH="$PWD;$PWD\backend"
$env:SECRET_KEY="test-secret-key"
$env:GITHUB_TOKEN_ENCRYPTION_KEY="dGVzdC1rZXktbm90LWZvci1wcm9kdWN0aW9uLXVzZSE="
$env:DATABASE_URL="postgresql+asyncpg://app_user:app_password@localhost:5432/gitmonitor"
python -m pytest backend/tests -q
```

Trên Linux/macOS:

```bash
PYTHONPATH=.:backend SECRET_KEY=test-secret-key \
GITHUB_TOKEN_ENCRYPTION_KEY=dGVzdC1rZXktbm90LWZvci1wcm9kdWN0aW9uLXVzZSE= \
DATABASE_URL=postgresql+asyncpg://app_user:app_password@localhost:5432/gitmonitor \
python -m pytest backend/tests -q
```

Frontend:

```bash
cd frontend
npm ci
npm run test
```

Nếu `frontend/package.json` chưa có script `test` (phần frontend đang được bổ sung trong PR riêng), dùng `npm run lint` để kiểm tra tạm.

## Cấu trúc thư mục

```text
gitmonitor/
  backend/
    app/                  # FastAPI: auth, groups, members, repositories, sync, stats, graph, CSV
    tests/                # pytest: quy tắc đồ thị, centrality, lỗi GitHub API, biên tuần/múi giờ
    requirements.txt
    Dockerfile
  frontend/
    app/                  # Next.js App Router: login, register, dashboard, groups, repositories
    components/           # GraphVisualization (React Flow)
    package.json
    Dockerfile
  analysis/               # NetworkX: xây dựng đồ thị, tính centrality
  docs/                   # Yêu cầu, kiến trúc, API, sơ đồ triển khai
  .github/workflows/      # CI: test backend, lint/build/test frontend
  docker-compose.yml
  .env.example
```

## Thành viên và phần việc

| Họ tên | MSSV | Phần phụ trách |
|---|---|---|
| Nguyễn Võ Trí Dũng (Trưởng nhóm) | 2324802010181 | Backend / API / cloud |
| Lê Quốc Tính | 2324802010374 | Frontend / dashboard / đồ thị |
| Hoàng Phước Minh | 2324802010291 | Tài liệu / test / dữ liệu demo |

Giảng viên hướng dẫn: ThS. Nguyễn Đình Thọ — Trường Đại học Thủ Dầu Một.

## Liên kết

- Frontend: <https://gitmonitor-delta.vercel.app/>
- Backend health: <https://gitmonitor-backend.onrender.com/health>
- CI xanh gần nhất: <https://github.com/tridung13205-it/gitmonitor/actions/runs/48116120447>
- Mã nguồn: <https://github.com/tridung13205-it/gitmonitor>
