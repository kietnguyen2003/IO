# Mô hình Input–Output Leontief cho nền kinh tế nhiều ngành

Ứng dụng tính sản lượng cần thiết của từng ngành khi nhu cầu cuối cùng thay đổi. Mô hình giải hệ **(I − A)X = B** với ma trận hệ số kỹ thuật A giữ cố định giữa hai kỳ.

Để xem phương trình, mã Python và kết quả từng bước, mở [Bai_thuc_hanh_IO.ipynb](Bai_thuc_hanh_IO.ipynb) trong Jupyter hoặc VS Code. Notebook đã lưu kết quả ví dụ.

## Chạy ứng dụng trên Windows

Giải nén toàn bộ thư mục **Code IO**. Cài Python 3.11 trở lên và mở PowerShell trong thư mục chứa `app.py`. Cần kết nối Internet khi cài thư viện lần đầu.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Chay_IO.bat
```

Những lần sau, nhấp đúp **Chay_IO.bat**. Truy cập [ứng dụng trên máy](http://127.0.0.1:8501) nếu trình duyệt chưa tự mở. Giữ cửa sổ lệnh mở trong lúc sử dụng. Nhấn Ctrl+C để dừng.

Trên macOS hoặc Linux, chạy các lệnh sau trong thư mục đã giải nén.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

## Chạy ví dụ và đối chiếu kết quả

1. Chọn **Ví dụ → 3 ngành · Bảng 3.1 và 3.2**. Trong bảng giao dịch, hàng là ngành cung cấp, cột là ngành sử dụng.

2. Ở **Kỳ cơ sở**, kiểm tra sản lượng ba ngành lần lượt là 200, 200 và 100.

3. Vào **Lập kế hoạch**, chọn **Kỳ kế hoạch 3.2**. Giữ nhu cầu cuối cùng 180, 150, 50, bỏ chọn **Giữ D kỳ cơ sở** và nhấn **Chạy mô phỏng**.

4. Mở **Ảnh hưởng giữa các ngành**. Tổng nhu cầu cuối cùng tăng 70 và nhu cầu trung gian tăng khoảng 46,3373. Tổng sản lượng tăng khoảng 116,3373.

5. Vào **Báo cáo** để xuất Excel, PDF hoặc lưu phương án dưới dạng JSON.

| Ngành | Sản lượng kỳ cơ sở | Sản lượng kỳ kế hoạch |
|---|---:|---:|
| Ngành 1 | 200 | 241,6337 |
| Ngành 2 | 200 | 237,2420 |
| Ngành 3 | 100 | 137,4616 |

Để dùng dữ liệu riêng, chọn **Nhập tay** hoặc **Tải tệp**. Mẫu Excel tiếng Việt có trong mục **Tải tệp**.

## Tổ chức mã nguồn

- `app.py`, `ui_inputs.py`, `ui_impacts.py`, `io_layout.css` và `.streamlit/` tạo giao diện.
- `io_model/` chứa các hàm kiểm tra dữ liệu, lập ma trận, giải hệ, phân tích ảnh hưởng và xuất báo cáo.
- `examples/` chứa ba bộ số liệu theo Bảng 3.1, kế hoạch 3.2, mục 3.3 và Bảng 4.1 của tài liệu *Mô hình Input–Output Leontief cho n ngành kinh tế* (2026). Số liệu Việt Nam năm 1989 dùng để minh họa.
- `tests/` chứa các bài kiểm thử tự động. `scripts/run_notebook.py` chạy lại các ô Python và cập nhật kết quả trong notebook.

## Kiểm tra trên Windows sau khi cài đặt

```powershell
& .\.venv\Scripts\python.exe -X utf8 -m io_model.cli simulate examples/report_3_1_and_3_2.json --scenario plan_3_2
& .\.venv\Scripts\python.exe -X utf8 -m pytest -q
```

Mô hình xác định sản lượng cân bằng. Nếu có thông tin về công suất, ứng dụng đối chiếu giới hạn sau khi giải. Tổng sản lượng bao gồm các giao dịch trung gian nên khác GDP.
# IO
