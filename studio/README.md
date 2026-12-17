# Coco Studio • TTS tiếng Việt trên CPU

Bản chuyển thể độc lập từ [xulytiengviet/coco](https://github.com/xulytiengviet/coco). Gói có 10 giọng Coco v1 ONNX và 25 giọng VieNeu-TTS v3 Turbo. Không cài PyTorch, không cần GPU, khóa API hay kết nối mạng khi chạy.

## Mở bản Windows x64

1. Chọn **Extract All** để giải nén toàn bộ ZIP vào thư mục có quyền ghi, chẳng hạn `D:\Coco`. Không chạy từ trong trình xem ZIP.
2. Mở **START.bat** và giữ cửa sổ máy chủ. Trình duyệt sẽ mở http://127.0.0.1:8880/ sau khi nạp mô hình. Nếu không tự mở, dán địa chỉ vào Edge hoặc Chrome.
3. Bấm nút phát cạnh tên để nghe mẫu dựng sẵn. Chọn giọng, nhập văn bản và bấm **Tạo giọng nói** hoặc **Ctrl + Enter**. Chọn **Tải WAV** khi hoàn tất.
4. Để dừng, nhấn **Ctrl + C** trong cửa sổ máy chủ. Đóng thẻ trình duyệt vẫn giữ máy chủ chạy.

Dành cho Windows 10/11 x64. Bản Windows đã có Python 3.12.10 dạng nhúng và thư viện. Dành ít nhất 3 GB trống để giải nén và thử, nên có 8 GB RAM. Một phút WAV cần khoảng 2,88 MB. Gói chưa ký số. Kiểm tra mã SHA-256 của tệp ZIP bằng PowerShell với `Get-FileHash .\Coco-Studio-Windows-x64.zip`.

**Tự kiểm tra** bằng cách mở CHECK.bat. Kết quả PASS xác nhận hàm băm tài nguyên, 35 mẫu, nhà cung cấp CPU và một lượt tổng hợp mới cho mỗi mô hình. Chạy `CHECK.bat --all` trong Command Prompt để đọc thử cả 35 giọng. Kiểm tra này chặn các thao tác kết nối và tra cứu tên miền qua socket Python. Có thể ngắt mạng trước khi chạy.

## Phòng thu

- Nhập tối đa 20.000 ký tự mỗi lần hoặc mở tệp TXT/MD UTF-8. Markdown được đọc như văn bản thuần. Nên tách theo chương cho sách dài.
- Coco có tốc độ 0,7–1,4×. VieNeu giữ tốc độ tự nhiên 1×. Nghỉ thêm 0–1.500 ms giữa các đoạn mà máy đã chia. Giọng có sẵn khoảng lặng tự nhiên. Máy có thể ghép câu ngắn và chia câu dài. Nên dùng câu đầy đủ có dấu, tránh đọc riêng 1–3 từ. Kiểm tra các tên riêng, chữ viết tắt và công thức trước khi xuất bản.
- Khi tạo, công việc dùng giọng và thông số tại thời điểm bấm nút. Thay đổi sau đó áp dụng cho lần tiếp theo. Hủy có hiệu lực sau đoạn đang xử lý.
- Bản nghe thử luôn dùng đoạn mẫu cố định. Bản thu vừa tạo nằm trong **Lịch sử**. Dùng biểu tượng bút để mở lại bản thảo, giọng và các thông số.
- Mỗi bản thu gồm WAV và JSON có văn bản trong `library`. Xóa trong lịch sử sẽ xóa cặp tệp này. Tệp đã tải sang nơi khác vẫn được giữ. Thư mục không mã hóa. Dùng thư mục riêng nếu văn bản nhạy cảm.
- Nên bắt đầu với An Nhiên, Nhật Minh hoặc Hoàng Long để làm nội dung. Đây là gợi ý lựa chọn, không phải xếp hạng chất lượng.

| Giọng | Vùng | Mã API |
|---|---|---|
| An Nhiên | Nữ miền Bắc | vi_nu2_bac |
| Nhật Minh | Nam miền Bắc | vi_nam1_bac |
| Hoàng Long | Nam miền Bắc | vi_nam10_bac |
| Bảo Ngọc | Nữ miền Bắc | vi_nu1_bac |
| Khánh Linh | Nữ miền Bắc | vi_nu4_bac |
| Tường Vy | Nữ miền Nam | vi_nu6_nam |
| Gia Huy | Nam miền Bắc | vi_nam2_bac |
| Thanh Phong | Nam miền Bắc | vi_nam4_bac |
| Anh Khoa | Nam miền Nam | vi_nam7_nam |
| Tuấn Kiệt | Nam miền Nam | vi_nam8_nam |

## VieNeu-TTS v3 Turbo và hội thoại

Chọn mô hình trên thanh công cụ. VieNeu nạp khi dùng lần đầu. Các thẻ [cười], [thở dài] và [hắng giọng] là tính năng thử nghiệm dành riêng cho VieNeu. Không nhập các thẻ này vào văn bản Coco.

Chọn **Hội thoại**, mở **Văn bản mẫu** hoặc bấm **Thêm vai** để viết mỗi lượt trên một dòng. Tên trước dấu hai chấm phải khớp tên giọng trong cùng mô hình. Ví dụ cho VieNeu

```text
Trúc Ly: Hôm nay chúng ta sẽ đi đâu?
Hải Đăng: Mình cùng đi dạo bên hồ nhé!
```

Khi tạo xong, tải WAV và phụ đề SRT. Thời gian SRT tính theo số mẫu thực tế của từng đoạn. Với VieNeu, chữ trong phụ đề có thể đã qua chuẩn hóa. Các bản thu từ phiên bản cũ chưa có mốc phụ đề. Khi nâng cấp, có thể sao chép thư mục library sang thư mục mới sau khi dừng máy chủ.

| Giọng VieNeu | Vùng | Mã API |
|---|---|---|
| Trúc Ly | Nữ, miền Bắc | vt_truc_ly |
| Hải Đăng | Nam, miền Bắc | vt_hai_dang |
| Thùy Dung | Nữ, miền Nam | vt_thuy_dung |
| Adam bựa | Nam, miền Bắc | vt_adam_bua |
| Thiện Minh | Nam, miền Bắc | vt_thien_minh |
| Mai Anh | Nữ, miền Bắc | vt_mai_anh |
| Thiền Tâm Đức | Nam, miền Bắc | vt_thien_tam_duc |
| Ngọc Huyền | Nữ, miền Bắc | vt_ngoc_huyen |
| Quang Sơn | Nam, miền Trung | vt_quang_son |
| Ngọc Trân | Nữ, miền Trung | vt_ngoc_tran |
| Minh Đức | Nam, miền Bắc | vt_minh_duc |
| Phạm Tuyên | Nam, miền Bắc | vt_pham_tuyen |
| Thái Sơn | Nam, miền Nam | vt_thai_son |
| Xuân Vĩnh | Nam, miền Bắc | vt_xuan_vinh |
| Thanh Bình | Nam, miền Bắc | vt_thanh_binh |
| Ngọc Linh | Nữ, miền Bắc | vt_ngoc_linh |
| Đoan Trang | Nữ, miền Bắc | vt_doan_trang |
| Thục Đoan | Nữ, miền Nam | vt_thuc_doan |
| Minh Triết | Nam, miền Nam | vt_minh_triet |
| Mỹ Duyên | Nữ, miền Nam | vt_my_duyen |
| Quỳnh Anh | Nữ, miền Bắc | vt_quynh_anh |
| Đức Trí | Nam, miền Nam | vt_duc_tri |
| Kim Thanh | Nữ, miền Nam | vt_kim_thanh |
| Adam | Nam, miền Nam | vt_adam |
| Quốc Tuấn | Nam, miền Bắc | vt_quoc_tuan |

## Tích hợp trợ lý và trình đọc sách

Máy chủ dùng HTTP trên 127.0.0.1. Tất cả ứng dụng trên máy có thể gọi API, kể cả truy cập lịch sử qua các đường dẫn nội bộ của dashboard. Không chuyển tiếp cổng ra mạng công cộng. Không có xác thực hoặc CORS liên miền. Muốn tích hợp giao diện khác, gọi API từ backend trên cùng máy.

- `GET /v1/voices` trả về danh sách giọng.
- `POST /v1/audio/speech` nhận JSON. Trường bắt buộc duy nhất là `input`. Mặc định dùng An Nhiên, tốc độ 1, thêm 220 ms, xuất WAV. Tùy chọn `response_format` có thể là `pcm` cho PCM thô signed 16-bit little-endian, mono 24 kHz.
- Phản hồi đồng bộ, trả âm thanh sau khi kết xuất xong. API dùng tệp tạm tại máy và dọn khi trả kết quả, không ghi lịch sử. Với trợ lý, gửi lượt ngắn để giảm độ trễ. Máy xử lý tuần tự. Tối đa 12 yêu cầu đang chạy và chờ cộng lại. Mã 429 cho biết hàng đợi đã đầy.

Chọn `model="vieneu-v3-turbo"` và `voice="vt_hai_dang"` cho VieNeu. Dùng `dialogue=True` với kịch bản nhiều giọng. Mã cũ `bambu-breeze-v1-onnx` vẫn hoạt động.

Ví dụ Python không cần thư viện bổ sung

```python
import json, urllib.request
payload = dict(model="coco-v1-onnx", voice="vi_nam1_bac",
               input="Xin chào bạn, đây là bản tin sáng nay.",
               speed=1.0, pause_ms=220, response_format="wav")
req = urllib.request.Request("http://127.0.0.1:8880/v1/audio/speech",
                             json.dumps(payload).encode(),
                             {"Content-Type": "application/json"})
with urllib.request.urlopen(req) as response, open("ban-tin.wav","wb") as f:
    f.write(response.read())
```

## Cấu hình và xử lý sự cố

- Nếu cổng bận, chạy `START.bat --port 8890` từ Command Prompt và dùng cổng mới cho API. Có thể thêm `--no-browser`.
- Mặc định dùng tối đa 4 luồng. Máy yếu có thể chạy `set COCO_THREADS=2` trong Command Prompt, sau đó chạy `START.bat` trong cùng cửa sổ. Đặt `COCO_DATA` thành đường dẫn thư mục khác để thay đổi nơi lưu bản thu.
- Khi lỗi thư viện, kiểm tra đã giải nén đầy đủ, dùng đúng Windows x64 và chạy CHECK.bat. Nếu có thông báo thiếu Visual C++, có thể dùng Microsoft Visual C++ Redistributable x64 từ Microsoft.
- Nếu chậm, thử 2 hoặc 4 luồng và chia bài ngắn hơn. Nếu thiếu dung lượng, dọn lịch sử sau khi sao lưu các bản cần giữ. Không ghi đè thư mục chứa dữ liệu cá nhân khi nâng cấp.

## Bản mã nguồn

Bản Source gồm mã, hai bộ mô hình ONNX, 35 giọng và 35 WAV mẫu và giao diện. Bản này cần môi trường Python riêng. Có thể dùng Python 3.12 x64 trên Windows hoặc Linux, cài một lần trong môi trường ảo.

```sh
python -m venv .venv
# Windows cmd
.venv\Scripts\activate.bat
# Trên Linux dùng lệnh sau thay cho dòng kích hoạt Windows
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -B verify.py --all
python -B app.py
```

Trên máy có Internet cùng hệ điều hành, kiến trúc và phiên bản Python, có thể chuẩn bị bằng `python -m pip download -r requirements.txt -d wheels`. Chép thư mục wheels sang máy offline rồi cài bằng `python -m pip install --no-index --find-links wheels -r requirements.txt`. Bản Windows có sẵn runtime không cần những bước này.

## Ghi chú kỹ thuật

- **Coco v1 ONNX** là bản chuyển thể Bambu Breeze. Hai tệp `onnx/bambu_bert.onnx` và `onnx/bambu_synth.onnx` chiếm 83,2 MB. Nén trọng số INT8 theo kênh rồi giải lượng tử về FP32 để tính toán, gồm cả LSTM. Cách này tránh đường tính U8S8 có nguy cơ bão hòa trên CPU cũ. Không cần VNNI. Chưa đo WER trên bộ dữ liệu chuẩn.
- **VieNeu-TTS v3 Turbo** chạy ONNX CPU FP32 và bộ giải mã MOSS. Âm thanh 48 kHz được lọc chống chồng phổ và chuyển xuống 24 kHz với SoXR HQ. Bản này dùng giọng có sẵn, không nhân bản giọng.
- Cả hai nhánh đều kiểm tra tín hiệu, rút bớt khoảng lặng thừa, làm mượt biên 5 ms và giới hạn đỉnh trước khi ghi WAV PCM16 mono. Với câu quá ngắn, hãy thử viết thành câu đầy đủ. Tên riêng và chữ viết tắt có thể cần viết theo cách đọc.
- Xem LICENSE và NOTICE.txt để biết nguồn và giấy phép. Dùng `assets.json` để kiểm tra tài nguyên đã đóng gói và `turbo-assets.json` để xem phiên bản và SHA-256 của các tệp VieNeu/MOSS.
