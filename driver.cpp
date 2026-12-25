#include "quicksort.hpp"
#include <iostream>
#include <string>

int main() {
    std::string op;
    int n, a, b;
    if (!(std::cin >> op >> n >> a >> b) || n < 0) {
        std::cerr << "Expected PARTITION|SORT n a b followed by n key-value pairs\n";
        return 1;
    }
    if (a < 0 || a > n || b < a - 1 || b >= n ||
        (op == "PARTITION" && a > b) || (op != "PARTITION" && op != "SORT")) {
        std::cerr << "Invalid operation or range\n";
        return 1;
    }
    std::vector<Entry> S(n);
    for (auto& e : S) {
        if (!(std::cin >> e.key >> e.value)) {
            std::cerr << "Expected n key-value pairs\n";
            return 1;
        }
    }
    try {
        if (op == "PARTITION") {
            const auto [lo, hi] = partition3(S, a, b);
            std::cout << "EQUAL_RANGE " << lo << ' ' << hi << '\n';
        } else {
            inPlaceQuickSort(S, a, b);
        }
        std::cout << "ARRAY";
        for (const auto& e : S) std::cout << ' ' << e.key << ':' << e.value;
        std::cout << '\n';
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
