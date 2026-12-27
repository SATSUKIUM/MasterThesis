"""Check the hand example and CPU/CUDA tables against a local logicfilter-metal checkout."""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import statistics
import sys

perf=Path(sys.argv[1])/'perf_lut'
source=Path(__file__).with_name('explanation.tex').read_text()
def rows(path):
    with (perf/path).open() as f:
        return list(csv.DictReader(f))

assert source.count(r'\section{')==6
assert source.count('$')%2==0
stack=[]
for op,name in re.findall(r'\\(begin|end)\{([^}]+)\}',source):
    if op=='begin':
        stack.append(name)
    else:
        assert stack.pop()==name
assert not stack
assert source.count('{')==source.count('}')
assert not re.search(r'\\(?:input|include|includegraphics)\b',source)
expected={}
for key,centers in zip('ABCDE',[[2],[3],[5],[6],[4,6]]):
    expected[key]=[int(any(abs(t-c)<=1 for c in centers)) for t in range(8)]
a,b,c,d,e=expected.values()
expected['G']=[(a[t]&b[t])|(c[t]&d[t]) for t in range(8)]
f=expected['F']=[expected['G'][t]&e[t] for t in range(8)]
assert [t for t in range(1,8) if f[t] and not f[t-1]]==[3,5]
for k,v in expected.items():
    assert re.search(r'\\signalrow\{'+k+r'\}\{[0-9.]+\}\{'+','.join(map(str,v))+'}',source)

def number(x,digits=2):
    return str(Decimal(x).quantize(Decimal(1).scaleb(-digits),rounding=ROUND_HALF_UP))
def checkrow(label,values):
    line=next(l for l in source.splitlines() if l.count('&')==4 and l.startswith(label+' &'))
    assert re.findall(r'\d+\.\d+',line)==values,(label,line,values)
def summary(path):
    return rows(path+'/results.csv')

cpu={(r['mode'],r['hits_ch']):r['median_us'] for r in rows('results.csv') if r['case']=='cpu40'}
for mode,label in [('Direct16','Direct16'),('D16_index','Direct16に索引を追加'),('C','C'),
                   ('C_onepass',r'C\_onepass'),('ByteLUT','ByteLUT'),('ByteSkip','ByteSkip'),
                   ('WordLUT','WordLUT（その都度）'),('RowLUT','RowLUT（あとで一括）')]:
    checkrow(label,[number(cpu[mode,h]) for h in ('16','64','256','512')])
raw=[Decimal(r['total_us']) for r in summary('cpu') if r['hits_ch']=='256' and r['mode']=='ByteLUT']
assert len(raw)==303 and statistics.median(raw)==Decimal('109.542')
gpu={r['mode']:r for r in summary('gpu')}
marq={(r['graph'],r['prefix_bytes']):r for r in summary('marq_gpu') if r['run']=='all'}
for g,x,y in [('0','packet','two_lut'),('1','graph','two_lut_graph')]:
    row=marq[g,'32768']
    for pair in [[gpu[x]['host_us'],gpu[y]['host_us']],[number(row['axis_host']),number(row['lut_host'])]]:
        assert ' & '.join(pair) in source
phase=marq['phases','64']
for stage in ['mark','logic']:
    assert ' & '.join(number(phase[layout+'_'+stage],3) for layout in ['axis','lut']) in source
marqcpu={(r['run'],r['tf'],r['mode']):Decimal(r['total_us']) for r in summary('marq')}
x,y=([marqcpu[str(run),str(tf),m] for run in range(1,4) for tf in range(50)] for m in ['WordLut','WordExpr'])
for group in [x,y,[a-b for a,b in zip(x,y)]]:
    assert number(statistics.median(group)) in source
for mode in ['Direct16','Byte8','NEON4_skip16']:
    val=next(r['median_us'] for r in rows('results.csv') if r['case']=='front_only' and r['hits_ch']=='16' and r['mode']==mode)
    assert number(val) in source
print('Verified TeX structure, eight bins, edges 3 and 5, CPU and CUDA comparisons.')
