# Hướng dẫn vận hành và trình diễn

## Chạy lần đầu trên Windows

Giải nén và chạy start.bat. Bản demo mặc định trên máy cục bộ tự tạo tài khoản khi toàn bộ cơ sở dữ liệu còn trống. Nếu muốn cài thủ công, mở PowerShell tại thư mục chứa run.py. Với bản demo sạch, chạy lần lượt các lệnh sau.

    python -m venv venv
    .\venv\Scripts\python.exe -m pip install -r requirements.txt
    .\venv\Scripts\python.exe run.py seed
    .\venv\Scripts\python.exe run.py all

Mở http://127.0.0.1:5000/login và http://127.0.0.1:5000/catalog. Tài khoản thử nghiệm là librarian / Lib@123 và admin / Admin@123. Lần sau có thể dùng start.bat. Bản demo chạy trên máy cục bộ. Tránh dùng tài khoản mẫu với dữ liệu thật.

## Dùng dữ liệu từ phiên bản ZIP cũ

Dừng tất cả tiến trình trước khi sao lưu cơ sở dữ liệu, kể cả tệp WAL nếu có. Dùng bản sao library_dev.db của phiên bản gốc và các tệp đi kèm trong thư mục chứa run.py, hoặc trỏ DEV_DATABASE_URL tới bản sao. Chạy run.py all, không chạy seed hoặc reset-seed trên dữ liệu đang dùng. Hàm create_all tạo thêm reader_verifications, fine_receipts, collection_notices, giữ lịch sử cũ. Báo cáo tách các khoản thu trước đây chưa có biên nhận. Không tự gán phương thức cho dữ liệu cũ.

Mở Hồ sơ độc giả, sửa từng thẻ đang hoạt động, bổ sung thông tin và đối chiếu lại trước khi tích xác minh. Hồ sơ chưa được đối chiếu vẫn trả sách và nộp phạt được. Các phiếu cũ giữ nguyên hạn đã cấp. Đây là quy trình cho SQLite theo cấu trúc trong ZIP, không phải bộ nâng cấp tự động cho cơ sở dữ liệu khác.

## Kịch bản trình diễn

1. Dùng tài khoản thủ thư tạo thẻ với mã trường, họ tên, số điện thoại, email, khoa và lớp đối với người học. Thử lưu khi chưa xác minh rồi đối chiếu và cấp thẻ. Mỗi lần lưu thẻ hoạt động đều cần xác nhận lại.
2. Tạo phiếu với sách thuộc khoa khác, hạn ban đầu 30 ngày. Sách do chính khoa đó phụ trách đến hạn cuối kỳ 30/6 hoặc 31/12. Đúng ngày cuối kỳ, hệ thống từ chối mượn mới sách cùng khoa. Hạn thẻ luôn giới hạn ngày trả. Sách chỉ đọc tại chỗ bị chặn.
3. Mở danh sách quá hạn, chọn một phiếu, nhận sách tại quầy. Trễ 10 ngày phát sinh 20.000 đồng. Nếu hỏng nặng, cộng 30% giá bìa làm tròn đến nghìn, tối thiểu 20.000 đồng. Thủ thư tăng lại tổng số bản và mở phục vụ sau khi sửa. Báo mất trừ một bản, thu giá bìa hoặc 50.000 đồng nếu thiếu giá, cộng phạt trễ. Không tự chuyển quá hạn sang mất.
4. Mở phiếu có nợ, chọn tiền mặt và nhập đúng số tiền thực nhận. Với chuyển khoản, độc giả tra cứu thẻ, chuyển riêng từng phiếu theo hướng dẫn. Nhân viên đối chiếu chủ tài khoản nhận, số tiền, nội dung và mã trên sao kê rồi xác nhận. Thử trùng mã hoặc sai số tiền. In phiếu và xem thống kê. Chưa hỗ trợ trả góp, hoàn tiền hoặc tự đối soát ngân hàng.
5. Đổi trạng thái người còn giữ sách sang Nghỉ học / thôi việc. Kiểm tra hủy giữ chỗ, chặn mượn, đặt, gia hạn, thanh lý và xóa hồ sơ có nghĩa vụ. Lọc Cần trường phối hợp, xuất CSV. Vẫn tiếp nhận trả và khoản thu. Chỉ quản trị viên được kích hoạt lại hồ sơ nghỉ học sau khi hết nghĩa vụ và có xác minh mới.
6. Thử đăng ký giữ sách hết bản. Khi trả, bản sách dành cho người đủ điều kiện đầu hàng chờ. Sau ngày hết hạn nhận, hệ thống chuyển bản sang người tiếp theo hoặc trả về kệ khi cập nhật danh sách. Có người đang chờ thì không gia hạn được.

