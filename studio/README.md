# Breeze Studio • TTS tiếng Việt trên CPU

Bản chuyển thể độc lập từ [xulytiengviet/coco](https://github.com/xulytiengviet/coco). Gói có đúng hai mô hình của bambu-breeze-v1-onnx và 10 giọng tiếng Việt. Không cài PyTorch, không cần GPU, khóa API hay kết nối mạng khi chạy.

## Mở bản Windows x64

1. Chọn **Extract All** để giải nén toàn bộ ZIP vào thư mục có quyền ghi, chẳng hạn `D:\Breeze`. Không chạy từ trong trình xem ZIP.
2. Mở **START.bat** và giữ cửa sổ máy chủ. Trình duyệt sẽ mở http://127.0.0.1:8880/ sau khi nạp mô hình. Nếu không tự mở, dán địa chỉ vào Edge hoặc Chrome.
3. Bấm nút phát cạnh tên để nghe mẫu dựng sẵn. Chọn giọng, nhập văn bản và bấm **Tạo giọng nói** hoặc **Ctrl + Enter**. Chọn **Tải WAV** khi hoàn tất.
4. Để dừng, nhấn **Ctrl + C** trong cửa sổ máy chủ. Đóng thẻ trình duyệt vẫn giữ máy chủ chạy.

Dành cho Windows 10/11 x64. Bản Windows đã có Python 3.12.10 dạng nhúng và thư viện. Dành ít nhất 1 GB trống để giải nén và thử, nên có 8 GB RAM. Một phút WAV cần khoảng 2,88 MB. Gói chưa ký số. Kiểm tra mã SHA-256 của tệp ZIP bằng PowerShell với `Get-FileHash .\Breeze-Studio-Windows-x64.zip`.

**Tự kiểm tra** bằng cách mở CHECK.bat. Kết quả PASS xác nhận hàm băm tài nguyên, 10 mẫu, nhà cung cấp CPU và một lượt tổng hợp mới. Chạy `CHECK.bat --all` trong Command Prompt để đọc thử cả 10 giọng. Kiểm tra này chặn các thao tác kết nối và tra cứu tên miền qua socket Python. Có thể ngắt mạng trước khi chạy.

## Phòng thu

- Nhập tối đa 20.000 ký tự mỗi lần hoặc mở tệp TXT/MD UTF-8. Markdown được đọc như văn bản thuần. Nên tách theo chương cho sách dài.
- Tốc độ 0,7–1,4×. Nghỉ thêm 0–1.500 ms giữa các đoạn mà máy đã chia. Giọng có sẵn khoảng lặng tự nhiên. Máy có thể ghép câu ngắn và chia câu dài. Nên dùng câu đầy đủ có dấu, tránh đọc riêng 1–3 từ. Kiểm tra các tên riêng, chữ viết tắt và công thức trước khi xuất bản.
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

## Tích hợp trợ lý và trình đọc sách

Máy chủ dùng HTTP trên 127.0.0.1. Tất cả ứng dụng trên máy có thể gọi API, kể cả truy cập lịch sử qua các đường dẫn nội bộ của dashboard. Không chuyển tiếp cổng ra mạng công cộng. Không có xác thực hoặc CORS liên miền. Muốn tích hợp giao diện khác, gọi API từ backend trên cùng máy.

- `GET /v1/voices` trả về danh sách giọng.
- `POST /v1/audio/speech` nhận JSON. Trường bắt buộc duy nhất là `input`. Mặc định dùng An Nhiên, tốc độ 1, thêm 220 ms, xuất WAV. Tùy chọn `response_format` có thể là `pcm` cho PCM thô signed 16-bit little-endian, mono 24 kHz.
- Phản hồi đồng bộ, trả âm thanh sau khi kết xuất xong. API dùng tệp tạm tại máy và dọn khi trả kết quả, không ghi lịch sử. Với trợ lý, gửi lượt ngắn để giảm độ trễ. Máy xử lý tuần tự. Tối đa 12 yêu cầu đang chạy và chờ cộng lại. Mã 429 cho biết hàng đợi đã đầy.

Ví dụ Python không cần thư viện bổ sung

```python
import json, urllib.request
payload = dict(model="bambu-breeze-v1-onnx", voice="vi_nam1_bac",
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
- Mặc định dùng tối đa 4 luồng. Máy yếu có thể chạy `set BREEZE_THREADS=2` trong Command Prompt, sau đó chạy `START.bat` trong cùng cửa sổ. Đặt `BREEZE_DATA` thành đường dẫn thư mục khác để thay đổi nơi lưu bản thu.
- Khi lỗi thư viện, kiểm tra đã giải nén đầy đủ, dùng đúng Windows x64 và chạy CHECK.bat. Nếu có thông báo thiếu Visual C++, có thể dùng Microsoft Visual C++ Redistributable x64 từ Microsoft.
- Nếu chậm, thử 2 hoặc 4 luồng và chia bài ngắn hơn. Nếu thiếu dung lượng, dọn lịch sử sau khi sao lưu các bản cần giữ. Không ghi đè thư mục chứa dữ liệu cá nhân khi nâng cấp.

## Bản mã nguồn

Bản Source gồm mã, hai ONNX INT8, 10 vector, 10 WAV mẫu và giao diện. Bản này cần môi trường Python riêng. Có thể dùng Python 3.12 x64 trên Windows hoặc Linux, cài một lần trong môi trường ảo.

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

`speech.py` chia câu, chuẩn hóa tiếng Việt với sea-g2p, mã hóa token, nạp vector giọng 256 giá trị, gọi BERT và Synth chỉ với CPUExecutionProvider. Dữ liệu đầu ra được làm sạch ở hai đầu rồi nối thành một WAV. Không có mô hình khử nhiễu hoặc phụ thuộc máy chủ TTS bên ngoài.

| Tệp | FP32 gốc | Bản này |
|---|---:|---:|
| onnx/bambu_bert.onnx | 23.083.902 byte | 6.412.777 byte |
| onnx/bambu_synth.onnx | 302.118.894 byte | 77.156.110 byte |

Giảm 74,3% dung lượng hai đồ thị. Đây là INT8 hỗn hợp. ONNX Runtime lượng tử hóa động các phép nhân ma trận có trọng số và LSTM. Nhiều trọng số tích chập được lưu dưới dạng INT8 theo kênh rồi giải lượng tử để tính FP32. Không phải mọi toán tử đều dùng số nguyên. Dung lượng giảm không đảm bảo tốc độ hoặc mức dùng RAM giảm tương ứng. Chất giọng và thời lượng có thể khác bản FP32. Chưa đo WER cho phiên bản này.

Để tái tạo, dùng môi trường phát triển riêng với requirements.txt và `onnx==1.20.0`. Lấy đúng hai tệp FP32 trong [bản nguồn cố định](https://huggingface.co/Achilles822/bambu-breeze/tree/2f62f42fdd979fb9fce718de0e8fcafeee449056/onnx) vào thư mục fp32, chạy `python tools/quantize.py fp32 converted`. Công cụ kiểm tra SHA-256 đầu vào, sắp xếp lại phụ thuộc của vòng lặp và dùng ONNX checker trước khi ghi. Không cần thực hiện khi dùng gói có sẵn. Tệp assets.json chứa SHA-256 của các tài nguyên phát hành.

Xem LICENSE và NOTICE.txt để biết nguồn gốc, thay đổi và giấy phép.
