#include "dot.h"
#include <algorithm>
#include <cstddef>
#include <omp.h>

using namespace std;

double blocks(const Vector& x, const Vector& y) {
    const size_t n = x.size();
    const double* xp = x.data();
    const double* yp = y.data();
    double sum = 0.0;

    #pragma omp parallel
    {
        const size_t id = omp_get_thread_num();
        const size_t p = omp_get_num_threads();

        // Chia n phần tử cho p luồng.
        // Mỗi luồng xử lý đoạn [L, R) nhận ít nhất base phần tử.
        // Luồng có id < rem nhận thêm 1 phần tử.
        const size_t base = n / p;
        const size_t rem = n % p;
        const size_t L = id * base + min(id, rem);
        const size_t R = L + base + (id < rem ? 1 : 0);

        double local = 0.0;
        for (size_t i = L; i < R; ++i) {
            local += xp[i] * yp[i];
        }

        // atomic tránh mất kết quả khi nhiều luồng cùng cộng vào sum.
        #pragma omp atomic update
        sum += local;
    }

    return sum;
}
