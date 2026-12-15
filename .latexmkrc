$latex = 'platex -kanji=utf8 -interaction=nonstopmode -halt-on-error -file-line-error %O %S';
$bibtex = 'pbibtex %O %B';
$dvipdf = 'dvipdfmx %O -o %D %S';
$pdf_mode = 3;
$max_repeat = 5;
$do_cd = 1;

# 中間ファイルをビルド用ディレクトリに置き、PDFとSyncTeXを out/ に渡す。
use File::Basename qw(dirname);
use Cwd qw(getcwd);
my $thesis_root = getcwd();
while (!-f "$thesis_root/.latexmkrc" || !-f "$thesis_root/src/main.tex") {
    my $parent = dirname($thesis_root);
    die "MasterThesis root not found from the build directory.\n" if $parent eq $thesis_root;
    $thesis_root = $parent;
}
$out_dir = "$thesis_root/build/latexmk";
$out2_dir = "$thesis_root/out";
