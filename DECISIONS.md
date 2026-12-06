# Quyết định kỹ thuật

## Override file rời ở root

Giữ ngôn ngữ CASC enUS. Bản thử nạp file rời bằng Allow Local Files đã bật sẵn. Các phép đối chứng nhà chính và menu xác nhận engine dùng đường dẫn logic ở root. Snapshot của mỗi lần cài lưu hash và bản sao các override trùng tên, cùng giá trị Registry trước khi cài.

## Xử lý văn bản theo vị trí

Công cụ chỉ thay vị trí chuỗi hiển thị đã nhận diện. Khi build, parser đọc lại payload rồi hoàn nguyên từng vị trí sang nguyên bản và so toàn bộ bytes. Phiên bản đầu tiên dùng StringList FDF và các profile TXT được kiểm tra. Parser có kiểm thử SYLK, nhưng các bảng dạng này còn cần duyệt cột hiển thị.

## Lớp CASC và nội dung dùng chung

Catalog giữ tên đầy đủ của mục CASC, hash, biến thể và ngữ cảnh. Bản thử chỉ build từ lớp enUS mặc định. Melee và Custom có thể chứa mô tả riêng, ví dụ các đơn vị được nâng cấp có thể khác giữa các lớp. Không suy rộng kết quả thử đường dẫn ra tất cả biến thể.

## Font và thuật ngữ

Alegreya Medium cho đủ 147 ký tự kiểm tra. Weight 500 giữ chữ nhỏ dễ đọc trên nền giao diện có hoa văn. Font rời ban đầu được sao lưu. Chức nghiệp dịch theo glossary; các trường Propernames giữ nguyên. Phím tắt một ký tự được đặt cuối nhãn khi nguyên âm hoặc chữ cái tương ứng khó dùng tự nhiên trong tiếng Việt.

## Nháp ngoại tuyến

Dùng OPUS-MT en→vi qua CTranslate2 để tiết kiệm thời gian lấy bản nháp. SQLite lưu mỗi nhóm và hash nguồn sau mỗi batch. Bản nháp cần rà nghĩa và biên tập, kể cả khi chuỗi đã giữ đúng placeholder. Các bản build chỉ dùng JSON đã biên tập trong translations/.
