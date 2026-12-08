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
  package.json
  next.config.js
  tailwind.config.js
  postcss.config.js
  tsconfig.json
```

## Cách chạy
```bash
cd D:\DienToanDamMay\project\frontend
npm install
npm run dev
# Truy cập: http://localhost:3000
```

## Lưu ý
- Cần backend đang chạy tại `http://localhost:8000`
- Cấu hình `NEXT_PUBLIC_API_URL` trong `.env.local` nếu backend khác host
- `npm install` tự cài React Flow từ package `reactflow`.

## Trang web
| Đường dẫn | Mô tả |
|-----------|-------|
| `/` | Trang chủ |
| `/login` | Đăng nhập giảng viên |
| `/dashboard` | Tổng quan tất cả nhóm |
| `/groups` | Quản lý nhóm & thành viên |
| `/repositories` | Quản lý repository & đồng bộ GitHub |
| `/dashboard/[groupId]` | Chi tiết nhóm: stats, đồ thị, chỉ số, CSV |
