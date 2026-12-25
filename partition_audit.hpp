#pragma once
#include <set>
// A correct three-way quick-sort processes exactly the nontrivial outer
// ranges produced by each partition, in any order. This hook checks the
// expected pending ranges using counts of keys before partitioning.
namespace {
std::set<std::pair<int,int>> pending;
const Entry* auditedStorage = nullptr;
std::size_t auditedSize = 0;

void auditPartitionCall(const std::vector<Entry>& S, int a, int b) {
    require(S.size() == auditedSize && S.data() == auditedStorage,
            "Partition must operate on the original array");
    require(a >= 0 && a < b && static_cast<std::size_t>(b) < S.size(),
            "Unexpected partition on an invalid or base-case range");
    require(pending.erase({a,b}) == 1,
            "Partition range must be an unprocessed outer range");
    const int p = S[b].key;
    int less = 0, equal = 0;
    for (int i = a; i <= b; ++i) {
        less += S[i].key < p;
        equal += S[i].key == p;
    }
    const int lo = a + less, hi = lo + equal - 1;
    if (a < lo - 1) pending.emplace(a, lo - 1);
    if (hi + 1 < b) pending.emplace(hi + 1, b);
}

void checkSortProtocol(std::vector<Entry> S, int a, int b) {
    const auto before = S;
    pending.clear();
    auditedStorage = S.data();
    auditedSize = S.size();
    if (a < b) pending.emplace(a,b);
    struct ResetHook {
        ~ResetHook() { hw4_test_detail::partitionHook = nullptr; }
    } reset;
    hw4_test_detail::partitionHook = auditPartitionCall;
    inPlaceQuickSort(S,a,b);
    require(pending.empty(), "A nontrivial outer range was not partitioned");
    require(S.data() == auditedStorage, "Array storage changed");
    checkPreserved(before,S,a,b);
    for (int i = a + 1; i <= b; ++i)
        require(S[i-1].key <= S[i].key, "Range is not sorted by key");
}
}

