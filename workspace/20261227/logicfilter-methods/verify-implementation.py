from pathlib import Path
from html.parser import HTMLParser
from itertools import permutations
import re

base=Path(__file__).resolve().parent
web=(base/'implementation.html').read_text()
tex=(base/'implementation.tex').read_text()
class Guide(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.ids=set()
        self.targets=[]
        self.articles=[]
    def handle_starttag(self,name,attrs):
        attrs=dict(attrs)
        if name not in ['meta','br']:self.stack.append(name)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        if name=='article':self.articles.append(attrs['id'])
        if name=='a':self.targets.append(attrs['href'][1:])
        assert 'src' not in attrs
    def handle_endtag(self,name):
        assert self.stack.pop()==name
doc=Guide()
doc.feed(web)
doc.close()
assert not doc.stack and set(doc.targets)<=doc.ids
assert doc.articles==[f's{i:02}' for i in range(1,18)]
assert web.count('class="stage"')==17
assert tex.count(r'\clearpage')==16
assert tex.count('{')==tex.count('}') and tex.count('$')%2==0
assert not re.search(r'\\(?:input|include|includegraphics)\b',tex)
env=[]
for tag,label in re.findall(r'\\(begin|end)\{([^}]+)\}',tex):
    if tag=='begin':env.append(label)
    else:assert env.pop()==label
assert not env
# One bit per bin. Check all arrival orders, including right before left.
centers=[3,5,4,6]
w=[31<<(t-2) for t in centers]
want=[(w[0]&w[1]),(w[2]&w[3])]
def bits(v):return ''.join(str((v>>i)&1) for i in range(10))
assert [bits(x) for x in w+want]==['0111110000','0001111100','0011111000','0000111110','0001110000','0000111000']
for order in permutations(range(4)):
    byte=[0]*10
    direct=[65535]*10
    parents=[0]*10
    word=[0]*4
    paired=[0,0]
    for ch in order:
        word[ch]|=w[ch]
        paired[ch//2]|=word[ch^1]&w[ch]
        region=range(centers[ch]-2,centers[ch]+3)
        skip=not any(byte[t] for t in region)
        for t in region:
            byte[t]|=1<<ch
            direct[t]&=~(1<<ch)
            if not skip:
                parents[t]|=sum(1<<j for j in range(2) if (byte[t]>>(2*j))&3==3)
        assert parents==[sum(1<<j for j in range(2) if (x>>(2*j))&3==0) for x in direct]
        assert parents==[sum(((p>>t)&1)<<j for j,p in enumerate(paired)) for t in range(10)]
    assert paired==want and ''.join(map(str,parents))=='0001332000'
    assert direct[4]==0xfff0
f=want[0]&want[1]
assert bits(f)=='0000110000' and bits(f&~((f<<1)|1))=='0000100000'
reads={t for t,x in enumerate(parents) if x or not t or parents[t-1]}
assert ''.join(str(int(t in reads)) for t in range(10))=='1001111100'
# Compare printed bit rows and their HTML equivalents.
traces=[bits(x) for x in w+want]+['0001332000','0000110000','0000100000','0111111110','0001111000','1001111100','1000011000']
for row in traces:
    assert re.search('.*?'.join(re.escape('>{}</td>'.format(c)) for c in row),web.split('<script>')[0].replace('</tr>','\n'))
    assert ''.join(' {'+c+'};' for c in row) in ''.join(re.findall(r' \{[0-9]\};',tex))
print('17 sections, local HTML anchors, TeX environments and 24 input orders verified.')
