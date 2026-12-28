# ĐỀ TÀI CHUNG: TÍNH TÍCH VÔ HƯỚNG CỦA HAI VECTƠ BẰNG OPENMP

**Dự án cuối kỳ môn: Tính toán song song - MI4364**<br>
**Nhóm: 22**<br>
**Mã lớp học: 174400**<br>
**Học kỳ: 20261**

## Mục lục

1. [Tổng quan bài toán](#1-tổng-quan-bài-toán)
2. [Môi trường phát triển](#2-môi-trường-phát-triển)
3. [Cấu trúc dự án](#3-cấu-trúc-dự-án)
4. [Hướng dẫn chạy](#4-hướng-dẫn-chạy)
5. [Kết quả đạt được](#5-kết-quả-đạt-được)
6. [Giấy phép](#6-giấy-phép)

## 1. Tổng quan bài toán

Tích vô hướng (Dot Product) của hai vectơ cùng độ dài là tổng các tích của từng cặp phần tử cùng vị trí. Ví dụ, hai vectơ `(1, 2, 3)` và `(4, 5, 6)` có tích vô hướng bằng `1 × 4 + 2 × 5 + 3 × 6 = 32`.

Dự án sử dụng C++ và OpenMP để so sánh thời gian tính toán của bản tuần tự và hai bản song song Reduction và Blocks. Vì các cặp phần tử có thể nhân độc lập, mỗi luồng tính tổng trên một phần của hai vectơ. Chương trình sau đó gộp các tổng riêng để thu được kết quả cuối cùng.

Với Reduction, OpenMP phân chia vòng lặp và gộp các tổng riêng bằng `reduction`. Với Blocks, chương trình chia hai vectơ thành các đoạn liên tiếp theo chỉ số luồng. Mỗi luồng dùng `atomic` một lần để cộng tổng của đoạn mình xử lý vào kết quả chung.

## 2. Môi trường phát triển

| Thành phần | Công cụ / Thông số |
| :--- | :--- |
| Hệ điều hành | Windows 11 64 bit |
| Bộ xử lý | AMD Ryzen 5 7535HS, 6 lõi vật lý, 12 luồng logic |
| Bộ nhớ RAM | 16 GB |
| Ngôn ngữ lập trình | C++17, Python 3.14.3 |
| Trình biên dịch | GCC 16.2.0 (MSYS2) |
| Thư viện tính toán song song | OpenMP |
| Thư viện vẽ biểu đồ | Matplotlib 3.10.8 |
| Quản lý mã nguồn | Git và GitHub |

## 3. Cấu trúc dự án

```text
TTSS_MI4364_HUST_DOTPRODUCT/  # Thư mục gốc của dự án
├── common/                   # Khai báo hàm, đọc dữ liệu và đo thời gian
├── sequential/               # Tính tích vô hướng tuần tự
├── parallel/                 # Hai phiên bản song song Reduction và Blocks
├── scripts/                  # Các script kiểm thử, đo hiệu năng và vẽ biểu đồ
│   └── run.py                # Biên dịch và chạy chương trình
├── experiments/              # Thực nghiệm
│   ├── testcases/            # Dữ liệu kiểm thử và đáp án
│   └── results/              # Kết quả thực nghiệm
│       ├── data/             # Số liệu kiểm thử, thời gian đo và môi trường chạy
│       └── plots/            # Biểu đồ thời gian, hệ số tăng tốc và hiệu suất
├── AI_USAGE.md               # Khai báo sử dụng AI
├── CONTRIBUTIONS.md          # Phân công công việc
├── LICENSE                   # Giấy phép MIT
└── README.md                 # Giới thiệu dự án và hướng dẫn chạy
```

## 4. Hướng dẫn chạy

Mở PowerShell tại thư mục gốc của dự án. Cần có Python 3 và `g++` hỗ trợ C++17 và OpenMP. Cài Matplotlib nếu chưa có bằng lệnh `python -m pip install matplotlib`.

Chạy lệnh sau để biên dịch, kiểm thử, đo hiệu năng và vẽ biểu đồ.

```powershell
python -X utf8 scripts/run.py all
```

Để chạy riêng từng nhóm, thay `all` bằng tên nhóm tương ứng.

| Nhóm | Nội dung |
|---|---|
| `build` | Biên dịch chương trình |
| `test` | Kiểm thử bản tuần tự và hai bản song song |
| `bench` | Đo thời gian, hệ số tăng tốc và hiệu suất theo kích thước vectơ và số luồng |
| `cores` | Đo ảnh hưởng của số lõi vật lý khi cố định 4 luồng cho mỗi bản song song |

Nhóm `cores` cần Windows và Python 64 bit cùng ít nhất 6 lõi vật lý. Chạy lại một nhóm sẽ ghi đè kết quả cũ của nhóm đó.

## 5. Kết quả đạt được

- Cả ba phiên bản đạt tổng cộng 214/214 lượt kiểm thử.
- Với mỗi vectơ dài 32 triệu phần tử và 6 luồng, cả Reduction và Blocks đều tăng tốc khoảng 1,63 lần so với bản tuần tự.

## 6. Giấy phép

Mã nguồn do nhóm viết được phát hành theo [giấy phép MIT](LICENSE). Các thư viện sử dụng trong dự án có giấy phép riêng.

| Thư viện | Mục đích sử dụng | Giấy phép |
|---|---|---|
| GNU libgomp | Chạy các vùng song song OpenMP | [GPL phiên bản 3 trở lên](https://gcc.gnu.org/onlinedocs/libgomp/Copying.html) kèm [GCC Runtime Library Exception 3.1](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) |
| GNU libstdc++ | Cung cấp thư viện chuẩn C++ | [GPL phiên bản 3 kèm GCC Runtime Library Exception 3.1](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) |
| Thư viện chuẩn Python 3.14 | Chạy kiểm thử, đo thời gian và tổng hợp số liệu | [PSF License Version 2](https://docs.python.org/3.14/license.html) |
| Matplotlib 3.10.8 | Vẽ biểu đồ thực nghiệm | [Matplotlib License](https://matplotlib.org/3.10.8/project/license.html) |
