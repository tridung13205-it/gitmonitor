# HƯỚNG DẪN TRIỂN KHAI CLOUD (DEPLOYMENT)

Dự án: Xây dựng hệ thống giám sát và phân tích hoạt động nhóm sinh viên trên GitHub  
Nhóm: 25 - Trường Đại học Thủ Dầu Một

## 0. TRẠNG THÁI TRIỂN KHAI

| Hạng mục | Trạng thái |
|----------|------------|
| Chạy local bằng Docker Compose | **Đã kiểm chứng** (frontend `http://localhost:3000`, backend `http://localhost:8000`) |
| Mã nguồn trên GitHub | **Đã đẩy** lên <https://github.com/tridung13205-it/gitmonitor>, nhánh `main` |
| CI: test backend, lint/build frontend và build Docker | **Đã chạy thành công** trên GitHub Actions (run `48112091645`) |
| Triển khai Cloud thật | **Chưa thực hiện** |
| Phương án miễn phí Render + Neon + Vercel | **Đã chuẩn bị hướng dẫn** (mục 2.1), chưa tạo tài khoản/triển khai |
| URL HTTPS công khai để nghiệm thu | **Chưa có** |

> Báo cáo và demo chỉ sử dụng địa chỉ local nêu trên. Không tuyên bố hệ thống đã
> được deploy Cloud khi chưa có URL HTTPS kiểm chứng. Khi có ngân sách/tài khoản
> Cloud, thực hiện theo các bước dưới đây rồi ghi lại URL thực tế vào bảng trên.

## 0.1. TĂNG HẠN MỨC GITHUB API BẰNG `GITHUB_TOKEN`

Hệ thống gọi GitHub REST API khi đồng bộ commit. Hạn mức mặc định:

| Trường hợp | Hạn mức |
|-----------|---------|
| Không có token (request ẩn danh theo IP) | **60 request/giờ** |
| Có token hợp lệ (request có xác thực) | **5.000 request/giờ** |

Token chỉ dùng ở **backend**. Không đặt token trong biến `NEXT_PUBLIC_*`, không
gửi token xuống trình duyệt và không commit token vào Git.

### Tạo token

Chọn một trong hai loại:

- **Fine-grained token (khuyến nghị):** GitHub → *Settings* → *Developer settings*
  → *Personal access tokens* → *Fine-grained tokens* → *Generate new token*.
  Chọn đúng repository cần đọc, cấp quyền **Contents: Read-only** và
  **Metadata: Read-only**. Với repository công khai, chỉ cần quyền đọc.
- **Classic token:** cùng màn hình, chọn *Tokens (classic)*. Với repository công
  khai chọn scope `public_repo`; với repository riêng tư chọn `repo`.

Đặt thời hạn sử dụng (ví dụ 90 ngày) và lưu token ngay sau khi tạo, vì GitHub chỉ
hiển thị token một lần.

### Cấu hình khi chạy local

Mở file `.env` ở thư mục gốc dự án và thêm dòng:

```dotenv
GITHUB_TOKEN=ghp_xxx_token_vua_tao
```

`.env` đã nằm trong `.gitignore`. Sau đó tạo lại container backend để nhận biến:

```powershell
docker compose up -d --force-recreate backend
docker compose exec backend python -c "from app.config import settings; print('token da nap' if settings.GITHUB_TOKEN else 'CHUA co token')"
```

Kiểm tra hạn mức thực tế (không in token ra màn hình):

```powershell
docker compose exec backend python -c "import httpx; from app.config import settings; r = httpx.get('https://api.github.com/rate_limit', headers={'Authorization': 'Bearer ' + settings.GITHUB_TOKEN}); print(r.json()['resources']['core'])"
```

Kết quả đúng phải có `limit` bằng `5000`. Nếu vẫn là `60`, token chưa được nạp
hoặc không hợp lệ.

> Có thể dùng nhanh token đang đăng nhập của GitHub CLI bằng `gh auth token` để
> ghi vào `.env`, nhưng cách này phụ thuộc phiên đăng nhập CLI. Token tạo riêng
> cho dự án vẫn ổn định hơn.
>
> Model dữ liệu có cột `access_token_encrypted` nhưng hiện **chưa có API/UI** cho
> người dùng lưu token riêng. Vì vậy hệ thống chỉ dùng `GITHUB_TOKEN` phía máy chủ.

