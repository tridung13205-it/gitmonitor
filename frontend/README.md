# Frontend - Next.js Dashboard

Thư mục này chứa giao diện người dùng cho hệ thống giám sát nhóm sinh viên trên GitHub.

## Cấu trúc
```
frontend/
  app/
    layout.tsx           # Root layout (bao bọc AuthProvider)
    page.tsx             # Trang chủ (landing)
    globals.css          # CSS toàn cục (Tailwind)
    login/
      page.tsx           # Đăng nhập giảng viên (JWT, localStorage)
    dashboard/
      page.tsx           # Dashboard tổng quan (thống kê, danh sách nhóm)
      [groupId]/
        page.tsx         # Dashboard chi tiết: stats, graph, metrics, CSV export
    groups/
      page.tsx           # Quản lý nhóm (tạo, xem, xóa thành viên)
    repositories/
      page.tsx           # Quản lý repository (thêm, đồng bộ GitHub)
  components/
    GraphVisualization.tsx  # React Flow - trực quan hóa đồ thị đồng sửa
  context/
    AuthContext.tsx      # Quản lý trạng thái auth (JWT, user)
  lib/
    api.ts               # Axios client + JWT interceptor + lỗi 401
    graph-view.ts        # Hàm thuần cho đồ thị (màu, độ dày, toạ độ, id cạnh)
    graph-view.test.ts   # Test Vitest cho graph-view
  package.json
  next.config.js
  tailwind.config.js
  postcss.config.js
  tsconfig.json
  vitest.config.ts
```

## Yêu cầu

- Node.js 22.12 trở lên (Next.js 16 và Vitest 5; CI/Docker dùng Node 22)
- npm 9 trở lên

## Cài đặt & chạy dev
```bash
cd frontend
npm ci
npm run dev
# Truy cập: http://localhost:3000
```

## Build & chạy production
```bash
cd frontend
npm ci
npm run build
npm run start
```

## Kiểm thử
```bash
cd frontend
npm run test
```

## Biến môi trường
- `NEXT_PUBLIC_API_URL`: địa chỉ backend mà trình duyệt gọi tới (ví dụ `http://localhost:8000`).
- Đặt trong `.env.local` khi chạy local; không commit tệp này.

> Quan trọng: biến `NEXT_PUBLIC_*` được **nhúng vào bundle lúc build**. Khi đổi
> `NEXT_PUBLIC_API_URL`, phải **build lại** (`npm run build`) rồi deploy lại; chỉ sửa
> biến môi trường trên server mà không build lại sẽ **không** có tác dụng.

## Deploy
- Bản deploy dùng backend FastAPI chạy trên Render; đặt `NEXT_PUBLIC_API_URL` bằng
  URL công khai của backend Render ở bước build.

## Lưu ý
- Cần backend đang chạy tại `http://localhost:8000`
- `npm ci` tự cài React Flow từ package `reactflow`.

## Trang web
| Đường dẫn | Mô tả |
|-----------|-------|
| `/` | Trang chủ |
| `/login` | Đăng nhập giảng viên |
| `/dashboard` | Tổng quan tất cả nhóm |
| `/groups` | Quản lý nhóm & thành viên |
| `/repositories` | Quản lý repository & đồng bộ GitHub |
| `/dashboard/[groupId]` | Chi tiết nhóm: stats, đồ thị, chỉ số, CSV |
