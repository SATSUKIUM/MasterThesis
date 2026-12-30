#pragma once
#include <array>
#include <vector>
#include <cstdint>
#include <algorithm>
#include <cstring>

// One FEM, 40 channels, 5-bin windows. (2j, 2j+1) feed group j%4.
namespace lut40 {
constexpr unsigned bins=131072;
using Table=std::array<uint8_t,16>;
using Times=std::vector<uint32_t>;

struct Parents {
    std::array<uint8_t,bins> mask{};
    std::array<uint64_t,bins/64> active{};
    std::array<uint64_t,bins/4096> blocks{};
    Times times;
    Parents() { times.reserve(bins/2); }
    void add(unsigned t,unsigned m) {
        mask[t]|=m;
        active[t/64]|=uint64_t(1)<<(t%64);
        blocks[t/4096]|=uint64_t(1)<<((t/64)%64);
    }
    template<class F> void visit(F apply) {
        for (unsigned b=0;b<blocks.size();++b)
            for (uint64_t w=blocks[b];w;w&=w-1) {
                unsigned i=64*b+__builtin_ctzll(w);
                for (uint64_t a=active[i];a;a&=a-1)
                    apply(64*i+__builtin_ctzll(a));
            }
    }
    void reset() {
        visit([&](unsigned t){mask[t]=0;});
        active.fill(0);
        blocks.fill(0);
        times.clear();
    }
    void finish(const Table& lut) {
        // A whole gap, including a trailing gap, contributes at most
        // one transition to lut[0]. A virtual high suppresses bin zero.
        unsigned next=0;
        bool prev=true;
        auto emit=[&](unsigned t,bool value) {
            if (!prev && value) times.push_back(t);
            prev=value;
        };
        visit([&](unsigned t){
            if (next<t) emit(next,lut[0]);
            emit(t,lut[mask[t]]);
            next=t+1;
        });
        if (next<bins) emit(next,lut[0]);
    }
};

// Two LUTs. Partial results grow monotonically during Mark. Repeated
// contributions are safe because the four parent bits are combined by OR.
struct ByteLUT : Parents {
    static constexpr unsigned stride=bins+8;
    std::array<uint8_t,5*stride> input{};
    std::array<uint8_t,256> first{};
    std::vector<unsigned> dirty;
    ByteLUT() {
        dirty.reserve(40*512);
        for (unsigned i=0;i<256;++i)
            for (unsigned g=0;g<4;++g)
                if (((i>>(2*g))&3)==3) first[i]|=1u<<g;
    }
    void reset() {
        // The extra bytes per plane permit clearing clipped windows.
        for (auto i:dirty) std::memset(input.data()+i,0,5);
        dirty.clear();
        Parents::reset();
    }
    template<bool SkipEmpty> void mark(unsigned ch,unsigned lo,unsigned hi) {
        unsigned offset=(ch/8)*stride+lo;
        dirty.push_back(offset);
        auto* p=input.data()+offset;
        uint8_t bit=1u<<(ch%8);
        if constexpr (SkipEmpty) {
            // On a completely blank window one channel cannot complete a pair.
            // Byte-wise access keeps the shortcut endian- and alignment-safe.
            if (hi-lo==4 && !(p[0]|p[1]|p[2]|p[3]|p[4])) {
                std::memset(p,bit,5);
                return;
            }
        }
        for (unsigned i=0;i<=hi-lo;i++) {
            p[i]|=bit;
            auto m=first[p[i]];
            if (m) add(lo+i,m);
        }
    }
};

// Hybrid. Intersect new bits with the accumulated partner word. The
// present bitmap guards both reads against stale bits from earlier HBFs.
struct WordLUT : Parents {
    std::array<uint64_t,bins/64> present{};
    std::array<std::array<uint64_t,bins/64>,40> planes{};
    void reset() {
        present.fill(0);
        Parents::reset();
    }
    void update(unsigned ch,unsigned w,uint64_t bits) {
        const auto valid=present[w];
        present[w]=valid|(uint64_t(1)<<ch);
        auto &v=planes[ch][w];
        v=(valid>>ch & 1) ? v|bits : bits;
        if (!(valid>>(ch^1) & 1)) return;
        auto both=planes[ch^1][w]&bits;
        for (;both;both&=both-1)
            add(64*w+__builtin_ctzll(both),1u<<((ch/2)%4));
    }
    void mark(unsigned ch,unsigned lo,unsigned hi) {
        uint64_t left=~uint64_t(0)<<(lo%64), right=~uint64_t(0)>>(63-hi%64);
        if (lo/64==hi/64) update(ch,lo/64,left&right);
        else {
            update(ch,lo/64,left);
            update(ch,hi/64,right);
        }
    }
};

// Dense alternative. One extra word allows a branch-free spill. The final
// LUT is read for nonzero parents and once per gap.
struct DenseLUT : Parents {
    using Plane=std::array<uint64_t,bins/64+1>;
    std::array<Plane,40> inputs{};
    void reset() {
        std::memset(inputs.data(),0,sizeof(inputs));
        Parents::reset();
    }
    void mark(unsigned ch,unsigned lo,unsigned hi) {
        auto *dst=inputs[ch].data()+lo/64;
        unsigned pos=lo%64;
        uint64_t bits=(uint64_t(2)<<(hi-lo))-1;
        dst[0]|=bits<<pos;
        dst[1]|=(bits>>1)>>(63-pos);
    }
    void collect() {
        for (unsigned w=0;w<bins/64;++w) {
            uint64_t m[4]{};
            #pragma clang loop unroll(full)
            for (unsigned j=0;j<20;++j)
                m[j%4]|=inputs[2*j][w]&inputs[2*j+1][w];
            for (auto bits=m[0]|m[1]|m[2]|m[3];bits;bits&=bits-1) {
                unsigned b=__builtin_ctzll(bits);
                unsigned v=0;
                for (unsigned g=0;g<4;++g) v|=((m[g]>>b)&1)<<g;
                add(w*64+b,v);
            }
        }
    }
};

// Contiguous 40-channel rows. Mark one or two words and consume each
// cache line in order in the reduction. Separate from DenseLUT for comparison.
struct RowLUT : Parents {
    std::array<std::array<uint64_t,40>,bins/64> rows{};
    void reset() {
        std::memset(rows.data(),0,sizeof(rows));
        Parents::reset();
    }
    void mark(unsigned ch,unsigned lo,unsigned hi) {
        uint64_t a=~uint64_t(0)<<(lo%64),b=~uint64_t(0)>>(63-hi%64);
        if(lo/64==hi/64) rows[lo/64][ch]|=a&b;
        else {rows[lo/64][ch]|=a;rows[hi/64][ch]|=b;}
    }
    void collect() {
        for (unsigned w=0;w<bins/64;++w) {
            auto& x=rows[w];
            uint64_t p[4]{};
            #pragma clang loop unroll(full)
            for(unsigned j=0;j<20;++j) p[j%4]|=x[2*j]&x[2*j+1];
            for(auto bits=p[0]|p[1]|p[2]|p[3];bits;bits&=bits-1) {
                unsigned b=__builtin_ctzll(bits),v=0;
                for(unsigned g=0;g<4;++g) v|=((p[g]>>b)&1)<<g;
                add(w*64+b,v);
            }
        }
    }
};
} // namespace lut40
