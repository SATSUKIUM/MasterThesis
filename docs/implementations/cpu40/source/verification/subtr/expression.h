#pragma once
// One dispatch per operator per HBF. Four parent planes in this fixture.
template<class Plane>
struct TimeExpression {
    static constexpr unsigned words=std::tuple_size<Plane>::value;
    using Kernel = void (*)(Plane&, const Plane&, const Plane&);
    struct Step { Kernel apply; size_t a,b; };
    std::vector<Step> steps;
    std::vector<Plane> scratch;
    size_t output=0;
    bool enabled=false;

    template<char Op, bool SIMD>
    static void apply(Plane& dst, const Plane& a, const Plane& b) {
        if constexpr (SIMD) {
            for (unsigned i=0; i<words; i+=2) {
                auto x=vld1q_u64(&a[i]), y=vld1q_u64(&b[i]);
                if constexpr (Op=='&') x=vandq_u64(x,y);
                if constexpr (Op=='|') x=vorrq_u64(x,y);
                if constexpr (Op=='!') x=veorq_u64(x,vdupq_n_u64(~uint64_t{0}));
                vst1q_u64(&dst[i],x);
            }
        } else {
#pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
            for (unsigned i=0; i<words; ++i) {
                if constexpr (Op=='&') dst[i]=a[i]&b[i];
                if constexpr (Op=='|') dst[i]=a[i]|b[i];
                if constexpr (Op=='!') dst[i]=~a[i];
            }
        }
    }
    void compile(std::string formula, bool simd) {
        LogiCalc parser;
        const auto& tokens=parser.SetFormula(formula);
        steps.clear();
        std::vector<size_t> stack;
        auto pop=[&] {
            check(!stack.empty());
            auto n=stack.back();
            stack.pop_back();
            return n;
        };
        auto emit=[&](char op,size_t a,size_t b) {
            Kernel fn;
            switch (op) {
                case '&': fn=simd ? apply<'&',true> : apply<'&',false>; break;
                case '|': fn=simd ? apply<'|',true> : apply<'|',false>; break;
                case '!': fn=simd ? apply<'!',true> : apply<'!',false>; break;
                default: throw std::invalid_argument("operator");
            }
            steps.push_back({fn,a,b});
            return 4+steps.size()-1;
        };
        for (const auto& token : tokens) {
            if (token=="d") { pop(); continue; }
            if (token=="x") {
                auto b=pop(), a=pop();
                stack.push_back(b);
                stack.push_back(a);
            } else if (token=="!" || token=="&" || token=="|") {
                auto b=pop();
                auto a=token=="!" ? b : pop();
                stack.push_back(emit(token[0],a,b));
            } else {
                auto id=std::stoul(token);
                check(id<4);
                stack.push_back(id);
            }
        }
        output=pop();
        // TriggerMap::LookUp returns false outside its 2^(maxID+1) table.
        for (int i=parser.GetSigMax()+1; i<4; ++i) {
            auto clear=emit('!',i,i);
            output=emit('&',output,clear);
        }
        scratch.resize(steps.size());
        enabled=true;
    }
    const Plane& run(const std::array<Plane,4>& parents) {
        auto plane=[&](size_t i) -> const Plane& {
            return i<4 ? parents[i] : scratch[i-4];
        };
        for (size_t i=0; i<steps.size(); ++i) {
            const auto& s=steps[i];
            s.apply(scratch[i],plane(s.a),plane(s.b));
        }
        return plane(output);
    }
};
