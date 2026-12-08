# PRODUCT BACKLOG (ƯU TIÊN MOSCOW)

## MUST (Phải có - Chức năng bắt buộc theo đề cương)
| ID | User Story | Ưu tiên | Ghi chú |
|----|------------|---------|---------|
| US-01 | Đăng nhập giảng viên | P0 | Foundation |
| US-02 | Khai báo nhóm và thành viên | P0 | Foundation |
| US-03 | Ánh xạ tài khoản GitHub | P0 | Cần cho FR-05, FR-07 |
| US-04 | Thêm repository GitHub | P0 | Cần cho FR-05 |
| US-05 | Đồng bộ dữ liệu GitHub | P0 | Core feature |
| US-06 | Thống kê hoạt động theo tuần | P0 | Core feature |
| US-07 | Đồ thị đồng sửa tệp + chỉ số NetworkX | P0 | Core feature, tiêu chí nghiên cứu |
| US-08 | Xuất bảng thống kê CSV | P0 | Chức năng bắt buộc trong đề cương |
| US-09 | Bảo mật và quyền truy cập | P0 | Bắt buộc |

## SHOULD (Nên có - Quan trọng nhưng có thể hoãn)
| ID | User Story | Ưu tiên | Ghi chú |
|----|------------|---------|---------|
| US-10 | Lọc thống kê theo khoảng thời gian tùy chỉnh | P1 | Nâng cấp từ US-06 |
| US-11 | Xem chi tiết commit của một thành viên trong tuần | P1 | Hỗ trợ tra cứu |

## COULD (Có thể có - Nếu còn thời gian)
| ID | User Story | Ưu tiên | Ghi chú |
|----|------------|---------|---------|
| US-12 | Giao diện dark mode | P2 | Thẩm mỹ |
| US-13 | Thông báo email khi đồng bộ xong | P2 | Tiện ích |
| US-14 | Xuất PDF báo cáo nhóm | P2 | Mở rộng từ US-08 |

## WON'T (Không làm trong khoảng thời gian này - theo giới hạn đề cương)
| ID | Tính năng | Lý do |
|----|-----------|-------|
| WN-01 | Phân tích chất lượng code bằng AI | Giới hạn trong đề cương |
| WN-02 | Thu thập Pull Request / Review | Giới hạn trong đề cương |
| WN-03 | Thông báo real-time | Giới hạn trong đề cương |
| WN-04 | Đánh giá tự động năng lực sinh viên / chấm điểm | Giới hạn trong đề cương |
| WN-05 | Phục vụ nhiều trường đại học | Giới hạn phạm vi nghiên cứu |
| WN-06 | Dùng Redis hoặc hàng đợi phân tán | MVP chưa cần |

**Tổng cộng:** 9 user stories MUST, 2 user stories SHOULD, 3 user stories COULD, 6 tính năng WON'T.
