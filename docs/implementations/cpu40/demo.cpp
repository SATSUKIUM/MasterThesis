// run.sh が測定用 main.cpp の先頭から Test の定義までを取り込む。
#include "methods.hpp"

int main() {
    std::cout.setstate(std::ios::failbit);  // 元実装の設定ログを抑制する。
    auto test = std::make_unique<Test>();

    // 付録の図と同じ4ヒット。ch % 3 - 1 の補正で中心は 3, 5, 4, 6 になる。
    Data data;
    const unsigned raw[] = {4, 5, 3, 7};
    for (unsigned ch = 0; ch < 4; ++ch) {
        data.push_back((uint64_t(TDC64H_V3::T_TDC) << 58)
                       | (uint64_t(ch) << 51) | (uint64_t(raw[ch]) << 12));
    }

    // 負の round では測定値を出力しない。元の比較対象すべてについて
    // 参照実装と全ビンの親マスク、発火時刻列が一致することを確認する。
    test->run(data, -1, 0, 0);

    // C_onepass は最後まで時間方向のまま。表示用にだけビンごとに束ねる。
    auto timeMask = [&](unsigned t) {
        unsigned mask = 0;
        for (unsigned g = 0; g < 4; ++g)
            mask |= ((test->fast.parents[g][t / 64] >> (t % 64)) & 1u) << g;
        return mask;
    };
    auto show = [](const char* name, const auto& mask) {
        std::printf("%-15s", name);
        for (unsigned t = 0; t < 10; ++t) {
            unsigned m = mask[t];
            unsigned expected = (3 <= t && t <= 5) + 2 * (4 <= t && t <= 6);
            check(m == expected);
            std::printf(" %u", m);
        }
        std::puts("");
    };
    std::printf("%-15s 0 1 2 3 4 5 6 7 8 9\n", "bin");
    show("Direct16",       test->direct.trigger.GetTimeRegion());
    show("D16_index",      test->indexed.trigger.GetTimeRegion());
    show("Sparse16_index", test->sparse.trigger.GetTimeRegion());
    show("ByteSkip",  test->skip.mask);
    std::array<unsigned, 10> view{};
    for (unsigned t = 0; t < view.size(); ++t) view[t] = timeMask(t);
    show("C_onepass", view);
    show("WordLUT",   test->word.mask);
    show("RowLUT",    test->rows.mask);
    check(test->fast.edges == Times{4});
    std::printf("rising edge = %u\n", test->fast.edges.front());

    // 入力なしの次のHBFに前回の成立ビットが残らないことも確認する。
    Data empty;
    test->run(empty, -1, 0, 0);
    check(test->fast.edges.empty());
}
