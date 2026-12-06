# Báo cáo kiểm thử

## Trạng thái V1.0

**CHƯA PHÁT HÀNH.** Preview có 656 trong 23.481 chuỗi nhận diện sơ bộ, qua kiểm tra cấu trúc. Có 12 bản ghi giữ nguyên có chủ đích và 4.222 trường tên riêng/phím tắt được bảo toàn. 86 trong 419 tệp đã được parser kiểm kê trường hiển thị. 124 tệp chờ xem xét, 191 tệp được xếp kỹ thuật và 18 tệp nằm ngoài phạm vi hoặc dành cho font. Các tỷ lệ chỉ tính trên phần đã nhận diện.

## Kiểm thử tự động

| Kiểm tra | Kết quả |
| --- | --- |
| Python unittest | 12/12 đạt |
| Round-trip trên preview | 656 chuỗi trong 11 tệp văn bản. Khôi phục chuỗi nguồn rồi so toàn bộ bytes từng tệp. |
| Unicode | UTF-8 và NFC, 147 ký tự tiếng Việt và dấu câu kiểm tra trong Alegreya Medium tĩnh. |
| Placeholder và dữ liệu kỹ thuật | Kiểm tra thứ tự token, mã màu, ký tự phím tắt đơn, phím F, escape, số, định dạng printf và tham chiếu đối tượng. Kiểm tra cả phần tệp nằm ngoài span dịch bằng round-trip. |
| Cài, xác minh, chạy lại, gỡ | Đã thực hiện trên bản mục tiêu. Có kiểm thử va chạm, sửa bên ngoài và đường dẫn sai với tệp thử. |
| Chuyển Việt/Anh | Thành công trên bản mục tiêu. Allow Local Files đã là DWORD=1 nên đợt thử không sửa Registry. |
| Build lại và hoàn nguyên | Hai lần build preview cho cùng SHA-256 của manifest. Sau khi gỡ preview, 2.752 tệp đã ghi nhận đều khớp. Game trở về tiếng Anh, font override gốc đã được khôi phục. |
| Bao phủ và thuật ngữ | Báo cáo đếm được từ catalog. Kiểm tra nghĩa, tiếng Anh sót và nhất quán ở mức 100% còn chờ. |

## Kiểm thử trực tiếp

| Màn hình hoặc thao tác | Quan sát |
| --- | --- |
| Menu và Cài đặt | Tiếng Việt có dấu hiển thị. Các phím O, S, G thực hiện đúng mục tương ứng. |
| Video | Quan sát chế độ toàn màn hình 1920×1080 và hộp thoại xác nhận ở 1280×720. Hộp thoại vừa khung và game tự hoàn nguyên về chế độ cửa sổ ban đầu. |
| Lobby | Game tự thoát khi mở Custom Game với chế độ tiếng Anh và bản thử đầu. Khi tạm đặt một bản đồ CASC ở thư mục Maps của game, khung sảnh và cài đặt nâng cao mở được, nhưng danh sách bản đồ và ô người chơi trống. Bản đồ tạm được dọn sau thử nghiệm. |
| Trận offline | Nạp trực tiếp Echo Isles bằng -loadfile, gồm cả bản trích từ CASC 1.31.1. Một lượt bản thử đi hết trận, đến bảng điểm và trở về menu. |
| Tòa Thị Chính | Tên đã dịch và sinh lực 1.500/1.500 khớp đối chứng. Tài nguyên đầu trận là 500 vàng, 150 gỗ và dân số 5/12 ở cả hai lần chạy. |
| Doanh Trại và Lính Bộ Binh | Tooltip có tiếng Việt và màu phím B. Xây tiêu 160 vàng và 60 gỗ. Phím F xếp hàng một đơn vị với 135 vàng và 2 dân số. |
| Đại Pháp Sư | Phím A triệu hồi tướng. Chức nghiệp đổi sang tiếng Việt. Tên riêng Andromath và Peril Spellbinder xuất hiện đúng ở hai lượt. |
| Kỹ năng và buff | Tooltip học Hào Quang Minh Triết hiện ba cấp có màu. Phím R học được, buff xuất hiện với tooltip tiếng Việt. |
| Vật phẩm | Cuộn Giấy Hồi Thành hiện tooltip và phím NumPad 7 trong túi đồ, còn một lượt dùng. |
| Nâng cấp | Tooltip Kiếm Tôi Sắt hiển thị phím S và giá 100 vàng, 50 gỗ. |
| Preview cuối | Nông Dân, Trạng thái, Miễn phí duy trì và hộp thoại Xác nhận thoát hiển thị trên Echo Isles từ CASC. |

Kiểm thử chạy x64. Cấu hình x86 với OpenGL cho cửa sổ đen trong lần kiểm tra. Chưa xác minh trọn ma trận phe, cửa hàng trung lập, save/load, replay, chiến thắng, LAN và Battle.net. Danh sách bản đồ sảnh là lỗi môi trường còn tồn tại và chưa xác định nguyên nhân.

## Bằng chứng

- [Menu chính](../screenshots/poc-main-menu.jpg), [tùy chọn](../screenshots/poc-options.jpg), [1920×1080](../screenshots/preview-1920x1080.jpg), [xác nhận 1280×720](../screenshots/preview-1280x720.jpg).
- [Tòa Thị Chính tiếng Anh](../screenshots/baseline-town-hall.jpg), [Tòa Thị Chính tiếng Việt](../screenshots/poc-town-hall.jpg), [tooltip Doanh Trại](../screenshots/poc-barracks-tooltip.jpg).
- [Đại Pháp Sư](../screenshots/poc-archmage.jpg), [kỹ năng](../screenshots/poc-ability.jpg), [buff](../screenshots/poc-buff.jpg), [vật phẩm](../screenshots/poc-item.jpg), [nâng cấp](../screenshots/poc-upgrade.jpg).
- [Nông Dân và thông tin trong trận](../screenshots/preview-peasant.jpg), [khung sảnh](../screenshots/preview-lobby.jpg).

Số liệu chi tiết có trong [coverage.json](../reports/coverage.json), [validation.json](../reports/validation.json) và [drafts.json](../reports/drafts.json).
