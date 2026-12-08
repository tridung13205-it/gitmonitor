# ACCEPTANCE CRITERIA (ĐIỀU KIỆN NHẬN THỰC)

## US-01: Đăng nhập giảng viên
- [ ] Có trang đăng nhập với trường email và mật khẩu.
- [ ] Đăng nhập thành công → chuyển đến dashboard tổng quan các nhóm do giảng viên quản lý.
- [ ] Sai email/mật khẩu → hiển thị thông báo lỗi rõ ràng ("Email hoặc mật khẩu không chính xác").
- [ ] Có nút "Đăng xuất" trên mọi trang sau khi đã đăng nhập.

## US-02: Khai báo nhóm và thành viên
- [ ] Giảng viên có thể tạo nhóm mới với tên nhóm duy nhất.
- [ ] Có thể thêm, sửa, xóa thành viên trong nhóm (họ tên, MSSV, lớp).
- [ ] Danh sách thành viên hiển thị đầy đủ thông tin đã nhập.
- [ ] Một thành viên có thể có MSSV trống (nếu chưa có), nhưng họ tên là bắt buộc.

## US-03: Ánh xạ tài khoản GitHub
- [ ] Có ô nhập username GitHub cho mỗi thành viên trong nhóm.
- [ ] Hiển thị trạng thái ánh xéche: "Đã kết nối" / "Chưa kết nối".
- [ ] Commit không xác định được tài khoản GitHub được nhóm vào danh mục "Không xác định".
- [ ] Không tự động gán commit cho sinh viên nếu không khớp username.

## US-04: Thêm repository GitHub
- [ ] Nhập URL repository (ví dụ: https://github.com/owner/repo).
- [ ] Hệ thống kiểm tra quyền truy cập repository trước khi lưu (trả về lỗi nếu không truy cập được).
- [ ] Hiển thị trạng thái repository: "Đang hoạt động" / "Lỗi truy cập".
- [ ] Một nhóm có thể có nhiều repository (theo đề cương: dự kiến 1 repository, nhưng hệ thống cho phép mở rộng).

## US-05: Đồng bộ dữ liệu GitHub
- [ ] Khi nhấn đồng bộ, hệ thống thu thập commit trên nhánh mặc định trong khoảng thời gian chọn.
- [ ] Mỗi commit lưu: repository, SHA, tác giả, thời gian commit, danh sách tệp thay đổi.
- [ ] Dùng khóa (repository_id, SHA) để tránh trùng bản ghi khi đồng bộ lại cùng dữ liệu.
- [ ] Xử lý phân trang của GitHub REST API.
- [ ] Hiển thị trạng thái đồng bộ: "Đang chạy" / "Thành công" / "Thất bại".
- [ ] Nếu GitHub trả lỗi rate limit hoặc token không hợp lệ → hiển thị thông báo lỗi phù hợp.

## US-06: Thống kê hoạt động theo tuần
- [ ] Chọn nhóm, repository, khoảng thời gian trên giao diện.
- [ ] Tuần tính từ Thứ Hai đến hết Chủ Nhật, múi giờ Asia/Ho_Chi_Minh.
- [ ] Bảng hiển thị: mỗi hàng là một thành viên, cột là số commit, số tệp duy nhất đã thay đổi trong tuần.
- [ ] Thành viên không có commit trong tuần vẫn xuất hiện trong bảng (số 0).

## US-07: Đồ thị đồng sửa tệp
- [ ] Node biểu diễn một thành viên nhóm.
- [ ] Cạnh giữa hai node nếu hai thành viên sửa cùng ít nhất 1 tệp và hai commit cách nhau không quá 7 ngày, cả hai commit thuộc tuần đang xét.
- [ ] Trọng số cạnh = số đường dẫn tệp khác nhau thỏa điều kiện (mỗi tệp tính 1 lần cho cặp trong một tuần).
- [ ] Toàn bộ thành viên được đưa vào đồ thị, kể cả thành viên không có cạnh (để tránh bỏ sót người ít hoạt động).
- [ ] Hiển thị Degree Centrality và Betweenness Centrality (tính trên đồ thị vô hướng không trọng số).
- [ ] Độ dày cạnh tương ứng với trọng số đồng sửa (chỉ dùng để hiển thị).

## US-08: Xuất bảng thống kê CSV
- [ ] Có nút "Xuất CSV" trên trang dashboard/thống kê.
- [ ] File CSV được tải về với định dạng UTF-8.
- [ ] File chứa các cột: tuần, nhóm, repository, thành viên, số commit, số tệp đã thay đổi, Degree Centrality, Betweenness Centrality.
- [ ] Dữ liệu xuất ra khớp với dữ liệu hiển thị trên dashboard.

## US-09: Bảo mật và quyền truy cập
- [ ] Truy cập hệ thống qua HTTPS.
- [ ] Mật khẩu người dùng được băm trước khi lưu vào CSDL.
- [ ] Token GitHub được mã hóa trước khi lưu vào CSDL, không ghi vào mã nguồn hoặc log.
- [ ] API kiểm tra quyền sở hữu nhóm: giảng viên A không thể xem/sửa dữ liệu của nhóm do giảng viên B quản lý.
- [ ] Chỉ sử dụng dữ liệu được phép truy cập; không công khai thông tin cá nhân trong báo cáo.
