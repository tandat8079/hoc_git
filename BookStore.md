# Phần 1:Thiết kế ma trận quyền lực
--Trong bài toán trên có 3 role USER(R), MANAGER(CRU), ADMIN(FULL)
    ý tưởng về phần phân quyền sẽ set 1 cho user, 2 cho manager, 3 cho admin dùng RoloCheck để quản lý
# Phần 2: Luồng vận hành đôi và điểm chết của phiên làm việc
-- Kiến thức áp dụng: Bước 5(JWT Structure), Bước 8 ( Cơ chế Dual token) và bước 14 (OAuth2 flow)
-- token: gồm có 2 phần đó là access token và refresh token
-- kịch bản 1: Khi access token hết hạn mà đang trong quá trình gọi api , khi đó sẽ trả về  401 , ngay lập tức refresh token được chìa ra để backend cấp lại một access token mới nagy lập tức và được dùng để tiếp tục gọi lại api đó mà người  dùng gần như không bị gián đoạn
-- Kịch bản 2: Khi refresh token cũng hết hạn thì lúc này bắt buộc người dùng phải quay lại trang login để đăng nhập lại


# Phần 3: Xử lý trạng thái active/lock
-- kiến thức áp dụng: Bước 10(Stateless Logout problem và Redis Store)
-- có một sự mâu thuẫn ở đây là do Stateless không tự lưu trạng thái nên khi set status nó chỉ bị khoá khi access token đã bị hết, nếu có kẻ vi phạm nó vẫn có thể gọi lại các API trong khoảng thời gian đó 
-- Ý tưởng giải quyết (Hybrid Architecture -- Kiến trúc lai)
    + Để xử lý việc lock tài khoản có hiệu lực ngay lập tức(Instant Evocation), chúng ta bắt buộc phải đưa ra một chút trạng thái(Stateful) và bộ gác cổng get_current_user của FastAPI
    + Khi một request API sách gửi lên, tầng Dependency xác thực sẽ thực hiện luồng 2 bước :
    * Bước 1:(kiểm tra toán học): Giải mã chữ ký số xem có bị thay đổi không có quá hạn hay không. Nếu qua vòng 1 -> lấy được username
    * Bước 2(Kiểm tra trạng thái thực tế): Cầm username này kiểm tra nhanh vào DB( hoặc tối ưu nhất là key trong một redis dạng user:status:username)
        + Nếu trạng thái là active thì cho đi tiếp
        + nếu trạng thái là lock -> ngay lập tức ném ra lỗi 401 Unauthorized kèm thông báo " Tài khoản của bạn đã bị khoá"
    ** Nhờ có bước này mà ngay cả khi token vẫn còn hạn thì nó cũng trở nên vô dụng

# Phần 4: Bản thiết kế các bước thực hiện(Step-by-Step BluePrint)
Bước 1: Thiết kế db và API Auth(/auth/register, /auth/login)
    + Thiết lập bảng user gồm các trường: username, hashed_password, role và status
    + Khi đăng nhập thành công : Trả về cặp đôi access token và refresh token. Đồng thời nạp trạng thái active của user đó vào Redis để phục vụ việc check nhanh sau này

Bước 2: Xây dựng bộ lọc trung tâm(DEPENDENCY PIPELINE)
    + Viết hàm get_current_user: Bóc tách JWT -> verify chữ ký -> quét trạng thái trong db/redis. Nếu status == "lock", chặn đứng và báo lỗi 401 ngay lập tức
    + Viết class RoleChecker: Nhận vào danh sách role được phép.Lấy thông tin từ get_current_user, kiểm tra nếu role không đủ thẩm quyền thì báo lỗi 403

Bước 3: Đóng hòm các API CRUD Book Store

