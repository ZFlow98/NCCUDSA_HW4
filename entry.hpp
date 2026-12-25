#pragma once

struct Entry {
    int key;
    int value;
    bool operator==(const Entry&) const = default;
};
