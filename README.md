# Warcraft III Vietnamese Patch

Bản thử nghiệm cho Warcraft III Classic **1.31.1.12164 enUS** trên Windows. Preview có 656 chuỗi đã kiểm tra cấu trúc và font Alegreya Medium. Trạng thái V1.0 được ghi trong [tiến độ](progress.json) và [báo cáo kiểm thử](docs/verification.md).

## Cài, kiểm tra và gỡ

Thoát Warcraft III trước khi đổi ngôn ngữ. Chạy PowerShell tại thư mục dự án. Trên máy đã triển khai, công cụ tự tìm bản game mục tiêu và payload preview đã được tạo ở **patch/preview**.

~~~powershell
.\install.ps1 -PatchPath patch/preview -ReplaceExisting
.\verify.ps1
.\switch-language.ps1 -Language en
.\switch-language.ps1 -Language vi -PatchPath patch/preview -ReplaceExisting
.\uninstall.ps1
~~~

Tham số -ReplaceExisting cho phép backup và thay tệp override trùng tên. Trên máy thử nghiệm, tệp trùng duy nhất là **Fonts\FRIZQT__.TTF**. Dùng -GamePath nếu thư mục game nằm ngoài các vị trí tự dò hoặc công cụ tìm thấy nhiều bản cài phù hợp.

Chạy **x86_64\Warcraft III.exe** trong bản game đã xác minh. Trạng thái backup nằm ở **backups/**. Lệnh gỡ so hash trước khi phục hồi và sẽ dừng nếu tệp override đã được sửa từ bên ngoài.

## Build từ dữ liệu cục bộ

Trên máy mới, cần Python 3.12 x64, Git, CMake và MinGW-w64 UCRT x64 trên PATH. Script chuẩn bị tải mã nguồn và gói phụ thuộc đã ghim phiên bản. Bản build đọc dữ liệu CASC của máy chạy.

~~~powershell
.\tools\prepare.ps1
.\build.ps1 -Preview
python -m unittest discover -s tests -v
python -m src.catalog
~~~

Thêm -Extract để trích lại từ CASC hoặc -WithoutFont để tạo payload thử nghiệm dùng font đang có. Khi đổi payload, gỡ bản đang hoạt động trước rồi cài bản mới.

## Tệp bàn giao

- [Kiểm tra môi trường](docs/environment-audit.md)
- [Đánh giá công cụ](docs/tool-assessment.md)
- [Báo cáo kiểm thử](docs/verification.md)
- [Danh sách công việc](TASKS.md)
- [Bàn giao phát triển](docs/HANDOFF.md)

Mã công cụ mang giấy phép trong LICENSE. Nội dung Warcraft III thuộc chủ sở hữu tương ứng. Font Alegreya mang giấy phép SIL OFL 1.1 và được lấy từ kho Google Fonts.
