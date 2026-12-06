# Kiểm tra môi trường Warcraft III 1.31.1

Ngày 06/12/2026, múi giờ Việt Nam.

| Hạng mục | Kết quả trên máy |
| --- | --- |
| Hệ điều hành | Windows 11 Home Single Language, 64-bit, build 26300 |
| Bản cài mục tiêu | D:\Games\Warcraft-3-131 |
| Game x86 và x64 | Cả hai có FileVersion và ProductVersion 1.31.1.12164, Authenticode Valid, Blizzard Entertainment |
| Định danh ở menu x64 | 1.31.1.12164, bản dựng ngày 05/06/2019 |
| Locale | .build.info có một hàng Active=1, enUS text và enUS speech |
| CASC | Data\config, Data\data, Data\indices. Hai tệp data.000 và data.001 có tổng 1.807.650.586 byte. Có 32 tệp .idx. |
| MPQ | Không thấy archive .mpq độc lập trong thư mục cài. Map Warcraft III có thể là archive MPQ với đuôi .w3x hoặc .w3m. |
| Allow Local Files | HKCU\Software\Blizzard Entertainment\Warcraft III, DWORD=1 trước thử. |
| Đường dẫn override | Đã xác nhận root qua UI\FrameDef\GlobalStrings.fdf, Fonts\FRIZQT__.TTF và units\humanunitstrings.txt. |
| Mod có sẵn | Có font override, tài nguyên UI và texture, script rời và các thư mục Modules/Libraries. Chỉ font trùng với payload thử. |
| Các bản khác | Registry còn trỏ tới hai đường dẫn 1.27 không còn tồn tại. Dò ổ C/D thấy launcher cache Battle.net, không thấy executable game thứ hai. |

## Dấu vân tay trước khi cài

- x86\Warcraft III.exe — 9feab92f0d8898904122e25ac0ece42c2070ebd443e4716a62b4767b0f6d0d72
- x86_64\Warcraft III.exe — 0f82359f25b0c25fed3bd379c482bdd695636f16e064526c2943e453ff4e9aaf
- workspace/original-manifest.json lưu 2.752 hash của CASC, executable và các override/tệp liên quan. Kiểm thử gỡ đã so lại đủ 2.752 tệp.

## Font

| Font | Kết quả kiểm tra cmap NFC |
| --- | --- |
| Friz Quadrata TT từ CASC enUS | Thiếu 102 trong 147 ký tự kiểm tra, gồm Ă, ă, Đ, đ. |
| UTM Alexander rời, có trước khi cài | Đủ chữ tiếng Việt được kiểm tra, thiếu en dash U+2013. Đã được backup trước khi thay. |
| Alegreya Medium TTF tĩnh | Đủ 147 ký tự, có glyph advance dương. Đã thấy tiếng Việt có dấu trong menu và tooltip trận. |

Các vai trò MasterFont, MessageFont, ChatFont, EscMenuTextFont, InfoPanelTextFont và TextTagFont cùng tham chiếu Fonts\FRIZQT__.TTF trong ui/war3skins.txt của bản này. Alegreya Medium được cố định ở trọng số 500. Kiểm tra clipping và kerning toàn bộ giao diện còn chờ ma trận kiểm thử.

## Cấu trúc CASC quan sát được

CascLib liệt kê 65.132 mục có tên. Các profile tiếng Anh nằm dưới war3.w3mod:_locales/enus.w3mod. Cùng tồn tại dữ liệu gốc và _balance/custom_v0.w3mod, _balance/custom_v1.w3mod, _balance/melee_v0.w3mod, mỗi lớp có thể có mô tả gameplay khác nhau. Đã đọc 419 tệp ứng viên. Kho chứa 300 bản đồ .w3m/.w3x có tên CASC và báo có thể đọc. Bản đồ chỉ dùng để kiểm thử cục bộ.

[Blizzard — 1.31.1 Patch Notes](https://us.forums.blizzard.com/en/warcraft3/t/1-31-1-patch-notes/6290) · [Hive — Local Files](https://www.hiveworkshop.com/threads/local-files.330849/)
