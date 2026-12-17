# Coco Studio · TTS tiếng Việt offline

[**Nghe thử 35 giọng**](https://xulytiengviet.github.io/coco/#giong-doc) · [**Tải Windows x64**](https://github.com/xulytiengviet/coco/releases/download/coco-studio-v1.1.0/Coco-Studio-Windows-x64.zip) · [Mã nguồn kèm mô hình](https://github.com/xulytiengviet/coco/releases/download/coco-studio-v1.1.0/Coco-Studio-Source.zip) · [Hướng dẫn và API](studio/README.md) · [SHA-256](https://github.com/xulytiengviet/coco/releases/download/coco-studio-v1.1.0/SHA256SUMS.txt)

Coco Studio là ứng dụng chạy trên PC, với 10 giọng **Coco v1 ONNX** và 25 giọng **[VieNeu-TTS v3 Turbo](https://github.com/pnnbao97/VieNeu-TTS)**. Ứng dụng dùng CPU, không cần PyTorch, GPU hay kết nối mạng sau khi tải gói Windows.

![Phòng thu, trình phát WAV và tùy chỉnh giọng tiếng Việt](site/dashboard.png)

## Bắt đầu trên Windows 10/11 x64

1. Tải **Coco-Studio-Windows-x64.zip** từ [Releases](https://github.com/xulytiengviet/coco/releases/tag/coco-studio-v1.1.0) và giải nén toàn bộ.
2. Chạy `Coco/START.bat`. Giữ cửa sổ máy chủ mở và vào http://127.0.0.1:8880/ nếu trình duyệt chưa tự mở.
3. Chọn An Nhiên, Nhật Minh, Hoàng Long hoặc một trong 32 giọng còn lại. Nhập nội dung hoặc soạn hội thoại nhiều người trong cùng bộ giọng rồi bấm **Tạo giọng nói**.
4. Xuất WAV 24 kHz và phụ đề SRT theo đoạn hoặc dùng lại bản thu từ lịch sử. Mở `CHECK.bat` để kiểm tra tài nguyên và đọc thử. Dùng `CHECK.bat --all` để tổng hợp thử cả 35 giọng.

Gói Windows chưa ký số. Đã kiểm tra tổng hợp trên Linux và chạy gói Windows qua Wine. Chưa thử trên Windows vật lý.

## Âm thanh và phòng thu

Hai bộ giọng xuất WAV PCM16 mono 24 kHz. Phần mềm kiểm tra tín hiệu, rút ngắn khoảng lặng thừa, làm mượt biên và giới hạn đỉnh. Coco cho phép chỉnh tốc độ, VieNeu giữ 1×. Với số, tên riêng hoặc chữ viết tắt khó đọc, hãy thử viết theo cách phát âm và nghe lại trước khi xuất bản.

Phòng thu tham khảo cách tổ chức tính năng của [CIT Voice Studio](https://github.com/Cuongyd196/cit-voice-studio) cho việc chọn giọng, soạn hội thoại và quản lý bản thu. GitHub Pages phát các WAV mẫu. Máy tính của bạn thực hiện tổng hợp nội dung mới.

## Thành phần

| Thành phần | Chức năng |
|---|---|
| [GitHub Pages](https://xulytiengviet.github.io/coco/) | Nghe mẫu, tải bộ cài di động, xem hướng dẫn và ví dụ tích hợp |
| [studio/](studio/) | Dashboard tiếng Việt, nhập TXT/MD, tối đa 20.000 ký tự mỗi lượt, lịch sử trên máy |
| [studio/speech.py](studio/speech.py) | Hai đồ thị `onnx/bambu_bert.onnx` và `onnx/bambu_synth.onnx`, 10 vector giọng Coco, ONNX Runtime CPU |
| [VieNeu v3 Turbo](studio/engine/turbo/) | 25 giọng Bắc, Trung, Nam, ONNX FP32, bộ giải mã MOSS. Lọc và chuyển 48 kHz xuống 24 kHz bằng SoXR HQ |
| [studio/app.py](studio/app.py) | `GET /v1/voices` và `POST /v1/audio/speech` trên 127.0.0.1, WAV hoặc PCM 24 kHz mono |
| [studio/tools/quantize.py](studio/tools/quantize.py) | Trọng số Coco lượng tử hóa INT8 theo kênh. Hai đồ thị giảm từ 325,2 MB còn 83,2 MB. Tính toán FP32 để tránh bão hòa số trên CPU cũ |

**Nếu dùng Git clone**, các tệp trọng số và Python Windows nằm trong gói phát hành. Tải **Coco-Studio-Source.zip**, chép hai thư mục `Coco/onnx` và `Coco/turbo` vào `studio/`, rồi làm theo [hướng dẫn chạy mã nguồn](studio/README.md#bản-mã-nguồn). Gói Source code tự sinh của GitHub không có mô hình.

Để tự dựng cả hai ZIP từ thư mục gốc của kho, dùng môi trường ảo Python 3.12 mới trên Linux có Internet. Công cụ tải các tệp Coco, VieNeu và MOSS nếu thiếu, kiểm tra hàm băm và chạy thử 35 giọng. Các gói đầu ra nằm trong `studio/dist/`.

```bash
python -m pip install -r studio/requirements.txt onnx==1.20.0
python -B studio/tools/package.py
```

[Giấy phép Apache 2.0](LICENSE) · [Nguồn và thay đổi](studio/NOTICE.txt) · [Tài liệu Bambu Breeze gốc](BAMBU.md)
