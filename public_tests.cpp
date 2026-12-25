#define HW4_TEST_PARTITION_AUDIT
#include "test_support.hpp"
#include "partition_audit.hpp"

void partitionMixed() {
    checkPartition(entries({4, 2, 1, 4, 6, 4, -3, 5, 4}), 0, 8);
    checkPartition(entries({9, 1, 7, 3, 5}), 0, 4);
}

void partitionEqual() {
    checkPartition(entries({3, 3, 3, 3, 3}), 0, 4);
    checkPartition(entries({8}), 0, 0);
}

void partitionRange() {
    checkPartition(entries({-90, 88, 3, 1, 8, 3, 99}), 2, 5);
    checkPartition(entries({10, 8, 4, 1, 3, 0}), 1, 4);
}

void sortBasic() {
    checkSortProtocol(entries({8, 1, 3, 3, 7, 2, 1, 3}), 0, 7);
    checkWholeSort(entries({}));
    checkWholeSort(entries({1}));
    checkWholeSort(entries({2, 1}));
    checkWholeSort(entries({3, 7, 5, 1}));
    checkWholeSort(entries({3, 3, 3, 3, 3}));
    checkWholeSort(entries({5, 2, 5, -1, 2, 0, 5}));
    checkWholeSort(entries({1, 2, 3, 4, 5}));
    checkWholeSort(entries({9, 8, 7, 6}));
}

void sortRanges() {
    checkSort(entries({99, 4, 7, 4, -1, 3, -99}), 1, 5);
    checkSort(entries({10, 9, 8, 7}), 1, 1);
    checkSort(entries({10, 9, 8, 7}), 2, 1);
    checkSort(entries({10, 9, 8, 7}), 4, 3);
}

int main(int argc, char** argv) {
    const TestCase cases[] = {
        {"partition_mixed", partitionMixed}, {"partition_equal", partitionEqual},
        {"partition_range", partitionRange}, {"sort_basic", sortBasic},
        {"sort_ranges", sortRanges}
    };
    return runCases(argc, argv, cases);
}
