#pragma once
#define HW4_TEST_INSTRUMENTATION
#include "quicksort.hpp"
#include <algorithm>
#include <initializer_list>
#include <iostream>
#include <stdexcept>
#include <string>
#include <tuple>

inline void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

inline std::vector<Entry> entries(std::initializer_list<int> keys) {
    std::vector<Entry> S;
    int id = 0;
    for (int k : keys) S.push_back({k, id++});
    return S;
}

inline bool entryLess(const Entry& x, const Entry& y) {
    return std::tie(x.key, x.value) < std::tie(y.key, y.value);
}

// Compare all key-value pairs, not the order of equal-key entries.
inline void checkPreserved(const std::vector<Entry>& before,
                           const std::vector<Entry>& after, int a, int b) {
    require(before.size() == after.size(), "Array size changed");
    for (int i = 0; i < static_cast<int>(before.size()); ++i) {
        if (i < a || i > b) {
            require(before[i] == after[i], "An entry outside the range changed");
        }
    }
    if (a > b) return;
    std::vector<Entry> expected(before.begin() + a, before.begin() + b + 1);
    std::vector<Entry> actual(after.begin() + a, after.begin() + b + 1);
    std::sort(expected.begin(), expected.end(), entryLess);
    std::sort(actual.begin(), actual.end(), entryLess);
    require(expected == actual, "Key-value pairs were lost, duplicated or changed");
}

inline void checkPartition(std::vector<Entry> S, int a, int b) {
    const auto before = S;
    const int pivot = before[b].key;
    const auto* originalStorage = S.data();
    const auto [lo, hi] = partition3(S, a, b);
    require(S.data() == originalStorage, "Array storage changed");
    require(a <= lo && lo <= hi && hi <= b, "Invalid equal-region endpoints");
    checkPreserved(before, S, a, b);
    for (int i = a; i < lo; ++i)
        require(S[i].key < pivot, "Left region contains a key not less than pivot");
    for (int i = lo; i <= hi; ++i)
        require(S[i].key == pivot, "Middle region contains a non-pivot key");
    for (int i = hi + 1; i <= b; ++i)
        require(S[i].key > pivot, "Right region contains a key not greater than pivot");
}

inline void checkSort(std::vector<Entry> S, int a, int b) {
    const auto before = S;
    hw4_test_detail::partitionCalls = 0;
    const auto* originalStorage = S.data();
    inPlaceQuickSort(S, a, b);
    require(S.data() == originalStorage, "Array storage changed");
    if (a >= b) {
        require(hw4_test_detail::partitionCalls == 0,
                "Empty or singleton range must not be partitioned");
    } else {
        require(hw4_test_detail::partitionCalls > 0,
                "Quick-sort must use partition3");
        const bool allEqual = std::all_of(before.begin()+a, before.begin()+b+1,
            [&](const Entry& e) { return e.key == before[a].key; });
        if (allEqual)
            require(hw4_test_detail::partitionCalls == 1,
                    "An all-equal range must be partitioned exactly once");
    }
    checkPreserved(before, S, a, b);
    for (int i = a + 1; i <= b; ++i)
        require(S[i - 1].key <= S[i].key, "Range is not sorted by key");
}

inline void checkWholeSort(std::vector<Entry> S) {
    const int b = static_cast<int>(S.size()) - 1;
    checkSort(std::move(S), 0, b);
}

using TestCase = std::pair<const char*, void (*)()>;

template <std::size_t N>
int runCases(int argc, char** argv, const TestCase (&cases)[N]) {
    if (argc != 2) {
        std::cerr << "Usage: " << argv[0] << " list|CASE\n";
        return 2;
    }
    const std::string name = argv[1];
    if (name == "list") {
        for (const auto& test : cases) std::cout << test.first << '\n';
        return 0;
    }
    for (const auto& test : cases) {
        if (name != test.first) continue;
        try {
            test.second();
            std::cout << "PASS " << name << '\n';
            return 0;
        } catch (const std::exception& e) {
            std::cerr << "FAIL " << name << ": " << e.what() << '\n';
        } catch (...) {
            std::cerr << "FAIL " << name << ": unknown exception\n";
        }
        return 1;
    }
    std::cerr << "Unknown test case: " << name << '\n';
    return 2;
}
