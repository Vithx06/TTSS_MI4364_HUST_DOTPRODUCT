#pragma once
#include <vector>

using Vector = std::vector<double>;

// Hai vectơ đầu vào phải có cùng số phần tử.
double sequential(const Vector& x, const Vector& y);
double reduction(const Vector& x, const Vector& y);
double blocks(const Vector& x, const Vector& y);
