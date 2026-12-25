#pragma once
#include "entry.hpp"
#include <stdexcept>
#include <utility>
#include <vector>

// Instructor-owned test instrumentation; disabled in ordinary builds.
#ifdef HW4_TEST_INSTRUMENTATION
namespace hw4_test_detail {
inline unsigned long long partitionCalls = 0;
#ifdef HW4_TEST_PARTITION_AUDIT
using PartitionHook = void (*)(const std::vector<Entry>&, int, int);
inline PartitionHook partitionHook = nullptr;
#endif
}
#endif

inline std::pair<int, int> partition3(std::vector<Entry>& S, int a, int b);
inline void inPlaceQuickSort(std::vector<Entry>& S, int a, int b);

// BEGIN PRIVATE HELPERS
// Optional helper functions.
// END PRIVATE HELPERS

// Precondition: 0 <= a <= b < S.size().
// Partition S[a..b] around the original S[b].key.
// Return the inclusive endpoints of the equal-key region.
inline std::pair<int, int> partition3(std::vector<Entry>& S, int a, int b) {
#ifdef HW4_TEST_INSTRUMENTATION
    ++hw4_test_detail::partitionCalls;
#ifdef HW4_TEST_PARTITION_AUDIT
    if (hw4_test_detail::partitionHook)
        hw4_test_detail::partitionHook(S, a, b);
#endif
#endif
    // BEGIN TODO 1
    (void)S; (void)a; (void)b;
    throw std::logic_error("TODO 1: partition3");
    // END TODO 1
}

// Sort S[a..b] by key in nondecreasing order, leaving the rest unchanged.
// An empty range (a == b + 1) or singleton range needs no work.
inline void inPlaceQuickSort(std::vector<Entry>& S, int a, int b) {
    // BEGIN TODO 2
    (void)S; (void)a; (void)b;
    throw std::logic_error("TODO 2: inPlaceQuickSort");
    // END TODO 2
}
