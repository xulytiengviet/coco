# Breeze Studio · TTS tiếng Việt offline

[**Nghe thử 10 giọng**](https://xulytiengviet.github.io/coco/#giong-doc) · [**Tải Windows x64**](https://github.com/xulytiengviet/coco/releases/download/breeze-studio-v1.0.0/Breeze-Studio-Windows-x64.zip) · [Mã nguồn kèm mô hình](https://github.com/xulytiengviet/coco/releases/download/breeze-studio-v1.0.0/Breeze-Studio-Source.zip) · [Hướng dẫn và API](studio/README.md) · [SHA-256](https://github.com/xulytiengviet/coco/releases/download/breeze-studio-v1.0.0/SHA256SUMS.txt)

Breeze Studio là ứng dụng chạy trên PC, phát triển từ Bambu Breeze v1. Ứng dụng dùng CPU, không cần PyTorch, GPU hay kết nối mạng sau khi tải gói Windows.

![Phòng thu, trình phát WAV và tùy chỉnh giọng tiếng Việt](site/dashboard.png)

## Bắt đầu trên Windows 10/11 x64

1. Tải **Breeze-Studio-Windows-x64.zip** từ [Releases](https://github.com/xulytiengviet/coco/releases/tag/breeze-studio-v1.0.0) và giải nén toàn bộ.
2. Chạy `Breeze/START.bat`. Giữ cửa sổ máy chủ mở và vào http://127.0.0.1:8880/ nếu trình duyệt chưa tự mở.
3. Chọn An Nhiên, Nhật Minh, Hoàng Long hoặc một trong 7 giọng còn lại. Nhập nội dung, chỉnh tốc độ và khoảng nghỉ rồi bấm **Tạo giọng nói**.
4. Xuất WAV hoặc dùng lại bản thu từ lịch sử. Mở `CHECK.bat` để kiểm tra tài nguyên và đọc thử.

Gói Windows chưa ký số. Đã kiểm tra tổng hợp trên Linux và chạy gói Windows qua Wine. Chưa thử trên Windows vật lý.

## Thành phần

| Thành phần | Chức năng |
|---|---|
| [GitHub Pages](https://xulytiengviet.github.io/coco/) | Nghe mẫu, tải bộ cài di động, xem hướng dẫn và ví dụ tích hợp |
| [studio/](studio/) | Dashboard tiếng Việt, nhập TXT/MD, tối đa 20.000 ký tự mỗi lượt, lịch sử trên máy |
| [studio/speech.py](studio/speech.py) | Hai đồ thị `onnx/bambu_bert.onnx` và `onnx/bambu_synth.onnx`, 10 vector giọng, ONNX Runtime CPU |
| [studio/app.py](studio/app.py) | `GET /v1/voices` và `POST /v1/audio/speech` trên 127.0.0.1, WAV hoặc PCM 24 kHz mono |
| [studio/tools/quantize.py](studio/tools/quantize.py) | Lượng tử hóa INT8 hỗn hợp từ bản FP32 gốc. Hai đồ thị giảm từ 325,2 MB còn 83,6 MB. Một số phép tính dùng FP32 |

**Nếu dùng Git clone**, các tệp trọng số và Python Windows nằm trong gói phát hành. Tải **Breeze-Studio-Source.zip**, chép thư mục `Breeze/onnx` vào `studio/onnx`, rồi làm theo [hướng dẫn chạy mã nguồn](studio/README.md#bản-mã-nguồn). Gói Source code tự sinh của GitHub không có mô hình.

Để tự dựng cả hai ZIP từ thư mục gốc của kho, dùng môi trường ảo Python 3.12 mới trên Linux có Internet. Công cụ tải đúng hai tệp ONNX gốc nếu thiếu, kiểm tra hàm băm và chạy thử 10 giọng. Các gói đầu ra nằm trong `studio/dist/`.

```bash
python -m pip install -r studio/requirements.txt onnx==1.20.0
python -B studio/tools/package.py
```

[Giấy phép Apache 2.0](LICENSE) · [Nguồn và thay đổi](studio/NOTICE.txt) · [Tài liệu Bambu Breeze gốc](BAMBU.md)
