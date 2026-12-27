#include "dot.h"
#include <cstddef>

using namespace std;

double sequential(const Vector& x, const Vector& y) {
    double sum = 0.0;
    
    for (size_t i = 0; i < x.size(); ++i) {
        sum += x[i] * y[i];
    }
    return sum;
}
