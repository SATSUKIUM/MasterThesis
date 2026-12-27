"""Read-only checks for the appendix. Arguments: logicfilter-metal, optional thesis root and staging dir."""
from collections import Counter
from pathlib import Path
from itertools import permutations
from decimal import Decimal,ROUND_HALF_UP
import csv, re, statistics, sys, tempfile, subprocess
perf=Path(sys.argv[1])/'perf_lut'
root=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[3]
src=root/'src'
stage=Path(sys.argv[3]) if len(sys.argv)>3 else None
sub=stage/'sub' if stage else src/'subfiles'
main=(src/'main.tex').read_text()
active=re.findall(r'^\\subfile\{subfiles/([^}]+)\}',main,re.M)
entry='10-5-appendix-multistage-lut.tex'
assert active.count(entry)==1
intro=(sub/entry).read_text()
pattern=r'\\input\{\\subfix\{(10-5-lut-[^}]+)\}\}'
names=re.findall(pattern,intro)
assert len(set(names))==len(names)==9 and names==sorted(names)
text=re.sub(pattern,lambda m:(sub/m[1]).read_text(),intro)
diagrams={}
def load_fig(m):
    p=src/'subfiles'/m[1]
    tag=p.stem.removeprefix('lut-')
    if stage and tag!='cuts':p=stage/'figs'/(tag+'.tex')
    assert tag not in diagrams
    diagrams[tag]=p.read_text()
    return diagrams[tag]
text=re.sub(r'\\input\{\\subfix\{(\.\./\.\./figure/[^}]+)\}\}',load_fig,text)
assert r'\input' not in text and len(diagrams)==13
alltext=text+'\n'+'\n'.join((src/'subfiles'/n).read_text() for n in active if n!=entry)
alltext=re.sub(r'(?<!\\)%.*','',alltext)
labels=Counter(re.findall(r'\\label\{([^}]+)\}',alltext))
bibs=Counter(re.findall(r'\\bibitem\{([^}]+)\}',alltext))
for lab in re.findall(r'\\(?:label|eqref|ref|pageref)\{([^}]+)\}',text):
    assert labels[lab]==1,(lab,labels[lab])
for key in diagrams:
    assert r'\ref{fig:lut-'+key+'}' in text
for keys in re.findall(r'\\cite\{([^}]+)\}',text):
    for key in keys.split(','):assert bibs[key.strip()]==1,key
for content in [intro,*[(sub/f).read_text() for f in names],*diagrams.values()]:
    assert content.count('$')%2==0 and content.count('{')==content.count('}')
    stack=[]
    for op,env in re.findall(r'\\(begin|end)\{([^}]+)\}',content):
        if op=='begin':stack.append(env)
        else:assert stack.pop()==env
    assert not stack
# Check all 4! orders against both an active-low implementation and an incremental AND.
centers=(3,5,4,6)
win=[31<<(t-2) for t in centers]
def bits(x):return [(x>>i)&1 for i in range(10)]
for order in permutations(range(4)):
    v=[0]*10
    m=[0]*10
    neg=[65535]*10
    words=[0]*4
    groups=[0]*2
    for ch in order:
        words[ch]|=win[ch]
        groups[ch//2]|=words[ch^1]&win[ch]
        ticks=range(centers[ch]-2,centers[ch]+3)
        skip=not any(v[t] for t in ticks)
        for t in ticks:
            v[t]|=1<<ch
            neg[t]&=~(1<<ch)
            if not skip:m[t]|=int(v[t]&3==3)+2*int(v[t]&12==12)
        assert m==[int(x&3==0)+2*int(x&12==0) for x in neg]
        assert m==[a+2*b for a,b in zip(*map(bits,groups))]
    assert neg[4]==0xfff0 and m==[0,0,0,1,3,3,2,0,0,0]
f=groups[0]&groups[1]
edge=f&~((f<<1)|1)
assert edge==1<<4
rows=[[int(i) for i in line.split('{')[-1][:-1].split(',')] for line in diagrams['trace'].splitlines() if line.strip().startswith(r'\LutTraceRow{')]
assert rows==list(map(bits,win+groups))+[m,bits(f),bits(edge)]
sets=[[int(i) for i in line.split('{')[-1][:-1].split(',')] for line in diagrams['activity'].splitlines() if line.strip().startswith(r'\LutVisit{')]
assert sets==[[i for i,x in enumerate(v) if x],[i for i,x in enumerate(m) if x],[i for i,x in enumerate(m) if not i or x or m[i-1]]]
# Validate printed numerical tables against the recorded trials.
def rows_at(name):
    with (perf/name).open() as stream:return list(csv.DictReader(stream))
def table(key):
    block=next(b for b in re.findall(r'\\begin\{table\}(.*?)\\end\{table\}',text,re.S) if '{tab:lut-'+key+'}' in b)
    return [line.strip().replace(r'\_','_') for line in block.splitlines() if '&' in line and re.search(r'\d+\.\d+',line)]
def numbers(line):return list(map(Decimal,re.findall(r'[-+]?\d+\.\d+',line)))
combined=rows_at('results.csv')
for key,case,n in [('cpu-forty','cpu40',10),('front-times','front_only',11)]:
    out=table(key)
    assert len(out)==n
    for line in out:
        mode=line.split(' &')[0]
        mode={'Direct16（索引あり）':'D16_index','Sparse16（索引あり）':'Sparse16_index','C（1回走査）':'C_onepass'}.get(mode,mode)
        assert numbers(line)==[Decimal(r['median_us']) for r in combined if r['case']==case and r['mode']==mode],mode
raw=rows_at('marq/results.csv')
assert len(table('cpu-marq'))==7
for line in table('cpu-marq'):
    mode=line.split(' &')[0]
    values=[statistics.median(float(r[c+'_us']) for r in raw if r['mode']==mode) for c in ('clear','mark','scan','total')]
    assert numbers(line)==[Decimal(f'{v:.3f}') for v in values],mode
gpu={r['mode']:r for r in rows_at('gpu/results.csv')}
for name in ('baseline','ballot','packet'):assert gpu[name]['host_us'] in text
marq={(r['graph'],r['prefix_bytes']):r for r in rows_at('marq_gpu/results.csv') if r['run']=='all'}
cuda=table('cuda-layout')
assert len(cuda)==6
for i,pair in enumerate([('packet','two_lut'),('graph','two_lut_graph')]):
    assert numbers(cuda[i])==[Decimal(gpu[x][k]) for x in pair for k in ('host_us','device_us')]
for i,(g,b) in enumerate([('0','64'),('1','64'),('0','32768'),('1','32768')]):
    assert numbers(cuda[i+2])==[Decimal(marq[g,b][k]).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP) for k in ('axis_host','axis_device','lut_host','lut_device')]
for line,phase in zip(table('cuda-stages'),('clear','mark','logic','compact_join')):
    assert numbers(line)==[Decimal(marq['phases','64'][x+'_'+phase]) for x in ('axis','lut','delta')]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'expanded.tex'
    p.write_text(text)
    subprocess.run(['chktex','-q','-n2','-n24','-n44',str(p)],check=True)
print('Checked inputs, labels, citations, 12 new diagrams, 24 orders, 5 tables and ChkTeX.')
