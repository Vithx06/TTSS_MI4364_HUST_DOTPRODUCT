# Hướng dẫn chạy script

Mở terminal tại thư mục gốc của dự án. Cần Python 3 và g++ hỗ trợ OpenMP.
Để vẽ biểu đồ, cài Matplotlib bằng `python -m pip install matplotlib`.

Chạy toàn bộ bằng `python scripts/run.py all` hoặc chọn từng lệnh bên dưới.

| Lệnh | Chức năng |
|---|---|
| `python scripts/run.py test` | Kiểm thử cả ba thuật toán |
| `python scripts/run.py test seq` | Kiểm thử tuần tự |
| `python scripts/run.py test reduction` | Kiểm thử Reduction |
| `python scripts/run.py test blocks` | Kiểm thử chia khối |
| `python scripts/run.py bench` | Đo hiệu năng theo kích thước dữ liệu và số luồng, gồm I/O. Lưu CSV và vẽ 3 hình |
| `python scripts/run.py cores` | Đo theo số lõi vật lý trên Windows 64-bit. Lưu CSV theo lõi |

## Nguồn dữ liệu

- `test` đọc TC01–TC23 từ `experiments/testcases/`. TC24 sinh trong RAM. Các ca lỗi do `test_dot.py` chuẩn bị.
- `bench` dùng `benchmark.py` tạo tệp tạm `vectors.bin` cho mỗi kích thước. Cả ba thuật toán đọc chung tệp này. Script xóa tệp khi đo xong kích thước đó.
- `cores` dùng hàm `generate()` trong `common/main.cpp` để tạo hai vectơ trong RAM, mỗi vectơ 32 triệu phần tử.

Kết quả từng lệnh được lưu trong `experiments/results/`.

## Cách đo

- `bench` và `cores` mặc định chạy 10 vòng, có thể chọn `--repeat 5` (tối thiểu 5). Mỗi vòng xáo trộn thứ tự cấu hình. Mỗi lượt mở tiến trình mới, chuẩn bị dữ liệu, tính làm nóng một lần rồi tính chính thức một lần.
- `bench` đọc trước toàn bộ tệp một lần cho mỗi kích thước, ngoài thời gian đo. Từng lượt vẫn đọc lại tệp qua bộ nhớ đệm của hệ điều hành. `init_ms` đo cấp phát và khởi tạo hai vectơ, `io_ms` đo phần đọc tệp còn lại.
- `cores` dùng 2, 4 và 6 lõi vật lý với 32 triệu phần tử. Tuần tự dùng 1 luồng, Reduction và Blocks dùng 4 luồng. `init_ms` gồm cấp phát và sinh dữ liệu trong RAM, `io_ms = 0`.

## Đọc kết quả

- `threads_raw.csv` và `cores_raw.csv` ghi từng lượt đo. Cột `warmup_ms` lưu thời gian làm nóng, `compute_ms` lưu thời gian tính chính thức. `total_ms = init_ms + io_ms + compute_ms`. `elapsed_ms` đo từ khi chuẩn bị dữ liệu đến khi tính xong trong cùng lượt, gồm cả làm nóng.
- `threads_summary.csv` và `cores_summary.csv` dùng trung vị thời gian tính tuần tự chia cho trung vị song song để tính Speedup. Hiệu suất chia tiếp cho số luồng ở `bench` hoặc số lõi được phép dùng ở `cores`. Mốc tuần tự của `cores` dùng cùng tập lõi.
- `data/` lưu CSV và môi trường đo. IQR bằng Q3 − Q1, nội suy theo phương pháp inclusive. `total_speedup` dùng trung vị tổng thời gian trên cùng cấu hình dữ liệu và giới hạn lõi.
- `plots/speedup.png` và `plots/efficiency.png` so sánh hai thuật toán theo số luồng. `plots/time_components.png` dùng trung bình từng thành phần, mỗi kích thước có thang thời gian riêng.
- Để lập bảng hiệu năng, chọn các dòng tuần tự và hai bản song song 6 luồng trong `data/threads_summary.csv`. Nếu tùy chỉnh `--threads` không có 6, hình thời gian dùng mức lớn nhất đã đo. Băng thông hiệu dụng bằng 16 × n / (compute_median_ms × 10⁶) GB/s, có thể bao gồm dữ liệu trong cache.
- Để lập bảng theo lõi, chọn các dòng Reduction và Blocks trong `data/cores_summary.csv` với các cột `cores`, `mode`, `compute_median_ms`, `speedup` và `core_efficiency`.

## Thư viện và giấy phép

[GNU libgomp](https://gcc.gnu.org/onlinedocs/libgomp/) · [Giấy phép GCC và ngoại lệ thư viện runtime](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/license.html) · [Giấy phép Matplotlib](https://matplotlib.org/stable/project/license.html)