## 1. TỔNG QUAN

Hệ thống được thiết kế để triển khai trên nền tảng Cloud với 3 dịch vụ chính:
- **Frontend**: Next.js (container)
- **Backend**: FastAPI (container)
- **Database**: PostgreSQL (managed on Cloud)

## 2. CÁC NỀN TẢNG CLOUD ĐỀ XUẤT

| Nền tảng | Ưu điểm | Phù hợp |
|----------|---------|---------|
| **Railway** | Hỗ trợ PostgreSQL, Docker và tên miền HTTPS | Dự án sinh viên, triển khai nhanh |
| **Render** | Hỗ trợ Docker, PostgreSQL managed và tên miền HTTPS | Dự án sinh viên, triển khai nhanh |
| **AWS** | Elastic Beanstalk + RDS, scalable cao | Doanh nghiệp, cần mở rộng |
| **Azure** | App Service + PostgreSQL Flexible Server | Doanh nghiệp, tích hợp hệ thống Microsoft |
| **GCP** | Cloud Run + Cloud SQL | Doanh nghiệp, tích hợp hệ thống Google |

**Khuyên dùng cho dự án này:** Railway hoặc Render. Kiểm tra giá và giới hạn của gói web/database trước khi tạo dịch vụ.

## 2.1. PHƯƠNG ÁN MIỄN PHÍ: RENDER + NEON + VERCEL

Đây là phương án **0 đồng**, không cần thẻ tín dụng, phù hợp để nghiệm thu đồ án.
Kiến trúc:

```text
Trình duyệt → Vercel (Next.js)  →  Render (FastAPI, Docker)  →  Neon (PostgreSQL)
              HTTPS                 HTTPS                        SSL
```

### Giới hạn cần biết (tham khảo tài liệu chính thức ngày 08/12/2026)

| Dịch vụ | Gói | Giới hạn chính |
|---------|-----|----------------|
| Vercel | Hobby | Miễn phí cho mục đích cá nhân/phi thương mại; build từ GitHub |
| Render | Free Web Service | 512 MB RAM, 0.1 CPU, 750 giờ/tháng; **ngủ sau 15 phút không có request**, đánh thức mất khoảng 1 phút; không có shell/disk |
| Neon | Free | 1 GB lưu trữ, 100 CU-giờ/tháng cho mỗi project; tự giảm về 0 khi không dùng |

Các giới hạn có thể thay đổi; kiểm tra lại trong dashboard trước khi báo cáo.
Không dùng Render Free Postgres cho đồ án dài ngày vì bản free **hết hạn sau 30
ngày** kể từ khi tạo. Neon không có giới hạn 30 ngày.

### Bước 0 — Đưa mã nguồn lên GitHub (đã hoàn tất)

Dự án đã được đẩy lên <https://github.com/tridung13205-it/gitmonitor>, nhánh `main`.
Render và Vercel có thể import repository này ngay. Nếu cần tạo lại ở tài khoản
khác, dùng lệnh:

```powershell
cd D:\DienToanDamMay\project
git init
git add .
git status                 # kiểm tra KHÔNG thấy .env trong danh sách
git commit -m "chore: khoi tao du an giam sat nhom GitHub"
gh repo create gitmonitor --public --source=. --remote=origin --push
```

Nếu muốn để repository riêng tư, thay `--public` bằng `--private`; Render và
Vercel vẫn kết nối được sau khi cấp quyền.

### Bước 1 — Tạo PostgreSQL trên Neon

1. Đăng ký tại <https://neon.com>, tạo project mới.
2. Chọn region gần Việt Nam, ví dụ **AWS ap-southeast-1 (Singapore)**.
3. Mở **Connection string** và lấy chuỗi **direct connection** (host **không** có
   chữ `-pooler`).
4. Đổi chuỗi sang dạng SQLAlchemy + asyncpg:

```text
Neon cấp:
postgresql://user:password@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require

Dùng cho backend:
postgresql+asyncpg://user:password@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?ssl=require
```

