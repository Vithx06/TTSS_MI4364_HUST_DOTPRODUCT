# AI Usage

Đinh Thế Vinh (nhóm 22) sử dụng OpenAI Codex để hỗ trợ viết và chỉnh sửa mã nguồn, chạy kiểm thử, đo hiệu năng, vẽ biểu đồ và biên soạn báo cáo LaTeX. Nhóm lựa chọn phương án áp dụng và kiểm chứng kết quả.

## Lịch sử

### 1. Tổ chức mã nguồn
- Thời gian: 25/12/2026 (ước tính, trao đổi về cấu trúc dự án)
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Ba phiên bản cần dùng chung dữ liệu và cách đo thời gian.
- Tóm tắt prompt: Nên dùng một hàm main chung hay tách riêng từng phiên bản?
- Kết quả: AI đề xuất dùng chung phần đọc dữ liệu và đo thời gian để so sánh ba thuật toán.
- Quyết định của nhóm: Dùng một hàm main chung và tách mỗi thuật toán thành một tệp.
- Kiểm chứng: Biên dịch và chạy cả ba phiên bản trên cùng bộ dữ liệu.
- Commit/issue liên quan: Tích hợp ba thuật toán và bổ sung kiểm thử tự động

### 2. Chia khối dữ liệu
- Thời gian: 26/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Khó xác định biên mỗi khối khi số phần tử không chia hết cho số luồng.
- Tóm tắt prompt: Giải thích vì sao các luồng có id nhỏ hơn rem nhận thêm một phần tử.
- Kết quả: AI giải thích cách xác định hai biên L, R để các khối liền nhau và chênh lệch tối đa một phần tử.
- Quyết định của nhóm: Chia đều dữ liệu rồi giao thêm một phần tử cho mỗi luồng có id nhỏ hơn rem.
- Kiểm chứng: Thử các trường hợp chia hết, chia dư và số luồng lớn hơn số phần tử.
- Commit/issue liên quan: Cài đặt chia khối và gộp tổng bằng atomic

### 3. Gộp tổng bằng OpenMP
- Thời gian: 26/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Cần làm rõ cách OpenMP chia vòng lặp và gộp tổng.
- Tóm tắt prompt: Viết rõ cú pháp reduction và tách việc ghi nhận số luồng khỏi thuật toán.
- Kết quả: AI giải thích cách OpenMP phân chia vòng lặp và gộp các tổng cục bộ.
- Quyết định của nhóm: Dùng schedule(static) và reduction, đặt phần cấu hình luồng trong hàm main.
- Kiểm chứng: Đối chiếu với bản tuần tự trên 24 bộ dữ liệu ở 1, 3 và 8 luồng.
- Commit/issue liên quan: Cài đặt tích vô hướng song song bằng OpenMP reduction

### 4. Kiểm thử tính đúng đắn
- Thời gian: 26/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Cần kiểm tra các trường hợp biên và đầu vào lỗi bằng dữ liệu có thể tái lập.
- Tóm tắt prompt: Dùng dữ liệu cố định và viết script chạy từng phiên bản hoặc cả ba.
- Kết quả: AI gợi ý kiểm tra vectơ rỗng, phép chia dư, số luồng lớn hơn số phần tử và dữ liệu lỗi.
- Quyết định của nhóm: Chọn 24 bộ dữ liệu hợp lệ, bổ sung các ca lỗi và lưu kết quả đối chiếu vào CSV.
- Kiểm chứng: Cả ba phiên bản đạt 214/214 lượt kiểm thử.
- Commit/issue liên quan: Tích hợp ba thuật toán và bổ sung kiểm thử tự động

### 5. Lựa chọn cờ tối ưu
- Thời gian: 27/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Cần đánh giá ảnh hưởng của việc vector hóa đến thời gian tính.
- Tóm tắt prompt: Bỏ chỉ thị SIMD, thử tắt tự động vector hóa rồi bật lại và đo.
- Kết quả: AI giải thích sự khác nhau giữa chỉ thị SIMD và tính năng tự động vector hóa của trình biên dịch.
- Quyết định của nhóm: Bỏ chỉ thị SIMD ở hai bản song song và dùng chung -O3, -march=native cho cả ba bản.
- Kiểm chứng: So sánh thời gian tính khi tắt và bật lại tự động vector hóa.