## Cấu hình thực tế

Không cần .env khi chạy demo cục bộ. Muốn dùng .env, tạo theo .env.example và thay mọi giá trị khóa mẫu bằng các bí mật riêng. Hoàn thiện thông tin trước khi mở chức năng thật.

- BANK_NAME, BANK_ACCOUNT và BANK_OWNER là tài khoản nhận do trường cung cấp. BANK_QR_FILE là đường dẫn tương đối trong app/static, ví dụ img/qr-thu-vien.png. Chỉ dùng QR đã được trường xác nhận. QR tĩnh, người chuyển tự nhập số tiền và nội dung TV kèm mã phiếu. Không có khóa ngân hàng trong mã nguồn.
- MAIL_SERVER, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD và MAIL_DEFAULT_SENDER dùng cho SMTP có STARTTLS. SCHOOL_EMAIL là hộp thư do trường chỉ định. Không gửi dữ liệu mẫu tới địa chỉ thật.
- Xem trước bằng lệnh venv\Scripts\python.exe run.py reminders. Sau khi trường duyệt cấu hình và dữ liệu, có thể đặt lịch hằng ngày trong Task Scheduler với chương trình là đường dẫn tuyệt đối đến venv\Scripts\python.exe, đối số run.py reminders --send, thư mục làm việc là thư mục dự án. Mặc định chưa đặt lịch. Không gửi khi chỉ xem trước. Kiểm tra failed và nhật ký để xử lý lỗi. Mỗi mốc đã gửi được lưu theo phiếu, tách giai đoạn nợ sách và nợ tiền. Nếu lần đầu chạy đã qua ngày 7, chỉ gửi lời nhắc gần nhất. Báo trường sau 14 ngày hoặc ngay ở lượt chạy sau khi ghi nhận nghỉ học hay ngưng hoạt động. Email đã gửi chưa đồng nghĩa trường đã tiếp nhận.
- Hạn mức mặc định trong app/config.py là 5/7/10 cuốn đồng thời và 10/14/20 lượt mỗi tháng cho sinh viên, cao học, giảng viên. Các mốc kỳ giả định trong app/services/policy.py. Cần xác nhận quy chế thật, lịch kỳ, tên khoa và cập nhật nội dung giao diện khi đổi quy tắc.
- Hệ thống dựa trên thủ thư cập nhật tình trạng học tập, chưa kết nối cơ sở dữ liệu đào tạo. OPAC mẫu tra cứu bằng mã và email hoặc điện thoại, cần thay bằng đăng nhập trường hoặc xác thực mạnh hơn trước khi mở cho dữ liệu thật. Ưu tiên phân quyền truy cập và bảo vệ danh sách công nợ.

## Kiểm thử

    .\venv\Scripts\python.exe -m unittest -v
    .\venv\Scripts\python.exe smoke_soa.py

Bộ kiểm thử dùng dữ liệu tạm, chặn gửi email thật trong cấu hình testing. smoke_soa.py tạo bốn dịch vụ cục bộ trên cổng ngẫu nhiên và kiểm tra Gateway bằng Flask test client. Kiểm tra thu tiền là thao tác ghi nhận thử, không chuyển tiền. Chưa kiểm thử tải sản xuất.