- Thay `postgresql://` bằng `postgresql+asyncpg://`.
- Thay `sslmode=require` bằng `ssl=require`.
- Bỏ các tham số không cần như `channel_binding=require`.
- Nếu mật khẩu có ký tự đặc biệt, phải URL-encode (ví dụ `@` thành `%40`).
- Dùng host direct, không dùng host `-pooler`, vì asyncpg dùng prepared statement
  và có thể lỗi với chế độ transaction pooling.

### Bước 2 — Triển khai backend trên Render

1. Đăng ký tại <https://render.com>, chọn **New → Web Service**.
2. Kết nối repository vừa tạo.
3. Cấu hình:
   - **Language/Runtime:** Docker
   - **Root Directory:** để trống (gốc repository)
   - **Dockerfile Path:** `backend/Dockerfile`
   - **Docker Build Context Directory:** `.`
   - **Instance Type:** Free
   - **Health Check Path:** `/health`
4. Thêm các biến môi trường:

| Biến | Giá trị |
|------|---------|
| `DATABASE_URL` | Chuỗi Neon đã đổi sang `postgresql+asyncpg://...?ssl=require` |
| `SECRET_KEY` | Chuỗi ngẫu nhiên, tạo bằng lệnh bên dưới |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | Khóa Fernet, tạo bằng lệnh bên dưới |
| `GITHUB_TOKEN` | Token GitHub ở mục 0.1 (không bắt buộc, nhưng nên có) |
| `TZ` | `Asia/Ho_Chi_Minh` |
| `ENV` | `production` |

Tạo giá trị bí mật trên máy local rồi dán vào Render:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
python -c "import base64, secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

5. Bấm **Create Web Service**, chờ build. Dockerfile backend cần build context là
   gốc repository vì có `COPY ./analysis ./analysis`.
6. Sau khi service chạy, mở `https://<ten-backend>.onrender.com/health`, phải thấy
   `{"status":"healthy"}`. Ghi lại URL HTTPS này.

Không đặt biến `PORT`; Render tự cấp và Dockerfile đã dùng `${PORT:-8000}`.

### Bước 3 — Triển khai frontend trên Vercel

1. Đăng ký tại <https://vercel.com> bằng tài khoản GitHub.
2. Chọn **Add New → Project**, import repository.
3. Cấu hình:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Next.js
   - **Build Command / Output:** để mặc định
4. Thêm biến môi trường:
   - `NEXT_PUBLIC_API_URL` = URL backend Render, **không thêm `/api`** và không có
     dấu `/` ở cuối, ví dụ `https://gitmonitor-backend.onrender.com`.
5. Bấm **Deploy**, chờ build xong và mở URL `https://<ten-frontend>.vercel.app`.

`NEXT_PUBLIC_API_URL` được nhúng vào mã lúc build. Nếu đổi URL backend, phải sửa
biến rồi **Redeploy** frontend, nếu không trình duyệt vẫn gọi URL cũ.

### Bước 4 — Kiểm thử sau triển khai

| Kiểm thử | Cách làm | Kết quả mong đợi |
|----------|----------|------------------|
| Backend sống | Mở `https://<backend>/health` | `{"status":"healthy"}` |
| Swagger | Mở `https://<backend>/docs` | Trang Swagger hiển thị |
| Đăng ký | Mở `https://<frontend>/register` | Tạo được tài khoản |
| Đăng nhập | Đăng nhập trên frontend | Vào trang tổng quan |
| Tạo nhóm/repo | Thêm 3 thành viên và repo demo | Lưu thành công |
| Đồng bộ | Bấm đồng bộ tuần 07–13/12/2026 | Có commit, đồ thị, chỉ số |
| Xuất CSV | Bấm xuất CSV | Tải file, tiếng Việt đúng |

Lần truy cập đầu sau khi service ngủ có thể chậm khoảng 1 phút. Đây là hành vi
của gói free, không phải lỗi. Frontend gọi thẳng backend qua HTTPS; CORS trong
`backend/app/main.py` đang cho phép mọi origin nên không cần cấu hình thêm.

### Lỗi thường gặp