### 6. Đo các thành phần thời gian trong đợt đầu
- Thời gian: 27/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Thời gian khởi tạo, đọc tệp và tính toán cần được ghi nhận riêng.
- Tóm tắt prompt: Tách thời gian khởi tạo và I/O, dùng cùng các lượt đo cho hai phần của biểu đồ thời gian.
- Kết quả: AI đề xuất ghi riêng lần làm nóng và dùng cùng các lượt đo chính thức cho hai phần của biểu đồ.
- Quyết định của nhóm: Đo 7 lượt, dùng trung vị để so sánh thuật toán và trung bình để phân tích tổng thời gian.
- Kiểm chứng: Đối chiếu tổng thời gian với tổng ba thành phần trong từng lượt đo.
- Commit/issue liên quan: Đo hiệu năng theo số luồng và số lõi, xuất biểu đồ

### 7. Khảo sát số luồng và số lõi trong đợt đầu
- Thời gian: 27/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Hai thí nghiệm dùng cách lặp khác nhau, kết quả theo số lõi dao động giữa các lần chạy.
- Tóm tắt prompt: Đồng bộ cách đo và bổ sung hệ số tăng tốc, hiệu suất theo lõi cùng băng thông hiệu dụng.
- Kết quả: AI đề xuất chạy mỗi lượt trong một tiến trình mới và xáo trộn thứ tự cấu hình mỗi vòng.
- Quyết định của nhóm: Áp dụng cách đo này cho cả hai thí nghiệm, cố định 4 luồng khi khảo sát 2, 4 và 6 lõi vật lý.
- Kiểm chứng: Tính lại các chỉ số từ 231 lượt đo theo luồng và 63 lượt đo theo lõi.
- Commit/issue liên quan: Đo hiệu năng theo số luồng và số lõi, xuất biểu đồ

### 8. Trình bày kết quả thực nghiệm
- Thời gian: 27/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Biểu đồ khó đọc và nhiều tệp CSV chứa dữ liệu trùng nhau.
- Tóm tắt prompt: Đơn giản hóa biểu đồ và thu gọn thư mục kết quả.
- Kết quả: AI gợi ý ghép các cấu hình cùng số luồng và lưu thời gian làm nóng trong dữ liệu từng lượt.
- Quyết định của nhóm: Dùng biểu đồ đường theo luồng, cột nhóm theo lõi và thu gọn kết quả còn 5 tệp CSV.
- Kiểm chứng: Vẽ lại ba biểu đồ từ CSV và đối chiếu với các ảnh đã lưu.
- Commit/issue liên quan: Bổ sung kết quả kiểm thử, số liệu thực nghiệm và biểu đồ

### 9. Đo lại hiệu năng và cập nhật biểu đồ
- Thời gian: 28/12/2026
- Công cụ/mô hình: OpenAI Codex
- Vấn đề: Đợt đầu đo 7 lượt mỗi cấu hình và chưa khảo sát mức 8 luồng.
- Tóm tắt prompt: Điều chỉnh cách đo, chạy lại hai thí nghiệm và trình bày kết quả gọn hơn.
- Kết quả: AI hỗ trợ cập nhật script, chạy lại các phép đo, tổng hợp CSV và vẽ lại biểu đồ.
- Quyết định của nhóm: Tăng từ 7 lên 10 lượt mỗi cấu hình và bổ sung mức 8 luồng cho Reduction và Blocks. Khi khảo sát 2, 4 và 6 lõi vật lý, giữ cố định 4 luồng cho hai bản song song.
- Kiểm chứng: Đối chiếu 390 lượt đo theo luồng (39 cấu hình) và 90 lượt đo theo lõi (9 cấu hình) với các tệp tổng hợp. Tính lại trung vị, IQR, hệ số tăng tốc và hiệu suất từ dữ liệu từng lượt.

## Tuyên bố

Nhóm chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.
