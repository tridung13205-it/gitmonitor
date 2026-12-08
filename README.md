# HỆ THỐNG GIÁM SÁT VÀ PHÂN TÍCH HOẠT ĐỘNG NHÓM SINH VIÊN TRÊN GITHUB

Đề tài cuối kỳ môn Điện toán đám mây – Nhóm 25  
Trường Đại học Thủ Dầu Một – Viện Công nghệ số  
Năm học 2026 - 2027

## Thành viên

1. Nguyễn Võ Trí Dũng (Trưởng nhóm) – 2324802010181 – D23CNTT04
2. Hoàng Phước Minh – 2324802010291 – D23CNTT04
3. Lê Quốc Tính – 2324802010374 – D23CNTT04

Giảng viên hướng dẫn: ThS. Nguyễn Đình Thọ

## Mục tiêu

Giúp giảng viên trả lời nhanh ba câu hỏi khi đánh giá bài tập nhóm trên GitHub:

- **Ai đã làm gì trong tuần?** – commit, thời điểm, tệp thay đổi, mã SHA có liên kết GitHub.
- **Bằng chứng nào chứng minh?** – thống kê commit/tệp theo từng thành viên và theo ngày.
- **Hai thành viên nào sửa cùng một tệp?** – đồ thị đồng sửa tệp, bấm vào cạnh để xem tên tệp chung.

Hệ thống chỉ đọc repository GitHub **công khai**, không cần token ở trình duyệt.
Hai chỉ số Degree/Betweenness Centrality chỉ phản ánh dấu vết sửa tệp trong tuần,
không dùng để kết luận ai làm tốt hơn ai.

## Kiến trúc và công nghệ

- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, React Flow
- **Backend**: FastAPI, Python 3.11, SQLAlchemy async
- **Cơ sở dữ liệu**: PostgreSQL 15
- **Phân tích đồ thị**: NetworkX (đồ thị vô hướng, không trọng số cho Betweenness)
- **Đóng gói**: Docker, Docker Compose
- **CI**: GitHub Actions (test backend, lint và build frontend thật)
- **Triển khai Cloud**: đã chuẩn bị cấu hình, **chưa triển khai thật** – xem `DEPLOYMENT.md`

## Chức năng chính

- Đăng ký/đăng nhập giảng viên bằng email và mật khẩu (JWT).
- Quản lý nhóm, thành viên (họ tên, MSSV, lớp, GitHub username); sửa ánh xạ username.
- Thêm repository GitHub công khai, chọn tuần cần đồng bộ (Thứ Hai – Chủ Nhật, `Asia/Ho_Chi_Minh`).
- Đồng bộ commit + tệp thay đổi, tự động chạy phân tích NetworkX sau khi đồng bộ.
- Trạng thái rõ ràng theo tuần: chưa đồng bộ, đang xử lý, lỗi, tuần rỗng, có commit
  nhưng chưa phân tích, có commit nhưng không có cặp sửa chung, sẵn sàng.
- Dashboard nhóm: thẻ tổng quan, biểu đồ hoạt động theo ngày, mục “Ai đã làm gì trong tuần?”,
  đồ thị đồng sửa bấm được, bảng chỉ số mạng.
- Xuất CSV có UTF-8 BOM để hiển thị tiếng Việt đúng trong Excel.

## Cấu trúc thư mục

```text
project/
  analysis/                 # NetworkX: xây dựng đồ thị, tính centrality
  backend/
    app/                    # FastAPI: auth, groups, members, repositories, sync, stats, graph, CSV
    tests/                  # pytest: quy tắc đồ thị, centrality, lỗi GitHub API
    Dockerfile
  frontend/
    app/                    # Next.js App Router: login, register, dashboard, groups, repositories
    components/             # GraphVisualization (React Flow)
    Dockerfile
  docs/                     # Yêu cầu, kiến trúc, API, kế hoạch
  docker-compose.yml
  DEPLOYMENT.md
  README.md
```

## Chạy local

Yêu cầu: Docker Desktop đang chạy.

```bash
cd project
docker compose up -d --build --wait
```

Truy cập:

- Frontend: <http://localhost:3000>
- Backend API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

Tạo tài khoản tại <http://localhost:3000/register>, sau đó đăng nhập.

### Biến môi trường

Sao chép `.env.example` thành `.env` nếu chưa có. Các biến chính:

