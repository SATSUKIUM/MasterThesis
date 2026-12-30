#pragma once
#include "time-axis.h"

struct Candidate : TimeAxis {
    enum Strategy { Dense, Common, PerGroup, First, Intersection };
    Strategy strategy;
    bool partial;
    std::vector<Bitmap> maps;
    std::vector<Bitmap*> byChannel;

    Candidate(const std::vector<unsigned>& widths,bool direct,Strategy s,bool clearTouched)
        : TimeAxis(widths,direct,false),strategy(s),partial(clearTouched) {
        expression.compile(formula,false);
        maps.resize(s==Dense ? 0 : s==Common ? 1 : s==Intersection ? inputs.size() : groups.size());
        byChannel.resize(inputs.size()+direct,nullptr);
        for (unsigned g=0;g<groups.size();++g) {
            auto group=groups[g];
            for (unsigned k=0;k<group.width;++k) {
                unsigned ch=group.first+k;
                if (s==Dense || (s==First && k)) continue;
                byChannel[ch]=&maps[s==Common ? 0 : s==Intersection ? ch : g];
            }
        }
        TimeAxis::reset();
    }
    template<class F>
    static void visit(unsigned block,uint64_t bits,F fn) {
        while (bits) {
            fn(64*block+__builtin_ctzll(bits));
            bits &= bits-1;
        }
    }
    void clear() {
        if (partial) {
            // Only Intersection keeps an exact dirty set for every input.
            for (unsigned ch=0; ch<inputs.size(); ++ch)
                for (unsigned b=0; b<maps[ch].size(); ++b)
                    visit(b,maps[ch][b],[&](unsigned w){inputs[ch][w]=0;});
            for (auto& x:parents) x.fill(0);
        } else reset();
        for (auto& m:maps) m.fill(0);
    }
    void record(const Data& data) {
        if (strategy==Dense) mark(data);
        else markIndexed(data,[&](unsigned ch){return byChannel[ch];});
    }
    template<Strategy S>
    uint64_t candidates(unsigned g,unsigned b) const {
        auto group=groups[g];
        if constexpr (S==Common) return maps[0][b];
        if constexpr (S==First || S==PerGroup) return maps[g][b];
        uint64_t bits=maps[group.first][b];
        for (unsigned k=1;k<group.width;++k) bits &= maps[group.first+k][b];
        return bits;
    }
    template<Strategy S,bool Count=false>
    unsigned reduce() {
        unsigned n=0;
        for (unsigned g=0;g<groups.size();++g) {
            auto group=groups[g];
            const Plane* in=inputs.data()+group.first;
            auto& dst=parents[group.parent];
            for (unsigned b=0;b<words/64;++b) {
                uint64_t bits=candidates<S>(g,b);
                if constexpr (Count) n+=__builtin_popcountll(bits);
                else visit(b,bits,[&](unsigned w){
                    uint64_t v=in[0][w];
                    if (group.width==2) v &= in[1][w];
                    else for (unsigned k=1;k<group.width;++k) v &= in[k][w];
                    dst[w] |= v;
                });
            }
        }
        return n;
    }
    template<bool Count=false> unsigned collect() {
        switch (strategy) {
            case Common: return reduce<Common,Count>();
            case PerGroup: return reduce<PerGroup,Count>();
            case First: return reduce<First,Count>();
            case Intersection: return reduce<Intersection,Count>();
            default:
                if constexpr (!Count) merge<false>();
                return groups.size()*words;
        }
    }
};

void compareCandidates(std::string label,std::vector<unsigned> widths,bool direct,
                       unsigned hits,int repeats,bool boundary=false) {
    using C=Candidate;
    const char* labels[]={"C","C1","C2","C3","C4","C4-clear"};
    constexpr int count=std::size(labels);
    std::unique_ptr<C> axes[count];
    for (int i=0;i<count;++i)
        axes[i]=std::make_unique<C>(widths,direct,C::Strategy(std::min(i,4)),i==5);
    Trial ref(Mode::Legacy,widths,direct);
    unsigned channels=std::accumulate(widths.begin(),widths.end(),unsigned(direct));
    for (int r=-5;r<repeats;++r) {
        Data data=generate(channels,hits,1234+r);
        if (boundary && r%2)
            for (unsigned t : {0u,2u,63u,64u,128u,4095u,4096u,ticks-3,ticks-1})
                for (unsigned c=0;c<channels;++c)
                    data.push_back((uint64_t(TDC64H_V3::T_TDC)<<58)|(uint64_t(c)<<51)|(uint64_t(t)<<12));
        ref.reset();
        ref.mark(data);
        auto* expected=ref.scan();
        for (int j=0;j<count;++j) {
            int i=(r+count+j)%count;
            auto& a=*axes[i];
            auto t0=Clock::now();
            a.clear();
            auto t1=Clock::now();
            a.record(data);
            auto t2=Clock::now();
            a.collect();
            auto t3=Clock::now();
            auto* edges=a.finish();
            auto t4=Clock::now();
            check(*expected==*edges);
            a.verify(ref.trigger.GetTimeRegion());
            if (r>=0 && !boundary)
                std::cerr<<label<<','<<hits<<','<<r<<','<<labels[i]<<','<<us(t0,t1)<<','
                    <<us(t1,t2)<<','<<us(t2,t3)<<','<<us(t0,t4)<<','<<edges->size()<<','
                    <<us(t2,t4)<<','<<a.collect<true>()<<'\n';
        }
    }
}

int runCandidates(int argc,char** argv) {
    std::cout.setstate(std::ios::failbit);
    int n=argc>1 ? std::stoi(argv[1]) : 101;
    formula="RPN 0 1 | 2 ! & 3 | !";
    compareCandidates("boundary",{1,2,3,4,7,17},true,0,6,true);
    formula=argc>2 ? argv[2] : baseline;
    std::cerr<<"case,hits_per_ch,round,mode,reset_us,mark_us,merge_us,total_us,edges,scan_us,candidates\n";
    for (unsigned hits : {0,16,64,128,256,512})
        compareCandidates("pairs",std::vector<unsigned>(20,2),false,hits,n);
    compareCandidates("mixed",{7,5,4,4,3,3,3,2,2,2,2,2},true,16,n);
    compareCandidates("wide",{17,9,7,3,2,2},false,16,n);
    return 0;
}
