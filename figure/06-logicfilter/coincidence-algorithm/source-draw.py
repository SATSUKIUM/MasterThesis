from pathlib import Path
from html import escape
import re,json
r=Path(__file__).resolve().parents[1];root=r.parents[1];src=(root/'measurements/20261126-slide-restructure/image/two-detector-time-region.svg').read_text();metadata=re.search(r'<metadata.*?</metadata>',src,re.S)[0];font=src[src.index('@font-face'):src.index('}',src.index('@font-face'))+1];B='#243D8F';R='#A83C1E';T='#168596';G='#242F5B'
a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="460" viewBox="10 40 1080 460"><title>Detector A and B masks, TimeRegion array and coincidence times</title>{metadata}<style>{font}text{{font-family:"NestDAQ Noto Serif","Noto Serif",serif;fill:{G};font-size:23px}}.s{{font-size:18px}}.h{{font-size:27px;font-weight:bold}}.hit{{font-size:17px;font-weight:bold;dominant-baseline:middle}}.time{{font-size:18px;dominant-baseline:middle}}.middle{{dominant-baseline:middle}}.guide{{font-size:16px}}</style><defs>'+''.join(f'<marker id="{n}" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0 0L9 5L0 10Z" fill="{c}"/></marker>' for n,c in [('b',B),('t',T)])+'</defs><rect width="1120" height="512" fill="white"/>']
def text(x,y,s,cls='',anchor='start'):a.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>')
def line(x,y,xx,yy,c=B,marker=None,dash=False):a.append(f'<path d="M{x} {y}L{xx} {yy}" fill="none" stroke="{c}" stroke-width="2.5"'+(f' marker-end="url(#{marker})"' if marker else '')+(' stroke-dasharray="6 5"' if dash else '')+'/>')
def rect(x,y,w,h,fill='white',stroke='#7896a8'):a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
x0=267;w=31;cell_h=47;n=24;A=set(range(3,10))|set(range(14,21));D=set(range(6,13))|set(range(17,24));both=A&D
# One shared time axis above all detector/TimeRegion cells.
line(x0,70,x0+n*w,70,B,'b');text(x0+n*w+15,70,'Time','time')
for row,y,bins,col,label,hits in [(0,95,A,B,'Detector A',[6,17]),(1,160,D,R,'Detector B',[9,20])]:
 text(30,y+cell_h/2,label,'h middle')
 for i in range(n):rect(x0+i*w,y,w,cell_h,('#bcc9ee' if row==0 else '#e6b49e') if i in bins else '#f7f8fa')
 for hit in hits:text(x0+(hit+.5)*w,y+cell_h/2,'hit','hit','middle')
text(x0,256,'array TimeRegion','h');y=274
for i in range(n):
 x=x0+i*w;rect(x,y,w,cell_h,'#f7f8fa');a.append(f'<path d="M{x} {y}L{x+w} {y}L{x} {y+cell_h}Z" fill="'+('#bcc9ee' if i in A else '#f7f8fa')+'"/>');a.append(f'<path d="M{x+w} {y}L{x+w} {y+cell_h}L{x} {y+cell_h}Z" fill="'+('#e6b49e' if i in D else '#f7f8fa')+'"/>');rect(x,y,w,cell_h,'none');a.append(f'<path d="M{x} {y+cell_h}L{x+w} {y}" fill="none" stroke="#c8d0d8" stroke-width="1"/>')
 if i in both:rect(x,y,w,cell_h,'none',T)
text(30,390.5,'A & B Coin.','h middle')
for i in range(n):rect(x0+i*w,367,w,cell_h,'#c0e0db' if i in both else '#f7f8fa')
# Wrap around the left edge: both detector inputs feed Mark, then Scan produces the AND region.
a.append(f'<path d="M{x0} 118.5H216V286H{x0}" fill="none" stroke="{B}" stroke-width="2.5" marker-end="url(#b)"/>')
line(x0,183.5,216,183.5,B);text(202,246,'Mark','s','end')
a.append(f'<path d="M{x0} 309H216V390.5H{x0}" fill="none" stroke="{T}" stroke-width="2.5" marker-end="url(#t)"/>');text(202,351,'Scan','s','end')
for i in [6,17]:
 x=x0+i*w;line(x,344,x,416,T,dash=True);line(x,450,x,416,T,'t');text(x,477,'rising edge','s','middle')
a.append('</svg>');(r/'image/two-detector-time-region.svg').write_text(''.join(a))
(r/'data/diagram.json').write_text(json.dumps({'cell_size':[31,47],'n_cells':24,'detector_rows_y':[95,160],'timeline_arrows_y':[70],'Time_labels_y':[70],'hit_bins_A':[6,17],'hit_bins_B':[9,20],'hit_label':'bold,insidecell,centered','array_title':'array TimeRegion','array_title_xy':[267,256],'array_row_y':274,'overlap_bins':sorted(both),'coincidence_rising_bins':[6,17],'bin_numbers_shown':False,'removed':['Example title','Filled note'],'labels':['A & B Coin.']},indent=2))
p=root/'slides/index.html';s=p.read_text()
def edit_page(label,fn):
 global s
 i=s.index('<span class="num">'+label+'</span>');a=s.rfind('<div class="print-page">',0,i);b=s.index('<div class="print-page">',i);page=s[a:b];backup=r/'data'/('before-p'+label.split('/')[0]+'.html')
 if not backup.exists():backup.write_text(page)
 s=s[:a]+fn(page)+s[b:]
base='../measurements/'+r.name
def p4(page):
 a=page.index('<div class="content');b=page.index('<footer>')
 return page[:a]+(r/'data/p4-current-content.html').read_text()+page[b:]
edit_page('4/13',p4)
assert s.count('<section class="slide"')==54
p.write_text(s)
print('P4 diagram and side-by-side role layout updated')
