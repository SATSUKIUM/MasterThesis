#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <map>
#include <vector>

// TDC64L_V3 has an 8-bit channel field. Multiple registrations of the
// same physical input can have different delays, widths and destinations.
template<class Target>
struct MarkIndex {
    using Row = std::array<std::vector<Target>,256>;
    std::map<uint32_t, Row> rows;

    template<class Decode, class Apply>
    void visit(uint32_t fem, const uint64_t* words, std::size_t count,
               Decode decode, Apply apply) const {
        auto it = rows.find(fem);
        if (it == rows.end()) return;
        const auto& row = it->second;
        for (std::size_t i = 0; i < count; ++i) {
            unsigned ch, tick;
            if (!decode(words[i], ch, tick) || ch >= row.size()) continue;
            for (const auto& dest : row[ch]) apply(dest, tick);
        }
    }
};