| Hiện tượng | Nguyên nhân / cách xử lý |
|-----------|--------------------------|
| Backend deploy lỗi `COPY ./analysis` | Đặt sai Docker Build Context; phải là gốc repository `.` |
| `ssl required` hoặc lỗi kết nối Neon | Dùng `?ssl=require`, host direct, kiểm tra URL-encode mật khẩu |
| Trình duyệt báo lỗi mạng/CORS | `NEXT_PUBLIC_API_URL` sai hoặc thiếu `https://`; sửa rồi Redeploy |
| Đồng bộ báo hết hạn mức GitHub | Chưa nạp `GITHUB_TOKEN` trên Render hoặc token hết hạn |
| Trang tải chậm lần đầu | Render Free đang đánh thức; chờ khoảng 1 phút |
| Build frontend hết bộ nhớ | Kiểm tra lại cấu hình Vercel; không build frontend trên Render Free 512 MB |

### Phương án dự phòng: Railway

Nếu không muốn dùng 3 nền tảng, Railway Free cho **1 project, tối đa 3 service**,
tặng **5 USD tài nguyên/tháng**, service ngủ sau 5–10 phút không có traffic. Có thể
tạo backend, frontend và PostgreSQL trong cùng project, nhưng tổng tài nguyên có
thể vượt 5 USD nếu để chạy liên tục. Chỉ nên chọn khi đã quen dashboard Railway.

## 3. LƯU Ý QUAN TRỌNG VỀ BUILD CONTEXT

Backend import module `analysis/` nằm ngoài thư mục `backend/`. Vì vậy **không**
được build Docker với context là `backend/`; phải dùng context là thư mục gốc dự án:

```bash
docker build -f backend/Dockerfile -t gitmonitor-backend .
docker build -f frontend/Dockerfile \
  --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000 \
  -t gitmonitor-frontend ./frontend
```

Cấu hình dưới đây giả định `backend/`, `frontend/`, `analysis/` và `.github/`
nằm ngay dưới gốc repository GitHub (chính là thư mục chứa tài liệu này).
Container dùng `PORT` nếu nền tảng cung cấp; mặc định khi chạy local là `8000` cho
backend và `3000` cho frontend.

`NEXT_PUBLIC_API_URL` phải là URL HTTPS công khai của backend, **không thêm `/api`**,
ví dụ `https://gitmonitor-backend.up.railway.app`. Next.js ghi giá trị này vào mã
chạy trong trình duyệt khi build. Đặt biến trên dịch vụ frontend trước lần build đầu
tiên; nếu đổi URL, cần build/deploy lại frontend. Cả Railway và Render đều chuyển
biến này cho `ARG NEXT_PUBLIC_API_URL` trong Dockerfile.

## 4. CÁC BƯỚC TRIỂN KHAI

### Bước 1: Chuẩn bị repository GitHub

Đưa mã nguồn lên nhánh `main` với cấu trúc nêu ở mục 3. Để `.env` và các khóa
bí mật bên ngoài repository. Chọn **một** trong hai nền tảng dưới đây.

### Bước 2: Triển khai trên Railway.app

