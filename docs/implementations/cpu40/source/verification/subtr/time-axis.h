#pragma once
#include <arm_neon.h>
#include "expression.h"

// Benchmark-only equivalent of the one-FEM TDC64H_V3 configuration in Trial.
// Keep everything in time order until the comparison outside the timed section.
struct TimeAxis {
    static constexpr unsigned words = ticks/64;
    static_assert(ticks%128 == 0);
    using Plane = std::array<uint64_t,words>;
    struct Group { unsigned first, width, parent; };
    std::vector<Group> groups;
    std::vector<Plane> inputs;
    std::array<Plane,4> parents;
    Plane result;
    TimeExpression<Plane> expression;
    std::vector<Word> edges;
    bool direct, neon;

    TimeAxis(const std::vector<unsigned>& widths, bool hasDirect, bool useNeon)
        : direct(hasDirect), neon(useNeon) {
        unsigned first=0;
        for (unsigned n : widths) {
            check(n>0);
            groups.push_back({first,n,unsigned(groups.size()%4)});
            first+=n;
        }
        inputs.resize(first);
    }
    void reset() {
        for (auto& x : inputs) x.fill(0);
        for (auto& x : parents) x.fill(0);
    }
    // Same channel-major traversal, delay, clipping and five-tick window as Trigger::Mark.
    template<class Index>
    __attribute__((noinline)) void markIndexed(const Data& data, Index indexFor) {
        for (unsigned ch=0; ch<inputs.size()+direct; ++ch) {
            bool sub=ch<inputs.size();
            auto& dst=sub ? inputs[ch] : parents[3];
            auto* activity=indexFor(ch);
            int delay=sub ? int(ch%3)-1 : 0;
            for (auto raw : data) {
                TDC64H_V3::tdc64 d;
                if (TDC64H_V3::Unpack(raw,&d)!=TDC64H_V3::T_TDC || d.ch!=int(ch)) continue;
                unsigned hit=d.tdc4n+delay;
                if (hit>=ticks-2) continue;
                if (activity) {
                    // A five-tick window touches at most two words.
                    unsigned first=(hit<2 ? 0 : hit-2)/64, last=(hit+2)/64;
                    (*activity)[first/64] |= uint64_t{1}<<(first%64);
                    if (last!=first) (*activity)[last/64] |= uint64_t{1}<<(last%64);
                }
                for (int k=-2; k<=2; ++k) {
                    unsigned t=hit+k;
                    if (t<ticks) dst[t/64] |= uint64_t{1}<<(t%64);
                }
            }
        }
    }
    using Bitmap=std::array<uint64_t,words/64>;
    static_assert(words%64==0);
    void mark(const Data& data) {
        markIndexed(data,[](unsigned) -> Bitmap* { return nullptr; });
    }
    template<bool SIMD, unsigned N>
    static void combine(const Plane* in, Plane& out, unsigned width) {
        const unsigned count=N ? N : width;
        if constexpr (SIMD) {
            for (unsigned t=0; t<words; t+=2) {
                auto x=vld1q_u64(&in[0][t]);
                for (unsigned i=1; i<count; ++i)
                    x=vandq_u64(x,vld1q_u64(&in[i][t]));
                vst1q_u64(&out[t],vorrq_u64(x,vld1q_u64(&out[t])));
            }
        } else {
#pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
            for (unsigned t=0; t<words; ++t) {
                auto x=in[0][t];
#pragma clang loop vectorize(disable) interleave(disable)
                for (unsigned i=1; i<count; ++i) x &= in[i][t];
                out[t] |= x;
            }
        }
    }
    template<bool SIMD>
    __attribute__((noinline)) void merge() {
        for (auto g : groups) {
            auto* in=inputs.data()+g.first;
            auto& out=parents[g.parent];
            switch (g.width) {
                case 2: combine<SIMD,2>(in,out,2); break;
                case 3: combine<SIMD,3>(in,out,3); break;
                case 4: combine<SIMD,4>(in,out,4); break;
                default: combine<SIMD,0>(in,out,g.width);
            }
        }
    }
    void merge() { if (neon) merge<true>(); else merge<false>(); }
    // Fixed benchmark expression (0 & 1) | (2 & 3).
    template<bool SIMD>
    __attribute__((noinline)) void evaluate() {
        if constexpr (SIMD) {
            for (unsigned t=0; t<words; t+=2) {
                auto a=vandq_u64(vld1q_u64(&parents[0][t]),vld1q_u64(&parents[1][t]));
                auto b=vandq_u64(vld1q_u64(&parents[2][t]),vld1q_u64(&parents[3][t]));
                vst1q_u64(&result[t],vorrq_u64(a,b));
            }
        } else {
#pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
            for (unsigned t=0; t<words; ++t)
                result[t]=(parents[0][t]&parents[1][t]) | (parents[2][t]&parents[3][t]);
        }
    }
    std::vector<Word>* scan() {
        merge();
        return finish();
    }
    std::vector<Word>* finish() {
        const Plane* bits=&result;
        if (expression.enabled) bits=&expression.run(parents);
        else if (neon) evaluate<true>(); else evaluate<false>();
        edges.clear();
        uint64_t previous=1; // Trigger::Scan never emits tick 0.
        for (unsigned t=0; t<words; ++t) {
            uint64_t x=(*bits)[t], rising=x & ~((x<<1)|previous);
            previous=x>>63;
            while (rising) {
                edges.push_back(64*t+__builtin_ctzll(rising));
                rising &= rising-1;
            }
        }
        return &edges;
    }
    void verify(const Word* reference) const {
        for (unsigned t=0; t<ticks; ++t) {
            Word mask=0;
            for (unsigned p=0; p<4; ++p)
                mask |= ((parents[p][t/64]>>(t%64))&1u)<<p;
            check(mask==reference[t]);
        }
    }
};
