"""Measure local text pairs, PDF bounds and extraction. Keep data synthetic."""
from look import *
import pymupdf as fitz,re
def lum(c):
    vals=[int(c[i:i+2],16)/255 for i in (0,2,4)]
    return sum((n/12.92 if n<=.04045 else ((n+.055)/1.055)**2.4)*k for k,n in zip([.2126,.7152,.0722],vals))
def contrast(a,b):
    x,y=sorted(map(lum,[a,b]))
    return round((y+.05)/(x+.05),3)
info={}
for theme,line in zip(('light','dark'),(p/'ui/style.css').read_text(encoding='utf8').splitlines()[:2]):
    tokens=dict(re.findall('--([a-z]+):#([a-f0-9]{6})',line))
    tokens.setdefault('paper','ffffff')
    tokens['white']='ffffff'
    colors={}
    for a,bg in [('ink','paper'),('sub','paper'),('blue','paper'),('red','paper'),('gold','paper'),('ok','paper'),('blue','side'),('sub','side'),('sub','tint'),('red','pink'),('red','tint'),('gold','amber'),('blue','tint'),('white','accent'),('white','head')]:
        colors[a+' on '+bg]=contrast(tokens[a],tokens[bg])
    info[theme]=colors
    print(theme,min(colors.values()),[k for k in colors if colors[k]<4.5])
for slug in ['noc-vi','noc-en','soc-ack','conditional']:
    doc=fitz.open(e/(slug+'.pdf'))
    texts=[]
    for i,page in enumerate(doc):
        texts.append(page.get_text())
        for x,y,x2,y2,word,*_ in page.get_text('words'):
            assert x>=36 and x2<=page.rect.width-35 and y>12 and y2<=page.rect.height-12,(word,x,y,x2,y2)
        if i==0:
            page.get_pixmap().save(str(e/(slug+'-page.png')))
    text='\n'.join(texts)
    assert '\ufffd' not in text and 'desk-a' not in text and 'ghi-nhap' not in text and 'KL-2026.3' in text
    assert ('Shift handover' if slug=='noc-en' else 'Biên bản bàn giao ca') in text
    if slug.startswith('noc'):assert len(doc)>=2
    info[slug]=dict(pages=len(doc),words=len(text.split()),bounds='ok')
    print(slug,info[slug])
(e/'quality.json').write_text(json.dumps(info,indent=2))
