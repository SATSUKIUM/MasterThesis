#include "trigger.hpp"
#include <cstdio>
#include <memory>
#define CANDIDATES
#define main original_main
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wreturn-type"
#include <bench.cxx>
#pragma clang diagnostic pop
#undef main

using namespace lut40;
static_assert(bins==ticks);
template<class F> void decode(const Data& data,F deposit) {
    for (auto raw:data) {
        TDC64H_V3::tdc64 d;
        if (TDC64H_V3::Unpack(raw,&d)!=TDC64H_V3::T_TDC || unsigned(d.ch)>=40) continue;
        int hit=d.tdc4n+d.ch%3-1;
        if (hit<0 || hit>=int(ticks)-2) continue;
        deposit(d.ch,std::max(0,hit-2),hit+2);
    }
}

void validateFinal() {
    auto p=std::make_unique<Parents>();
    // Compare every 4-input truth table with a dense scan of a short
    // pattern plus its return to empty; include gaps across word boundaries.
    for (unsigned i=0;i<16;++i) p->add(62+i,i);
    p->add(4096,15);
    p->add(ticks-1,3);
    for (unsigned code=0;code<65536;++code) {
        Table lut{};
        for (int i=0;i<16;i++) lut[i]=(code>>i)&1;
        p->times.clear();
        p->finish(lut);
        Times expected;
        for (unsigned i=62;i<=78;i++)
            if (lut[p->mask[i]]&&!lut[p->mask[i-1]]) expected.push_back(i);
        if (lut[15]&&!lut[0]) expected.push_back(4096);
        if (lut[0]&&!lut[15]) expected.push_back(4097);
        if (lut[3]&&!lut[0]) expected.push_back(ticks-1);
        check(p->times==expected);
    }
}

struct Test {
    std::vector<unsigned> sizes=std::vector<unsigned>(20,2);
    Trial ref{Mode::Legacy,sizes,false}, direct{Mode::Direct16,sizes,false},
          indexed{Mode::Direct16,sizes,false}, sparse{Mode::Sparse16,sizes,false};
    Candidate c{sizes,false,Candidate::Dense,false},fast{sizes,false,Candidate::Dense,false};
    ByteLUT bytes,skip;
    DenseLUT dense;
    RowLUT rows;
    WordLUT word;
    Table lut{};
    Test() {
        indexed.trigger.EnableIndexedMark();
        sparse.trigger.EnableIndexedMark();
        TriggerMap map;
        map.MakeTable(formula);
        for (unsigned i=0;i<16;i++)lut[i]=map.LookUp(i);
    }
    void run(Data& data,int round,unsigned hits,unsigned trial) {
        ref.reset();ref.mark(data);
        const auto& expected=*ref.scan();
        auto gold=ref.trigger.GetTimeRegion();
        constexpr const char* names[]={"Direct16","D16_index","Sparse16_index","C","C_onepass","ByteLUT","WordLUT","ByteSkip","DenseLUT","RowLUT"};
        constexpr int count=std::size(names);
        for (int j=0;j<count;++j) {
            int mode=(round+count+j+trial)%count;
            auto& d=mode==0?direct:mode==1?indexed:sparse;
            auto& axis=mode==3?c:fast;
            Parents* methods[]={&bytes,&word,&skip,&dense,&rows};
            Parents& p=*methods[mode<5 ? 0 : mode-5];
            const Times* edges;
            auto t0=Clock::now();
            if (mode<3) d.reset();
            else if (mode<5) axis.clear();
            else if (mode==5) bytes.reset();
            else if(mode==6) word.reset();
            else if(mode==7) skip.reset();
            else if(mode==8) dense.reset();
            else rows.reset();
            auto t1=Clock::now();
            if (mode<3) d.mark(data);
            else if (mode==3) axis.record(data);
            else if (mode==4) decode(data,[&](unsigned ch,unsigned lo,unsigned hi){
                auto& x=axis.inputs[ch];
                uint64_t a=~uint64_t(0)<<(lo%64),b=~uint64_t(0)>>(63-hi%64);
                if(lo/64==hi/64) x[lo/64]|=a&b;
                else {x[lo/64]|=a;x[hi/64]|=b;}
            });
            else if (mode==5) decode(data,[&](auto... args){bytes.mark<false>(args...);});
            else if(mode==6) decode(data,[&](auto... args){word.mark(args...);});
            else if(mode==7) decode(data,[&](auto... args){skip.mark<true>(args...);});
            else if(mode==8) decode(data,[&](auto... args){dense.mark(args...);});
            else decode(data,[&](auto... args){rows.mark(args...);});
            auto t2=Clock::now();
            if (mode<3) edges=d.scan();
            else if (mode<5) {axis.collect();edges=axis.finish();}
            else {
                if(mode==8) dense.collect();
                if(mode==9) rows.collect();
                p.finish(lut);
                edges=&p.times;
            }
            auto t3=Clock::now();
            if (*edges!=expected) {
                fprintf(stderr,"time mismatch %s r%d: %zu vs %zu\n",names[mode],round,edges->size(),expected.size());
                check(false);
            }
            if (mode<3) check(!memcmp(gold,d.trigger.GetTimeRegion(),ticks*sizeof(Word)));
            else if(mode<5) axis.verify(gold);
            else for(unsigned t=0;t<ticks;t++)check(p.mask[t]==gold[t]);
            if(round>=0) printf("%u,%u,%d,%s,%zu,%.4f,%.4f,%.4f,%.4f\n",
                trial,hits,round,names[mode],edges->size(),us(t0,t1),us(t1,t2),us(t2,t3),us(t0,t3));
        }
    }
};
int main() {
    std::cout.setstate(std::ios::failbit);
    validateFinal();
    for (auto expr:{baseline,std::string("!(0 | 1 | 2 | 3)"),std::string("0 | 1"),std::string("!0 & (1 | 2 | 3)")}) {
        formula=expr;
        auto test=std::make_unique<Test>();
        Data boundary;
        for(unsigned t:{0u,1u,2u,31u,63u,64u,128u,4095u,4096u,ticks-4,ticks-3,ticks-1})
            for(unsigned ch=0;ch<40;++ch)
                boundary.push_back((uint64_t(TDC64H_V3::T_TDC)<<58)|(uint64_t(ch)<<51)|(uint64_t(t)<<12));
        Data empty;
        test->run(boundary,-1,0,0);
        test->run(empty,-1,0,0);
        auto data=generate(40,256,777);
        std::shuffle(data.begin(),data.end(),std::mt19937(888));
        test->run(data,-1,0,0);
        test->run(empty,-1,0,0);
    }
    formula=baseline;
    puts("trial,hits_ch,round,mode,edges,reset_us,mark_us,scan_us,total_us");
    for(unsigned trial=1;trial<=3;trial++) for(unsigned hits:{16u,64u,256u,512u}) {
        auto test=std::make_unique<Test>();
        for(int r=-5;r<101;++r) {
            auto data=generate(40,hits,1234+r);
            test->run(data,r,hits,trial);
        }
    }
}