1. Trong [Railway](https://railway.com), tạo project và thêm **PostgreSQL**
   (New → Database → PostgreSQL).
2. Thêm service **Backend**, liên kết repository và nhánh `main`:
   - **Root Directory**: để trống (gốc repository).
   - Trong **Variables**, đặt `RAILWAY_DOCKERFILE_PATH=/backend/Dockerfile`
     và các biến backend ở bước 4. Lấy URL kết nối nội bộ từ PostgreSQL service.
   - Để trống **Start Command** để dùng `CMD` trong Dockerfile.
   - Đặt **Healthcheck Path** là `/health`. Sau khi backend chạy, vào
     **Settings → Networking → Public Networking → Generate Domain** để lấy URL HTTPS.
3. Thêm service **Frontend**, liên kết cùng repository và nhánh:
   - **Root Directory**: `/frontend`. Railway tự tìm `Dockerfile` ngay trong
     thư mục đó; không cần đặt `RAILWAY_DOCKERFILE_PATH` cho frontend.
   - Trong **Variables**, đặt `NEXT_PUBLIC_API_URL` theo URL HTTPS của backend.
   - Để trống **Start Command** và đặt **Healthcheck Path** là `/`.
     Sau khi frontend chạy, dùng **Generate Domain** để lấy URL HTTPS.
4. Nếu chọn cổng đích thủ công cho domain, đặt `PORT` tương ứng trên dịch vụ
   (ví dụ backend `8000`, frontend `3000`) và dùng cùng giá trị làm **Target Port**.

### Bước 3: Triển khai trên Render.com

1. Trong [Render](https://render.com), tạo **PostgreSQL** cùng khu vực với backend.
2. Tạo **Web Service** cho **Backend**, chọn repository, nhánh `main` và runtime
   **Docker**:
   - **Root Directory**: để trống; **Dockerfile Path**: `./backend/Dockerfile`;
     **Docker Build Context Directory**: `.`.
   - Thêm các biến backend ở bước 4; dùng **Internal Database URL** của PostgreSQL.
   - Để trống **Docker Command** và đặt **Health Check Path** là `/health`.
   - Mở URL `https://<backend>.onrender.com/health` sau khi Render báo service đã chạy.
3. Tạo **Web Service** cho **Frontend**, chọn cùng repository và nhánh, runtime **Docker**:
   - **Root Directory**: `frontend`; **Dockerfile Path**: `./Dockerfile`;
     **Docker Build Context Directory**: `.`. Hai đường dẫn này tính từ
     **Root Directory**.
   - Đặt `NEXT_PUBLIC_API_URL=https://<backend>.onrender.com`.
   - Để trống **Docker Command**, đặt **Health Check Path** là `/` và sử dụng URL
     HTTPS Render cấp cho frontend.

### Bước 4: Cấu hình biến môi trường bảo mật

Trong dashboard của từng dịch vụ, cấu hình các biến sau:

| Biến | Dịch vụ | Giá trị |
|------|---------|---------|
| `DATABASE_URL` | Backend | URL nội bộ do nền tảng cấp, thay phần đầu `postgresql://` hoặc `postgres://` bằng `postgresql+asyncpg://`; giữ nguyên thông tin kết nối đã mã hóa URL |
| `SECRET_KEY` | Backend | Chuỗi ngẫu nhiên để ký JWT; tạo bằng `python -c "import secrets; print(secrets.token_hex(32))"` |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | Backend | Khóa dạng Fernet; tạo bằng `python -c "import base64, secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"` |
| `GITHUB_TOKEN` | Backend | Token GitHub tùy chọn, dùng phía máy chủ để tăng hạn mức API |
| `TZ` | Backend | `Asia/Ho_Chi_Minh` |
| `ENV` | Backend | `production` |
| `NEXT_PUBLIC_API_URL` | Frontend | URL HTTPS công khai của backend, ví dụ `https://api.example.com` |

FastAPI tạo/cập nhật bảng khi khởi động. Tài khoản PostgreSQL trong `DATABASE_URL`
cần có quyền tạo và cập nhật các bảng đó.

### Bước 5: Cấu hình HTTPS và Domain

- Tên miền công khai do Railway hoặc Render cấp có HTTPS.
- Nếu dùng domain riêng, thêm CNAME/A record trong DNS và cấu hình trong Cloud dashboard.
- Đảm bảo tất cả API call từ frontend qua HTTPS.

### Bước 6: Cấu hình CI/CD (GitHub Actions)

Workflow [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) chạy
pytest backend, lint/build frontend và build cả hai Docker image trên PR vào `main`
và push lên `main`. Job sau chỉ chạy nếu job trước thành công; chỉ push image lên
GHCR khi push lên `main`. Nếu dùng image frontend từ GHCR ngoài môi trường local,
đặt biến repository `NEXT_PUBLIC_API_URL` trước khi chạy build.

Job `deploy` chỉ chạy khi push lên `main`, sau khi test/build thành công và
`ENABLE_CLOUD_DEPLOY=true`. Đặt các biến dưới đây trong **Settings → Secrets and
variables → Actions**; có thể lưu secret trong repository hoặc environment `production`.

| Tên | Loại | Mô tả |
|-----|------|-------|
| `ENABLE_CLOUD_DEPLOY` | Variable | Đặt `true` để bật job deploy |
| `CLOUD_PROVIDER` | Variable | `railway` hoặc `render` |
| `RAILWAY_TOKEN` | Secret | Project Token của Railway, tạo cho môi trường đích |
| `RAILWAY_BACKEND_SERVICE`, `RAILWAY_FRONTEND_SERVICE` | Variables | Tên hoặc ID của hai service Railway tương ứng |
| `RENDER_BACKEND_HOOK_URL`, `RENDER_FRONTEND_HOOK_URL` | Secrets | Deploy Hook URL riêng của mỗi Web Service Render đã liên kết repository |

Tắt auto-deploy trực tiếp từ GitHub của hai service trên nền tảng nếu dùng job này,
để mỗi bản triển khai đi qua CI. Railway CLI tải mã của commit đã kiểm tra lên
từng service; Render build lại commit đó theo tham số `ref` của hook. Với Render,
job xác nhận nền tảng chấp nhận yêu cầu; xem trạng thái triển khai và health check
trong dashboard để xác nhận cả hai service đã chạy.

## 5. KIỂM THỬ SAU KHI TRIỂN KHAI

Đăng ký tài khoản tại `https://<frontend-url>/register` trước khi đăng nhập.
Các API nhóm/repository yêu cầu `Authorization: Bearer <access_token>` của chủ nhóm.

| Kiểm thử | Endpoint / Hành động | Kết quả mong đợi |
|----------|---------------------|-----------------|
| Health check | `GET https://<backend-url>/health` | HTTP 200, `{"status": "healthy"}` |
| Swagger UI | `GET https://<backend-url>/docs` | Trang Swagger hiển thị |
| Đăng nhập | `POST https://<backend-url>/auth/login` | Trả về JWT token |
| Tạo nhóm | `POST https://<backend-url>/groups/` | Trả về group đã tạo |
| Đồng bộ repo | `POST https://<backend-url>/repositories/{id}/sync` với body `{"week_date":"2021-10-25"}` | JSON có `job_id` và `status: "started"` |
| Xem dashboard | `GET https://<frontend-url>/dashboard` | Trang dashboard hiển thị |
| Xuất CSV | `GET https://<backend-url>/repositories/{id}/export-csv?week_start=2021-10-25&week_end=2021-10-31` | File CSV tải về |
| Thời gian phản hồi | Dashboard load dưới 3 giây | < 3000ms |

## 6. MẪU GIÁ TRỊ CHO PRODUCTION

```bash
# Backend
DATABASE_URL=postgresql+asyncpg://app_user:strong-password@db-host:5432/gitmonitor
SECRET_KEY=your-super-secret-jwt-key-min-32-chars
GITHUB_TOKEN_ENCRYPTION_KEY=your-fernet-encryption-key-base64
GITHUB_TOKEN=ghp_your_token_if_needed
TZ=Asia/Ho_Chi_Minh
ENV=production

# Frontend (khi build)
NEXT_PUBLIC_API_URL=https://your-backend-domain.up.railway.app
```

## 7. ROLLBACK VÀ GIÁM SÁT

### Rollback
- Quay về bản triển khai trước của từng service từ lịch sử deploy trên dashboard.
- Xác nhận lại `/health` của backend và `/` của frontend. Việc rollback mã không
  tự khôi phục dữ liệu PostgreSQL.

### Giám sát
- Xem logs trên Cloud dashboard (Railway/Render cung cấp log real-time).
- Theo dõi CPU, RAM, disk usage.
- Cấu hình alert nếu service down (tùy chọn).

## 8. LỢI ÍCH KHI DÙNG DOCKER + CLOUD

- **Đồng nhất môi trường**: development và production dùng cùng Docker image.
- **Tiến trình đồng bộ**: cấu hình backend một replica, một worker. Tác vụ chạy
  trong tiến trình API; nếu khởi động lại giữa chừng, tuần đang xử lý chuyển sang
  thất bại để giảng viên đồng bộ lại.
- **Bảo mật**: HTTPS tự động, biến môi trường được quản lý riêng.
- **Khôi phục nhanh**: rollback về phiên bản trước trong vài phút.

---

**Lưu ý quan trọng:** Không bao giờ commit file `.env` chứa thông tin nhạy cảm (mật khẩu, token, khóa mã hóa) vào repository GitHub.
