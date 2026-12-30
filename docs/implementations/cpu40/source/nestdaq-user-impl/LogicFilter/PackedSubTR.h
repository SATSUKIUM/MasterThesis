#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <map>
#include <vector>

namespace subtr {
using Word = std::uint32_t;
enum class Mode { Legacy, Direct, Swar, Direct4, Direct16, Fused16, Skip16, Sparse16 };
constexpr bool fast16(Mode mode) {
    return mode==Mode::Fused16 || mode==Mode::Skip16 || mode==Mode::Sparse16;
}
constexpr unsigned partition(Mode mode) {
    return mode == Mode::Direct4 ? 4 : (mode == Mode::Direct16 || fast16(mode)) ? 16 :
           mode == Mode::Direct ? 8 : 32;
}
struct Slot { Word index, offset; };
struct Rule { unsigned start, width; Word parent; };

struct Plan {
    using Table = std::array<Word, 256>;
    using Scan = void (*)(const Plan&, const Word*, Word*, unsigned);
    Scan scan = nullptr;
    std::vector<Table> tables;
    std::array<Word, 5> reduce{}, move{};
    Word starts = 0;
    Word initial = ~Word{0};
    unsigned used = 0;
    std::vector<Rule> rules;

    template<unsigned N>
    Word lookup(Word x) const {
        if constexpr (N == 0) return 0;
        else return tables[N-1][(x >> (8*(N-1))) & 255] | lookup<N-1>(x);
    }

    template<unsigned N>
    Word collapse(Word x) const {
        if constexpr (N == 0) return x;
        else {
            Word y = collapse<N-1>(x);
            return y & ((y >> (1u << (N-1))) | ~reduce[N-1]);
        }
    }

    // Portable parallel extract. Move each selected bit toward its rank,
    // low distance bits first, so selected bits never collide.
    Word compress(Word x) const {
        x &= starts;
        for (unsigned i = 0; i < 5; ++i) {
            Word m = move[i];
            x = (x & ~m) | ((x & m) >> (1u << i));
        }
        return x;
    }

    template<unsigned N, int Stages>
    static void run(const Plan& p, const Word* src, Word* dst, unsigned size) {
        for (unsigned t = 0; t < size; ++t) {
            Word x = src[t];
            x = p.compress(p.collapse<Stages>(~x));
            dst[t] |= p.lookup<N>(x);
        }
    }

    template<int Stages>
    void select(unsigned bytes) {
        constexpr Scan kernels[] = {run<1,Stages>, run<2,Stages>, run<3,Stages>, run<4,Stages>};
        scan = kernels[bytes-1];
        tables.resize(bytes, Table{});
    }

    // One contiguous table per occupied partition, with a fixed shift per lookup.
    std::vector<Word> directTables;
    template<unsigned Bits, unsigned N>
    static Word directLookup(const Word* table, Word x) {
        constexpr unsigned entries = 1u << Bits;
        if constexpr (N == 0) return 0;
        else return table[(N-1)*entries + ((x >> ((N-1)*Bits)) & (entries-1))]
                    | directLookup<Bits,N-1>(table,x);
    }

    template<unsigned Bits, unsigned N>
    static void directRun(const Plan& p, const Word* src, Word* dst, unsigned size) {
        for (unsigned t = 0; t < size; ++t)
            dst[t] |= directLookup<Bits,N>(p.directTables.data(), src[t]);
    }

    template<unsigned Bits, unsigned N = 32/Bits>
    void directBuild() {
        if constexpr (N > 1) {
            if (used <= (N-1)*Bits) return directBuild<Bits,N-1>();
        }
        scan = directRun<Bits,N>;
        constexpr unsigned entries = 1u << Bits;
        directTables.resize(N*entries);
        for (auto r : rules) {
            Word mask = ((1u << r.width)-1) << (r.start%Bits);
            auto* table = directTables.data() + (r.start/Bits)*entries;
            for (unsigned x = 0; x < entries; ++x)
                if (!(x & mask)) table[x] |= r.parent;
        }
    }

    void build(Mode mode) {
        if (rules.front().width > partition(mode)) {
            initial = (Word{1} << rules.front().width) - 1;
            scan = [](const Plan& p, const Word* src, Word* dst, unsigned size) {
                for (unsigned t = 0; t < size; ++t)
                    if (!src[t]) dst[t] |= p.rules.front().parent;
            };
            return;
        }
        if (mode == Mode::Direct4) return directBuild<4>();
        if (partition(mode)==16) return directBuild<16>();
        if (mode == Mode::Direct) return directBuild<8>();
        unsigned stages = 0;
        for (auto r : rules)
            while ((1u << stages) < r.width) ++stages;
        using Selector = void (Plan::*)(unsigned);
        constexpr Selector selectors[] = {&Plan::select<0>, &Plan::select<1>, &Plan::select<2>,
                                          &Plan::select<3>, &Plan::select<4>, &Plan::select<5>};
        (this->*selectors[stages])((rules.size()+7)/8);
        for (unsigned rank = 0; rank < rules.size(); ++rank) {
            auto r = rules[rank];
            starts |= 1u << r.start;
            unsigned pos = r.start;
            for (unsigned i = 0; i < 5; ++i) {
                unsigned s = 1u << i;
                for (unsigned j = 0; j+s < r.width; j += 2*s)
                    reduce[i] |= 1u << (r.start+j);
                if ((r.start-rank) & s) {
                    move[i] |= 1u << pos;
                    pos -= s;
                }
            }
            for (unsigned x = 0; x < 256; ++x)
                if (x & (1u << (rank%8))) tables[rank/8][x] |= r.parent;
        }
    }
};

struct Layout {
    std::vector<Plan> plans;
    std::map<Word, Slot> slots;

    Layout(Mode mode, const std::map<Word,Word>& counts, const std::map<Word,Word>& parents) {
        std::vector<std::pair<Word,Word>> order(counts.begin(), counts.end());
        std::stable_sort(order.begin(), order.end(), [](auto a, auto b){ return a.second > b.second; });
        unsigned limit = partition(mode);
        // Each bin is one LUT input (direct) or a word (SWAR).
        std::vector<unsigned> bins;
        unsigned base = 0;
        for (auto [id,width] : order) {
            if (width > limit) {
                slots[id] = {base++, 0};
                plans.emplace_back();
                plans.back().rules.push_back({0,width,parents.at(id)});
                continue;
            }
            unsigned b = 0;
            while (b < bins.size() && bins[b]+width > limit) ++b;
            if (b == bins.size()) bins.push_back(0);
            unsigned index = base + b/(32/limit);
            unsigned start = (b*limit)%32 + bins[b];
            bins[b] += width;
            if (index == plans.size()) plans.emplace_back();
            auto& p = plans[index];
            slots[id] = {index,start};
            p.used = std::max(p.used,start+width);
            p.rules.push_back({start,width,parents.at(id)});
        }
        for (auto& p : plans) p.build(mode);
    }
};
}
