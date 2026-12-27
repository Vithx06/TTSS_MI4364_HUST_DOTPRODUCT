#include "dot.h"
#include <cstddef>

using namespace std;

double reduction(const Vector& x, const Vector& y) {
    const size_t n = x.size();
    const double* xp = x.data();
    const double* yp = y.data();
    double sum = 0.0;

    // OpenMP chia vòng lặp và gộp các tổng riêng.
    #pragma omp parallel for reduction(+ : sum) schedule(static)
    for (size_t i = 0; i < n; ++i) {
        sum += xp[i] * yp[i];
    }

    return sum;
}
