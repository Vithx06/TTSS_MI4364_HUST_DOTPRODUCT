#include "dot.h"
#include <chrono>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <omp.h>
#include <stdexcept>
#include <string>

using namespace std;

using Clock = chrono::steady_clock;

// Giới hạn dữ liệu của bài thực hành để tránh cấp phát nhầm quá lớn.
constexpr long long MAX_N = 100'000'000;

long long number(const string& text, long long limit) {
    size_t used = 0;
    const auto value = stoll(text, &used);
    if (used != text.size() || value < 0 || value > limit) {
        throw invalid_argument("Invalid size or thread count");
    }
    return value;
}

// Trả về thời gian cấp phát riêng để loại nó khỏi thời gian đọc tệp.
Clock::duration read_file(const string& path, Vector& x, Vector& y) {
    ifstream file(path);
    if (!file) throw runtime_error("Cannot open input file");
    string token;
    file >> token;
    const auto n = number(token, MAX_N);
    const auto before = Clock::now();
    x.resize(n);
    y.resize(n);
    const auto allocation = Clock::now() - before;

    for (Vector* v : {&x, &y}) {
        for (double& value : *v) {
            if (!(file >> value) || !isfinite(value)) {
                throw runtime_error("Missing or invalid vector element");
            }
        }
    }
    // Tệp kiểm thử có thể kèm đáp án. Chỉ Python dùng đáp án để đối chiếu.
    if (file >> token) {
        double expected;
        if (token != "#" || !(file >> token) || token != "Expected:" ||
            !(file >> expected) || !isfinite(expected) || (file >> token)) {
            throw runtime_error("Unexpected extra input");
        }
    }
    return allocation;
}

// Tệp benchmark chứa lần lượt n số double của x rồi n số double của y.
Clock::duration read_binary(const string& path, Vector& x, Vector& y) {
    ifstream file(path, ios::binary | ios::ate);
    if (!file) throw runtime_error("Cannot open benchmark input");
    const streamoff bytes = file.tellg();
    constexpr streamoff pair_bytes = 2 * sizeof(double);
    if (bytes < 0 || bytes % pair_bytes != 0 || bytes / pair_bytes > MAX_N) {
        throw runtime_error("Invalid benchmark file size");
    }
    const size_t n = bytes / pair_bytes;
    file.seekg(0);

    const auto before = Clock::now();
    x.resize(n);
    y.resize(n);
    const auto allocation = Clock::now() - before;

    for (Vector* v : {&x, &y}) {
        if (!file.read(reinterpret_cast<char*>(v->data()), bytes / 2)) {
            throw runtime_error("Incomplete benchmark input");
        }
    }
    return allocation;
}

// Dữ liệu xác định theo chỉ số, giống nhau cho mọi lần đo.
// Ép về int trước khi trừ vì size_t là kiểu không dấu.
// Tích có trị tuyệt đối <= 15 * 11, các tổng nguyên biểu diễn đúng bằng double.
void generate(size_t n, Vector& x, Vector& y) {
    x.resize(n);
    y.resize(n);
    for (size_t i = 0; i < n; ++i) {
        x[i] = static_cast<int>(i % 31) - 15;
        y[i] = static_cast<int>((i * 7) % 23) - 11;
    }
}

double ms(Clock::time_point start, Clock::time_point stop) {
    return chrono::duration<double, milli>(stop - start).count();
}

int main(int argc, char** argv) {
    try {
        if (argc != 5 && argc != 6) {
            throw invalid_argument("Usage: dot <seq|reduction|blocks> <threads> <file|bin|gen> <path|n> [repeat]");
        }
        const string mode = argv[1], source = argv[3];
        const int threads = static_cast<int>(number(argv[2], 256));
        if (threads < 1 || (mode == "seq" && threads != 1)) {
            throw invalid_argument("Use 1 thread for seq, 1..256 for parallel");
        }
        if (mode != "seq" && mode != "reduction" && mode != "blocks") {
            throw invalid_argument("Unknown algorithm");
        }
        // Trường threads trong JSON là cấu hình chạy, không phải số luồng đo được.
        if (threads > omp_get_thread_limit()) {
            throw invalid_argument("Requested threads exceed the OpenMP thread limit");
        }
        omp_set_dynamic(0);
        omp_set_num_threads(threads);

        const auto compute = mode == "seq" ? sequential : (mode == "blocks" ? blocks : reduction);
        const int repeat = argc == 6 ? static_cast<int>(number(argv[5], 1000000)) : 0;
        if (argc == 6 && repeat == 0) throw invalid_argument("Invalid repeat count");

        Vector x, y;
        const auto start = Clock::now();
        Clock::duration allocation{};
        if (source == "file") allocation = read_file(argv[4], x, y);
        else if (source == "bin") allocation = read_binary(argv[4], x, y);
        else if (source == "gen") generate(number(argv[4], MAX_N), x, y);
        else throw invalid_argument("Expected file, bin or gen");

        const auto ready = Clock::now();
        // Lần đầu đo toàn bộ quá trình và làm nóng nhóm luồng OpenMP.
        const double result = compute(x, y);
        const auto done = Clock::now();
        if (!isfinite(result)) throw overflow_error("Non-finite result");

        // I/O gồm mở, đọc, phân tích, kiểm tra và đóng tệp đầu vào.
        // Chế độ gen chỉ khởi tạo trong RAM. Không tính thời gian in JSON.
        const double init_ms = source != "gen"
            ? chrono::duration<double, milli>(allocation).count() : ms(start, ready);
        const double io_ms = ms(start, ready) - init_ms;

        // Dùng lại hai vectơ. Chỉ đo phép tính, xuất dữ liệu sau khi đo xong.
        struct Sample { double value, compute_ms, elapsed_ms; };
        vector<Sample> samples(repeat);
        for (auto& sample : samples) {
            const auto begin = Clock::now();
            const double value = compute(x, y);
            const auto end = Clock::now();
            if (!isfinite(value)) throw overflow_error("Non-finite result");
            sample = {value, ms(begin, end), ms(start, end)};
        }

        // Một dòng JSON để Python đọc mà không phải phân tích văn bản tự do.
        cout << setprecision(17)
             << "{\"n\":" << x.size() << ",\"threads\":" << threads
             << ",\"value\":" << result
             << ",\"init_ms\":" << init_ms
             << ",\"io_ms\":" << io_ms
             << ",\"compute_ms\":" << ms(ready, done)
             << ",\"total_ms\":" << ms(start, done)
             << ",\"openmp\":" << _OPENMP;
        if (repeat > 0) {
            cout << ",\"samples\":[";
            for (int i = 0; i < repeat; ++i) {
                if (i > 0) cout << ',';
                cout << "{\"value\":" << samples[i].value
                     << ",\"compute_ms\":" << samples[i].compute_ms
                     << ",\"elapsed_ms\":" << samples[i].elapsed_ms << '}';
            }
            cout << ']';
        }
        cout << "}\n";
    } catch (const exception& e) {
        cerr << "Error: " << e.what() << '\n';
        return 1;
    }
}
