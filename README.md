# Tính tích vô hướng của hai vectơ bằng OpenMP

**Dự án cuối kỳ môn: Tính toán song song - MI4364**  
**Nhóm: 22**  
**Mã lớp học: 174400**  
**Học kỳ: 20261**
## Mục lục

1. [Tổng quan bài toán](#1-tổng-quan-bài-toán)
2. [Môi trường phát triển](#2-môi-trường-phát-triển)
3. [Cấu trúc chương trình](#3-cấu-trúc-chương-trình)
4. [Hướng dẫn chạy chương trình](#4-hướng-dẫn-chạy-chương-trình)
5. [Kiểm thử chương trình](#5-kiểm-thử-chương-trình)
6. [Đánh giá hiệu năng](#6-đánh-giá-hiệu-năng)
7. [Khai báo sử dụng AI](#7-khai-báo-sử-dụng-ai)
8. [Kết quả đạt được](#8-kết-quả-đạt-được)

## 1. Tổng quan bài toán

Chương trình tính tích vô hướng của hai vectơ `double` cùng độ dài $n$ theo công thức $x \cdot y = \sum_{i=0}^{n-1} x_i y_i$. Bản tuần tự làm mốc để đánh giá hai phương án song song dùng OpenMP.

**Thiết kế theo PCAM**

| Bước | Cách thực hiện |
|---|---|
| Phân rã | Mỗi cặp phần tử cùng chỉ số tạo ra một tích độc lập. |
| Truyền thông | Các luồng đọc chung hai vectơ và gộp tổng cục bộ khi kết thúc. |
| Gom nhóm | Mỗi luồng xử lý một đoạn liên tiếp và tích lũy kết quả riêng. |
| Ánh xạ | **Reduction** dùng `schedule(static)` và `reduction(+:sum)`. **Blocks** tự chia đoạn theo chỉ số luồng và dùng `atomic` một lần mỗi luồng. |

## 2. Môi trường phát triển

| Thành phần | Cấu hình |
|---|---|
| CPU | AMD Ryzen 5 7535HS, 6 lõi vật lý, 12 luồng logic |
| RAM | 16 GB |
| GPU | AMD Radeon Graphics và NVIDIA GeForce RTX 3050 Laptop GPU |
| Hệ điều hành | Windows 11 64-bit |
| Trình biên dịch | GCC 16.2.0 (MSYS2), C++17 |
| OpenMP | 5.2 (`_OPENMP=202111`), bật bằng `-fopenmp` |
| Cờ tối ưu | `-O3` bật tối ưu hóa mức cao. `-march=native` tận dụng tập lệnh của CPU trên máy biên dịch. |
| Kiểm thử và vẽ biểu đồ | Python 3.14.3, Matplotlib 3.10.8 |

## 3. Cấu trúc chương trình

```text
├── common/                 # Khai báo thuật toán, đọc dữ liệu và đo thời gian
├── sequential/
│   └── dot.cpp             # Tính tuần tự
├── parallel/
│   ├── reduction.cpp       # Gộp tổng bằng OpenMP reduction
│   └── blocks.cpp          # Chia khối và gộp tổng bằng atomic
├── scripts/
│   ├── run.py              # Biên dịch và chạy chương trình
│   ├── test_dot.py         # Kiểm thử tính đúng đắn
│   ├── benchmark.py        # Đo theo kích thước dữ liệu và số luồng
│   └── cores.py            # Đo theo số lõi vật lý
└── experiments/
    ├── testcases/          # Dữ liệu mẫu và đáp án
    └── results/            # Kết quả CSV, môi trường đo và biểu đồ
```

## 4. Hướng dẫn chạy chương trình

Cài Python 3 và `g++` hỗ trợ C++17, OpenMP. Mở terminal tại thư mục gốc của dự án và chạy hai lệnh sau để cài Matplotlib, biên dịch, kiểm thử và đo hiệu năng.

```powershell
python -m pip install matplotlib==3.10.8
python scripts/run.py all
```

| Lệnh chạy riêng | Chức năng |
|---|---|
| `python scripts/run.py build` | Biên dịch chương trình |
| `python scripts/run.py test` | Kiểm thử cả ba phiên bản |
| `python scripts/run.py bench` | Đo theo số luồng và vẽ biểu đồ |
| `python scripts/run.py cores` | Đo theo số lõi và vẽ biểu đồ |

Phép đo theo lõi cần Windows và Python 64-bit trên máy có ít nhất 6 lõi vật lý. Mỗi lần chạy sẽ cập nhật các tệp kết quả tương ứng trong `experiments/results/`.

## 5. Kiểm thử chương trình

Cả ba phiên bản đạt **214/214 lượt kiểm thử**, gồm 168 lượt với dữ liệu hợp lệ và 46 lượt kiểm tra xử lý lỗi. Các trường hợp biên gồm vectơ rỗng, số rất nhỏ, chia khối có dư và số luồng lớn hơn số phần tử.

Để kiểm thử riêng, thêm `seq`, `reduction` hoặc `blocks` sau lệnh `python scripts/run.py test`.

## 6. Đánh giá hiệu năng

| Thí nghiệm | Dữ liệu mỗi vectơ | Cấu hình song song | Lượt đo |
|---|---|---|---:|
| Theo số luồng | 100 nghìn, 2 triệu và 32 triệu phần tử, đọc từ tệp nhị phân | 1, 2, 4, 6 và 12 luồng | 231 |
| Theo số lõi | 32 triệu phần tử, sinh trong RAM | 4 luồng trên 2, 4 và 6 lõi vật lý | 63 |

Mỗi cấu hình chạy 7 lần trong 7 tiến trình riêng. Mỗi tiến trình tính làm nóng một lần trước lượt đo chính thức. Thứ tự các cấu hình được xáo trộn sau mỗi vòng.

- **Tổng thời gian** gồm khởi tạo, đọc dữ liệu và tính toán chính thức.
- **Speedup** bằng trung vị thời gian tính tuần tự chia cho trung vị thời gian tính song song.
- **Efficiency** bằng Speedup chia cho số luồng hoặc số lõi được phép dùng, tùy thí nghiệm.

## 7. Khai báo sử dụng AI

Nhóm sử dụng OpenAI Codex để hỗ trợ lập trình, kiểm thử, phân tích kết quả và soạn tài liệu. Nhóm lựa chọn phương án triển khai và kiểm chứng kết quả.

## 8. Kết quả đạt được

- Cả ba phiên bản đạt **214/214 lượt kiểm thử**.
- Với **100 nghìn phần tử**, Blocks 4 luồng tăng tốc **1,12 lần** so với bản tuần tự.
- Với **2 triệu phần tử**, Reduction 6 luồng đạt mức tăng tốc cao nhất trong các thí nghiệm theo luồng, **1,66 lần**.
- Với **32 triệu phần tử**, Blocks 6 luồng giảm trung vị thời gian tính từ **28,23 ms xuống 20,38 ms**, tương ứng mức tăng tốc **1,39 lần**.
