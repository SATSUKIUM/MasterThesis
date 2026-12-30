#include <chrono>
#include <random>
#include <numeric>
#include <stdexcept>
#include "Trigger.cxx"

using namespace subtr;
using Clock = std::chrono::steady_clock;
using Data = std::vector<uint64_t>;
using Counts = std::map<Word,Word>;
constexpr unsigned ticks = 131072;
const std::string baseline="(0 & 1) | (2 & 3)";
std::string formula=baseline;
#ifdef FAST16
constexpr Mode modes[] = {Mode::Legacy,Mode::Direct16,Mode::Fused16,Mode::Skip16,Mode::Sparse16};
const char* names[] = {"legacy","16bit","fused","skip","sparse"};
#elif defined(COMPARE_TIME)
constexpr Mode modes[] = {Mode::Legacy, Mode::Direct, Mode::Direct16};
#ifdef DYNAMIC
const char* names[] = {"legacy","8bit","16bit","C64-dyn","NEON-dyn","C64-fixed","NEON-fixed"};
#else
const char* names[] = {"legacy","8bit","16bit","C64","NEON"};
#endif
#elif defined(COMPARE_BITS)
constexpr Mode modes[] = {Mode::Legacy, Mode::Direct4, Mode::Direct, Mode::Direct16};
const char* names[] = {"legacy","4bit","8bit","16bit"};
#else
constexpr Mode modes[] = {Mode::Legacy, Mode::Direct, Mode::Swar};
const char* names[] = {"legacy","direct","swar"};

#endif
constexpr int variants = std::size(names);

void check(bool ok) {
    if (!ok) throw std::runtime_error("mismatch");
}

// Vary the packing, including repeated parents, uneven widths and 32 singletons.
void testLayouts() {
    std::mt19937 rng(42);
    for (unsigned k = 0; k < 512; ++k) {
        Counts counts, parents;
        unsigned n = k < 31 ? 1 : 1+rng()%40;
        for (unsigned i = 0; i < n; ++i) {
            counts[i] = k < 31 ? k+1 : k == 31 ? 1 : 1+rng()%(1+k%10);
            parents[i] = 1u << (rng()%32);
        }
        if (k == 31) for (unsigned i=0; i<32; ++i) counts[i]=1, parents[i]=1u<<i;
        for (auto mode : modes) {
            if (mode == Mode::Legacy) continue;
            Layout layout(mode,counts,parents);
            for (auto& p : layout.plans) {
                Word input[256], out[256]{};
                for (unsigned i=0; i<256; ++i)
                    input[i] = p.initial & (i==0 ? 0u : i<=32 ? 1u<<(i-1) : rng());
                p.scan(p,input,out,256);
                for (unsigned i=0; i<256; ++i) {
                    Word expected = 0;
                    for (auto r : p.rules)
                        if (!((input[i] >> r.start) & ((1u<<r.width)-1))) expected |= r.parent;
                    check(expected == out[i]);
                }
            }
        }
    }
}

struct Trial {
    Counts counts;
    Trigger trigger;
    explicit Trial(Mode mode, const std::vector<unsigned>& widths, bool direct) : trigger(mode) {
        trigger.SetTimeRegion(ticks);
        unsigned ch=0;
        for (unsigned i=0; i<widths.size(); ++i) {
            counts[i]=widths[i];
            for (unsigned j=0; j<widths[i]; ++j) {
                check(trigger.EntryTo(i%4,i,i,1,ch,int(ch%3)-1));
                ++ch;
            }
        }
        if (direct) check(trigger.EntryTo(3,UINT32_MAX,UINT32_MAX,1,ch,0));
        trigger.SetSubTimeRegion(ticks,counts);
        trigger.MakeTable(formula);
    }
    void reset() {
        trigger.ResetRegions(counts);
    }
    auto scan() { return trigger.Scan(); }
    void merge() { trigger.ScanSubTRandMarkMainTR(); }
    void mark(Data& data) {
        trigger.Mark(reinterpret_cast<unsigned char*>(data.data()),data.size()*8,1,SubTimeFrame::TDC64H_V3);
    }
};