```bash
DATABASE_URL=postgresql+asyncpg://app_user:app_password@db:5432/gitmonitor
SECRET_KEY=...
GITHUB_TOKEN_ENCRYPTION_KEY=...
GITHUB_TOKEN=            # tùy chọn, chỉ dùng phía máy chủ
NEXT_PUBLIC_API_URL=http://localhost:8000
TZ=Asia/Ho_Chi_Minh
```

`NEXT_PUBLIC_API_URL` là **gốc backend**, không thêm `/api`.

### Giới hạn GitHub API

Không cấu hình `GITHUB_TOKEN` thì GitHub chỉ cho 60 request/giờ cho mỗi IP.
Khi hết hạn mức, giao diện hiển thị lỗi kèm thời điểm thử lại. Có thể đặt
`GITHUB_TOKEN` trong `.env` phía máy chủ để tăng hạn mức.

## Quy trình demo trên giao diện

1. Đăng ký tài khoản giảng viên.
2. Vào **Quản lý nhóm** → tạo nhóm → thêm thành viên kèm GitHub username.
3. Vào **Repo** → chọn nhóm → thêm `https://github.com/pypa/sampleproject`.
4. Chọn tuần đồng bộ là một ngày trong tuần **25–31/10/2021**, bấm **Đồng bộ**.
5. Mở **Xem chi tiết**, chọn đúng tuần 2021-10-25:
   - thấy 3 commit và nội dung từng commit;
   - thấy 3 cặp sửa chung, bấm cạnh để xem `setup.py`;
   - thấy bảng chỉ số mạng;
   - bấm **Xuất CSV**.

## Kết quả nghiệm thu mẫu

Ca kiểm thử: `https://github.com/pypa/sampleproject`, tuần **25–31/10/2021**,
ba tài khoản `di`, `marcelm`, `Tazoeur`.

| Hạng mục | Kết quả thực tế |
|----------|-----------------|
| Commit trong tuần | 3 |
| Đỉnh (thành viên) | 3 |
| Cạnh (cặp sửa chung) | 3, mỗi cạnh weight = 1 |
| Tệp chung | `setup.py` |
| Degree centrality | 1.000 cho cả ba |
| Betweenness centrality | 0.000 cho cả ba |
| Đồng bộ lặp lại | Vẫn 3 commit, 3 cạnh và 3 dòng chỉ số; hai yêu cầu đồng thời trả `200` và `409` |
| Tuần 22–28/11/2021 | 1 commit, 0 cạnh; hiển thị trạng thái không có cặp sửa chung |
| Tuần 03–09/01/2000 | Đã đồng bộ, 0 commit |
| Quyền truy cập | Tài khoản khác nhận `403` khi xem dữ liệu hoặc yêu cầu đồng bộ |
| CSV | Có BOM UTF-8; kiểm tra giải mã đúng tiêu đề tiếng Việt |

Ba SHA thực tế: `d2bae02` (`di`), `091d322` (`Tazoeur`) và `3a83690` (`marcelm`).
Khi thêm một thành viên cô lập, ba thành viên còn lại có độ trung tâm bậc `0.6667`
sau khi lưu vào PostgreSQL. Bỏ ánh xạ `di` còn một cạnh; ánh xạ lại khôi phục ba cạnh.
Lần tải lại trang mẫu trên Docker Compose nhận đủ phản hồi API báo cáo sau khoảng
0,52 giây tính từ lúc điều hướng; đây là kết quả đo local cho một tuần dữ liệu.

Đồ thị chuỗi 4 đỉnh (a–b–c và d cô lập) cho kết quả: degree lần lượt
0.3333 / 0.6667 / 0.3333 / 0.0; betweenness của b = 0.3333; d = 0.0.
Đồ thị tam giác đầy đủ có degree = 1.0 và betweenness = 0.0 cho cả ba đỉnh.
Các kết quả này được kiểm tra tự động trong `backend/tests/`.

## Kiểm thử

Backend (trong container):

```bash
docker compose exec -T -u root backend sh -c "pip install -q pytest && PYTHONPATH=/app pytest tests -q"
```

Frontend:

```bash
cd frontend
npm ci
npm run lint
npm run build
```

## Tài liệu

- `DEPLOYMENT.md` – hướng dẫn triển khai Railway/Render và trạng thái thực tế.
- `docs/requirements/` – yêu cầu, user stories, acceptance criteria.
- `docs/architecture/` – kiến trúc, schema, API, sơ đồ triển khai.

## Liên hệ

Trưởng nhóm: Nguyễn Võ Trí Dũng – 0947407478 – 2324802010181@student.tdmu.edu.vn
