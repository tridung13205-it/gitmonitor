# MÔ HÌNH TRIỂN KHẢI CLOUD

## 1. Tổng quan triển khai

```
+---------------------------------------------------------------+
|                     CLOUD PLATFORM                            |
|                                                               |
|  +---------------------+      HTTPS      +----------------+  |
|  |   Next.js Frontend  | <==============> |  FastAPI Backend |  |
|  | (Vercel/Railway/    |      JSON        |   (Container)  |  |
|  |  Render-like)       |                 +----------------+  |
|  +---------------------+                  |      |         |
|                                           |      |         |
|  +---------------------+                  v      v         |
|  |   PostgreSQL Managed| <=============== |  (Internal Network) |
|  |   (RDS / Cloud SQL  |                  +----------------+  |
|  |   / Railway PG)     |                                          |
|  +---------------------+                                          |
+---------------------------------------------------------------+
```

## 2. Docker services (docker-compose.local.yml)

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: app_user
      POSTGRES_PASSWORD: app_password
      POSTGRES_DB: gitmonitor
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql://app_user:app_password@db:5432/gitmonitor
      SECRET_KEY: ${SECRET_KEY}
      GITHUB_TOKEN_ENCRYPTION_KEY: ${ENC_KEY}
      TZ: Asia/Ho_Chi_Minh
    ports:
      - "8000:8000"
    depends_on:
      - db

  frontend:
    build: ./frontend
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000/api
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
```

## 3. Biến môi trường cần thiết (Production)

| Biến môi trường | Mô tả | Ví dụ |
|-----------------|-------|-------|
| `DATABASE_URL` | Chuỗi kết nối PostgreSQL managed | `postgresql://user:pass@host:5432/db` |
| `SECRET_KEY` | Khóa ký JWT | `random-string-32-chars` |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | Khóa mã hóa token GitHub | `fernet-key-base64` |
| `FRONTEND_URL` | URL frontend | `https://app.example.com` |
| `BACKEND_URL` | URL backend | `https://api.example.com` |
| `TZ` | Múi giờ hệ thống | `Asia/Ho_Chi_Minh` |
| `ENV` | Môi trường chạy | `production` |

## 4. CI/CD pipeline (GitHub Actions)

1. **Trigger:** Push vào nhánh `main`.
2. **Build:** Build Docker images cho backend và frontend.
3. **Test:** Chạy pytest (backend) và lint (frontend).
4. **Deploy:** Push image lên Container Registry, triển khai lên Cloud platform.
5. **Notify:** Gửi thông báo khi deployment thành công/thất bại.

## 5. Lưu ý bảo mật trong triển khai

- Không commit file `.env` chứa thông tin nhạy cảm vào repository.
- Token GitHub được mã hóa trước khi lưu vào CSDL.
- Truy cập API chỉ qua HTTPS.
- Giới hạn quyền truy cập CSDL chỉ từ backend service.
- Không lưu GitHub token trong log hoặc mã nguồn frontend.