Data generate(unsigned channels,unsigned hits,unsigned seed) {
    std::mt19937 rng(seed);
    Data data;
    for (unsigned i=0; i<hits; ++i) {
        for (unsigned ch=0; ch<channels; ++ch) {
            unsigned t = i%16 == 0 ? 100+i : rng()%ticks;
            data.push_back((uint64_t(TDC64H_V3::T_TDC)<<58) | (uint64_t(ch)<<51) | (uint64_t(t)<<12));
        }
    }
    return data;
}

double us(Clock::time_point a, Clock::time_point b) {
    return std::chrono::duration<double,std::micro>(b-a).count();
}
#ifdef COMPARE_TIME
#include "time-axis.h"
void testExpressions() {
    for (bool simd : {false,true}) {
        TimeAxis test({},false,simd);
        test.reset();
        for (unsigned i=0;i<4;++i)
            for (unsigned t=0;t<ticks;++t)
                if ((t>>i)&1) test.parents[i][t/64] |= uint64_t{1}<<(t%64);
        for (auto f : std::vector<std::string>{baseline,formula,"3","0 | 1","(0 | 1) & (2 | 3)",
                    "RPN 0 1 | 2 ! & 3 |","RPN 3 2 x d !","RPN 0 1 & 2 3 | & 1 |"}) {
            TriggerMap map;
            map.MakeTable(f);
            test.expression.compile(f,simd);
            const auto& bits=test.expression.run(test.parents);
            for (unsigned t=0;t<ticks;++t)
                check(((bits[t/64]>>(t%64))&1)==map.LookUp(t%16));
        }
    }
}
// Alternate both evaluators on the same already merged parent planes.
void expressionCost(int repeats) {
    std::cerr<<"round,mode,fixed_us,dynamic_us\n";
    for (bool neon : {false,true}) {
        TimeAxis axis(std::vector<unsigned>(20,2),false,neon);
        axis.expression.compile(baseline,neon);
        for (int r=-5;r<repeats;++r) {
            axis.reset();
            axis.mark(generate(40,16,1234+r));
            axis.merge();
            double elapsed[2];
            for (int j=0;j<2;++j) {
                int dyn=(r+6+j)%2;
                auto start=Clock::now();
                for (int k=0;k<32;++k) {
                    if (dyn) axis.expression.run(axis.parents);
                    else if (neon) axis.evaluate<true>();
                    else axis.evaluate<false>();
                    asm volatile("" ::: "memory");
                }
                elapsed[dyn]=us(start,Clock::now())/32;
            }
            check(axis.result==axis.expression.run(axis.parents));
            if (r>=0) std::cerr<<r<<','<<(neon?"NEON":"C64")<<','<<elapsed[0]<<','<<elapsed[1]<<'\n';
        }
    }
}
void boundaries() {
    std::vector<unsigned> widths{2,2,2,2};
    Trial ref(Mode::Legacy,widths,false);
    Data data;
    for (unsigned t : {0u,2u,63u,66u,129u,130u,191u,258u,ticks-3,ticks-1})
        for (unsigned ch=0; ch<8; ++ch)
            data.push_back((uint64_t(TDC64H_V3::T_TDC)<<58)|(uint64_t(ch)<<51)|(uint64_t(t)<<12));
    ref.reset();
    ref.mark(data);
    auto* expected=ref.trigger.Scan();
    check(std::find(expected->begin(),expected->end(),64)!=expected->end() ||
          std::find(expected->begin(),expected->end(),128)!=expected->end());
    for (bool neon : {false,true}) {
        TimeAxis time(widths,false,neon);
        time.expression.compile(formula,neon);
        time.reset();
        time.mark(data);
        check(*time.scan()==*expected);
        time.verify(ref.trigger.GetTimeRegion());
    }
}
#endif
void measure(std::string label,std::vector<unsigned> widths,unsigned hits,bool direct,int repeats) {
    int active=variants;
    std::unique_ptr<Trial> trial[variants];
#ifdef COMPARE_TIME
    TimeAxis scalar(widths,direct,false), simd(widths,direct,true);
#ifdef DYNAMIC
    scalar.expression.compile(formula,false);
    simd.expression.compile(formula,true);
    TimeAxis fixedScalar(widths,direct,false), fixedSimd(widths,direct,true);
    if (formula!=baseline) active-=2;
#endif
#endif
    for (unsigned i=0; i<std::size(modes); ++i) trial[i]=std::make_unique<Trial>(modes[i], widths, direct);
    unsigned channels=std::accumulate(widths.begin(),widths.end(),unsigned(direct));
    for (int r=-5; r<repeats; ++r) {
        auto data=generate(channels,hits,1234+r);
        std::vector<Word> *edges[variants];
        for (int j=0; j<active; ++j) {
            int i=(r+6+j)%active;
            auto sample = [&](auto& a) {
                auto start=Clock::now();
                a.reset();
                auto t1=Clock::now();
                a.mark(data);
                auto t2=Clock::now();
                edges[i]=a.scan();
                auto t3=Clock::now();
                // A second, independently reset pass isolates the subgroup scan.
                a.reset();
                a.mark(data);
                auto t4=Clock::now();
                a.merge();
                auto t5=Clock::now();
                if (r>=0) std::cerr<<label<<','<<hits<<','<<r<<','<<names[i]<<','<<us(start,t1)<<','
                    <<us(t1,t2)<<','<<us(t4,t5)<<','<<us(start,t3)<<','<<edges[i]->size()<<','<<us(t2,t3)<<'\n';
            };
#ifdef COMPARE_TIME
#ifdef DYNAMIC
            if (i>=5) sample(i==6 ? fixedSimd : fixedScalar);
            else
#endif
            if (!trial[i]) sample(i==4 ? simd : scalar);
            else
#endif
                sample(*trial[i]);
        }
        auto main=trial[0]->trigger.GetTimeRegion();
        for (int i=1;i<active;++i) {
            if (trial[i]) check(std::equal(main,main+ticks,trial[i]->trigger.GetTimeRegion()));
            check(*edges[0]==*edges[i]);
        }
#ifdef COMPARE_TIME
        scalar.verify(main);
        simd.verify(main);
#ifdef DYNAMIC
        if (active==variants) {
            fixedScalar.verify(main);
            fixedSimd.verify(main);
        }
#endif
#endif
        if (formula==baseline) check(hits==0 ? edges[0]->empty() : !edges[0]->empty());
    }
}
#ifdef COMPARE_BITS
// Uniform random input exercises the full LUT address space without TDC decoding.
void stress(int repeats) {
    Counts counts, parents;
    for (unsigned j=0; j<16; ++j) counts[j]=2, parents[j]=1u<<j;
    std::vector<Layout> layouts;
    for (int i=1; i<variants; ++i) layouts.emplace_back(modes[i],counts,parents);
    std::mt19937 rng(2424);
    std::vector<Word> input(ticks), output(ticks), expected(ticks);
    for (int r=-5; r<repeats; ++r) {
        for (unsigned t=0; t<ticks; ++t) {
            input[t]=rng();
            expected[t]=0;
            for (unsigned j=0; j<16; ++j)
                if (!(input[t] & (3u<<(2*j)))) expected[t] |= 1u<<j;
        }
        for (int j=0; j<variants-1; ++j) {
            int i=(r+6+j)%(variants-1);
            auto& p=layouts[i].plans.at(0);
            std::fill(output.begin(), output.end(), 0);
            auto start=Clock::now();
            p.scan(p,input.data(),output.data(),ticks);
            auto end=Clock::now();
            check(output==expected);
            if (r>=0) std::cerr<<"uniform,,"
                <<r<<','<<names[i+1]<<",,,"<<us(start,end)<<",,,\n";
        }
    }
}
#endif
#ifdef FAST16
// Count the union of clipped windows independently of the timed runs.
void countTicks(int repeats) {
    std::cerr<<"hits_per_ch,round,touched_ticks\n";
    for (unsigned hits : {0,16,64,128,256,512}) {
        for (int r=0;r<repeats;++r) {
            std::vector<bool> touched(ticks);
            for (auto raw : generate(40,hits,1234+r)) {
                TDC64H_V3::tdc64 d;
                TDC64H_V3::Unpack(raw,&d);
                unsigned hit=d.tdc4n+d.ch%3-1;
                if (hit<ticks-2)
                    for (int k=-2;k<=2;++k)
                        if (hit+k<ticks) touched[hit+k]=true;
            }
            std::cerr<<hits<<','<<r<<','<<std::count(touched.begin(),touched.end(),true)<<'\n';
        }
    }
}
void edgeTest() {
    auto saved=formula;
    for (auto f : {"RPN 0 !","RPN 0 3 | !","(0 & 1) | (2 & 3)"}) {
        formula=f;
        for (auto widths : std::vector<std::vector<unsigned>>{{},{1},{2,3,4,17},{16,16,8},{31,17,15,8,7,2}}) {
            std::unique_ptr<Trial> all[variants];
            for (int i=0;i<variants;++i) all[i]=std::make_unique<Trial>(modes[i],widths,true);
            for (auto t : {2u,64u,128u,ticks-4,0u,192u}) {
                Data d;
                if (t) for (unsigned c=0;c<=std::accumulate(widths.begin(),widths.end(),0u);++c)
                    d.push_back((uint64_t(TDC64H_V3::T_TDC)<<58)|(uint64_t(c)<<51)|(uint64_t(t)<<12));
                std::vector<Word>* ref=nullptr;
                for (auto& a : all) {
                    a->reset();
                    a->mark(d);
                    auto* e=a->scan();
                    if (!ref) ref=e;
                    check(*ref==*e);
                    auto* main=all[0]->trigger.GetTimeRegion();
                    check(std::equal(main,main+ticks,a->trigger.GetTimeRegion()));
                }
            }
        }
    }
    formula=saved;
}
#endif
#ifdef CANDIDATES
#include "candidates.h"
#endif
#ifdef MARQ
#include "marq/compare.h"
#endif
#ifdef AMC_TEST
#include "marq/bandwidth.h"
#endif
#ifdef INDEXED
#include "marq/indexed.h"
#endif
#ifdef PARALLEL_MARQ
#include "marq/parallel.h"
#endif
int main(int argc,char** argv) {
#ifdef PARALLEL_MARQ
    return runParallel(argc,argv);
#endif
#ifdef INDEXED
    return runIndexed(argc,argv);
#endif
#ifdef AMC_TEST
    return bandwidth(argc,argv);
#endif
#ifdef MARQ
    return runMarq(argc,argv);
#endif
#ifdef CANDIDATES
    return runCandidates(argc,argv);
#endif
    std::cout.setstate(std::ios::failbit);
    testLayouts();
#ifdef FAST16
    if (argc>2) formula=argv[2];
    if (formula=="--counts") { countTicks(std::stoi(argv[1])); return 0; }
    edgeTest();
#endif
#ifdef COMPARE_TIME
    boundaries();
#ifdef DYNAMIC
    if (argc>2 && std::string(argv[2])=="--cost") {
        expressionCost(std::stoi(argv[1]));
        return 0;
    }
    if (argc>2) formula=argv[2];
    testExpressions();
#endif
#endif
    int n=argc>1 ? std::stoi(argv[1]) : 101;
    std::cerr<<"case,hits_per_ch,round,mode,reset_us,mark_us,merge_us,total_us,edges,scan_us\n";
    for (unsigned hits : {0,16,512}) measure("pairs",std::vector<unsigned>(20,2),hits,false,n);
#ifdef FAST16
    for (unsigned hits : {64,128,256}) measure("pairs",std::vector<unsigned>(20,2),hits,false,n);
#endif
    measure("mixed",{7,5,4,4,3,3,3,2,2,2,2,2},16,true,n);
    measure("wide",{17,9,7,3,2,2},16,false,n);
#ifdef COMPARE_BITS
    stress(n);
#endif
}
