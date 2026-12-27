from pathlib import Path
import os,pymupdf as fitz,json,re
e=Path(os.environ['SR_EVIDENCE'])
p=Path(os.environ['SR_PROJECT'])
out={}
for slug in ['report-vi','report-en','draft','soc-draft']:
    doc=fitz.open(e/(slug+'.pdf'))
    text='\n'.join(x.get_text() for x in doc)
    md=(e/(slug+'.md')).read_text(encoding='utf8')
    assert all(word not in text+md for word in ['ops-2','lead-2','Đối chiếu phiếu','desk-a','desk-b','AUTH-72'])
    assert ('Bàn giao' in text or 'Biên bản' in text) if slug in ('report-vi','draft') else 'Shift handover' in text
    if slug.startswith('report'):
        assert md.count('OP\\-01')==11 and text.count('OP-01')==11
    for i,x in enumerate(doc):
        assert abs(x.rect.width-595)<1 and abs(x.rect.height-842)<1
        x.get_pixmap(matrix=fitz.Matrix(1.12,1.12)).save(str(e/(slug+'-'+str(i+1)+'.png')))
    out[slug]={'A4':len(doc),'pages_start':[x.get_text().splitlines()[4][:55] for x in doc],'md_cases':md.count('### R'),'pdf_cases':len(re.findall('R[0-9]{5}',text)),'owners_masked':text.count('OP-01')}
def lum(col):
    rgb=[int(col[i:i+2],16)/255 for i in (1,3,5)]
    return sum(a*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v,a in zip(rgb,[.2126,.7152,.0722]))
def contrast(x,y):
    a,b=sorted([lum(x),lum(y)])
    return round((b+.05)/(a+.05),2)
out['contrast']={}
for k,line in zip(['light','dark'],(p/'ui/style.css').read_text().splitlines()[:2]):
    d=dict(re.findall(r'--(\w+):(#[0-9a-f]{6})',line.replace('--paper:#fff;','--paper:#ffffff;')))
    d['white']='#ffffff'
    checks='fg/paper sub/paper sub/panel sub/select teal/paper teal/soft teal/select red/pink red/select amber/warm white/button'.split()
    pairs={name:contrast(*[d[s] for s in name.split('/')]) for name in checks}
    out['contrast'][k]=pairs
print(out)
(e/'review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
