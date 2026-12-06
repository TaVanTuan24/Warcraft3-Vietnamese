# Bàn giao phát triển

## Điểm tiếp tục

1. Đọc progress.json, TASKS.md, docs/verification.md và reports/coverage.json.
2. Dùng workspace/archive-index.json, workspace/file-audit.json và workspace/strings.jsonl để tiếp tục kiểm kê và lấy ID từng chuỗi. Dữ liệu cục bộ đã trích ở workspace/extracted.
3. Bộ nhớ SQLite ở translation_memory/cache.sqlite3. Khóa là category và hash của văn bản nguồn. Dùng source_id trong bảng memory để đối chiếu ngữ cảnh trong catalog. Mỗi batch đã ghi transaction nên có thể chạy tiếp.
4. Tệp dịch biên tập trong translations/poc.json, translations/ui.json và translations/object-names.json dùng đường dẫn logic và StringList key, hoặc rawcode/field/slot. Tra glossary/en-vi.json trước khi rà.
5. Build preview, chạy test, xác minh menu và các biến thể balance thực tế. Chỉ là bản phát hành khi các mục trong TASKS.md đã đạt.

## Lệnh phục hồi pipeline

~~~powershell
.\tools\prepare.ps1
.\build.ps1 -Preview
python -m src.catalog --batch 100 --category UI
.\tools\prepare-drafts.ps1
$env:PYTHONPATH = (Resolve-Path workspace/mt-deps).Path
python -m src.drafts
python -m unittest discover -s tests -v
~~~

Có thể thêm --device cuda --cuda-dlls workspace/cuda12 --beam 2 nếu CUDA 12 x64 cục bộ có sẵn. Trên máy này, các DLL toán học được lấy từ manifest CUDA 12.8.1 của NVIDIA và dùng trong tiến trình dịch nháp. Không có cài đặt CUDA toàn máy từ dự án.

Gói toolkit gồm mã, hướng dẫn, glossary và bản dịch đã biên tập. CASC, map, font của máy, bản cache chứa chuỗi nguồn và payload tạo từ CASC ở workspace địa phương. Stock Echo Isles dùng để kiểm thử nằm tại workspace/native-map/(2)EchoIsles.w3x, hash 5652D01937EF326C68D50AAECE2BB5553C60190DA7187DA8B49130F027B7EDE4.

## Trường hợp cần rà tiếp

- Locale enUS cục bộ có các lớp balance riêng. Xác minh nguyên liệu chính xác trước khi dùng lại bản dịch của một tooltip khác lớp.
- Mở rộng parser/classifier đối với các chuỗi rời, trường SLK còn chờ, nhãn dựng trong frame, mô tả campaign selection và giới hạn game UI.
- Root Maps có thể ảnh hưởng đến cách sảnh khởi tạo. Môi trường tài liệu Windows hiện dùng thư mục OneDrive dạng reparse point. Thử tạo thư mục QA tại đây trả lỗi hệ thống. Chưa đủ bằng chứng xác định quan hệ nhân quả.

[CTranslate2](https://opennmt.net/CTranslate2/python/ctranslate2.Translator.html) · [Helsinki-NLP OPUS-MT en–vi](https://huggingface.co/Helsinki-NLP/opus-mt-en-vi) · [Bản chuyển đổi OPUS-MT](https://huggingface.co/Unbakedcookie/live-translator-models)
