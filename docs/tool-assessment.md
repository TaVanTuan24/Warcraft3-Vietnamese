# Đánh giá công cụ

| Công cụ | Kết quả |
| --- | --- |
| CascLib 3.0 | MIT, commit 4971d363e665551ac4142f541e5f2d71f1cda653. Build từ C/C++ bằng CMake/MinGW UCRT x64, dùng zlib đi kèm. Bản UNICODE nhận đường dẫn Unicode Windows, liệt kê TVFS và trích 419/419 tệp với CASC_STRICT_DATA_CHECK. Mã upstream cần thêm ws2_32 khi liên kết bằng MinGW. |
| StormLib v9.40 | MIT, commit 6bb1882bd00ddbc3729cac5dac0fda81a61e5514. Build CMake/MinGW, dùng zlib và bzip2 đi kèm. Đã đọc MPQ của Echo Isles để xem metadata, danh sách thành viên và JASS melee. Chứng thực chữ ký archive bản tải tham chiếu trả lỗi. Bản build đã thử dùng đường dẫn ANSI. |
| wc3-language-patcher | GPL-3.0. README hỗ trợ đích 1.30+ và nêu 1.31, dùng Python 3.12, PyQt5, PyOpenGL, NumPy và Pillow. Đã đọc mã đích CASC ở commit ac12582a892a78229357acaf960210d77804c91f để đối chiếu bố cục archive. Luồng chính phục hồi nội dung MPQ và có xử lý map, âm thanh. Chưa chạy công cụ hoặc kiểm tra runtime Unicode. |
| w3x2lni | GPL-3.0. Công cụ Lua cho lưu và chuyển đổi map, có submodule và quy trình build riêng. Giữ làm tài liệu tham chiếu định dạng. Chưa chạy để thử với 1.31.1 hoặc round-trip Unicode. |
| fontTools 4.59.2 | MIT. Wheel Python 3.12 Windows x64 ghim SHA-256, không có dependency tùy chọn. Đã đọc glyph, metrics và tạo Alegreya tĩnh trọng số 500. Bản build lặp lại sinh cùng hash. |
| CASCExplorer / CascView | Máy có CASCExplorer ở D:\Games\CASCExplorer. Dùng CascLib build từ mã nguồn để tự động hóa và kiểm soát phiên bản. Chưa chạy GUI hoặc dùng DLL có sẵn. |

[CascLib](https://github.com/ladislav-zezula/CascLib/tree/3.0) · [StormLib](https://github.com/ladislav-zezula/StormLib/tree/v9.40) · [wc3-language-patcher](https://github.com/MashiroW/wc3-language-patcher) · [w3x2lni](https://github.com/sumneko/w3x2lni) · [fontTools TTFont](https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html) · [Alegreya OFL](https://raw.githubusercontent.com/google/fonts/8a393fd49a71695db96d9ba4df0f897605f9b673/ofl/alegreya/OFL.txt)
