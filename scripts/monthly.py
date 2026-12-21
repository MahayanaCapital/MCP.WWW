import sys,subprocess,json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
import pymupdf
from xml.sax.saxutils import escape
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

month,title,subtitle=sys.argv[1:4]
if len(sys.argv)==4:
    for edition in ('en','zh-tw'):
        subprocess.run([sys.executable,*sys.argv,edition],check=True)
    sys.exit()
edition=sys.argv[4]
assert edition in ('en','zh-tw')
z=edition=='zh-tw'
def pick(en,tc):
    return tc if z else en
lang=pick('en','zh')
out=Path('markets/monthly')
out.mkdir(exist_ok=True)
pdf=out/(month+'-'+edition+'.pdf')
for f,name in zip('GBIT',['georgia','georgiab','georgiai','msjh']):
    fm.registerFont(TTFont(f,'C:/Windows/Fonts/'+name+('.ttc' if f=='T' else '.ttf')))
c=Canvas(str(pdf),pagesize=(540,720))
c.setTitle('Mahayana Monthly | '+month+' | '+pick(title,subtitle))
c.setAuthor('Mahayana Capital Partners LLC')
red='#752536'
ink='#231917'
paper='#faf6ec'
def txt(x,y,s,size=12,font='G',color=ink,right=False):
    s=str(s)
    w=fm.stringWidth(s,font,size)
    assert (x-w>=0 if right else x+w<=540),s
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,720-y,s)
def rule(y):
    c.setStrokeColor(HexColor('#c8b9a6'))
    c.setLineWidth(.6)
    c.line(34,720-y,506,720-y)
def image(path,x,y,w,h):
    im=ImageReader(str(path))
    a,b=im.getSize()
    scale=max(w/a,h/b)
    c.saveState()
    clip=c.beginPath()
    clip.rect(x,720-y-h,w,h)
    c.clipPath(clip,stroke=0)
    c.drawImage(im,x+(w-a*scale)/2,720-y-h+(h-b*scale)/2,a*scale,b*scale)
    c.restoreState()
def photo(name,x,y,w,h):
    image('assets/img/markets/'+name+'.webp',x,y,w,h)
def para(y,s,z=False,size=13,x=34,w=472):
    obj=Paragraph(escape(s),ParagraphStyle('body',fontName='T' if z else 'G',fontSize=size,leading=size*1.47,textColor=HexColor(ink),wordWrap='CJK' if z else None))
    h=obj.wrap(w,720)[1]
    assert y+h<668,(s,y+h)
    obj.drawOn(c,x,720-y-h)
    return y+h+10
def page(label):
    c.showPage()
    key=str(c.getPageNumber())
    c.bookmarkPage(key)
    c.addOutlineEntry(label,key)
    c.setFillColor(HexColor(paper))
    c.rect(0,0,540,720,fill=1,stroke=0)
    txt(34,32,'Mahayana Monthly',12,'B',red)
    txt(506,32,label,10,pick('G','T'),red,True)
    rule(44)
    rule(679)
    txt(34,698,'Mahayana Capital    /    '+month,9)
    txt(506,698,key.zfill(2),10,'B',red,True)
def git(*args):
    return subprocess.check_output(['git',*args]).decode('utf8')
image('scripts/'+month+'.png',0,0,540,720)
if month=='2026-12':
    txt(32,38,pick('MAHAYANA CAPITAL      /      VOL. 1   /   NO. 1','Mahayana Capital    /    創刊號'),11,pick('B','T'),paper)
    txt(508,38,pick('DECEMBER 2026','2026 年 12 月'),11,pick('B','T'),paper,True)
    txt(29,106,'Mahayana Monthly',52,'G',paper)
    txt(34,158,pick(title,subtitle),23,pick('I','T'),paper)
else:
    txt(32,55,'Mahayana Monthly',28,'B',paper)
    txt(508,54,month,14,'G',paper,True)
    txt(32,115,pick(title,subtitle),24,pick('G','T'),paper)
page(pick('Contents','目錄'))
txt(34,98,pick('In this issue','本期目錄'),30,pick('G','T'))
ref='origin/market-archive'
files=git('ls-tree','-r','--name-only',ref,month).splitlines()
dates=sorted({Path(f).name[:10] for f in files})
assert dates
txt(34,158,pick('Market editions','市場簡報')+'   /   '+dates[0]+('   -   '+dates[-1] if len(dates)>1 else ''),15,pick('B','T'),red)
para(184,pick('Only listed editions are available. Automated commentary uses delayed quotes from Yahoo Finance and is provided for information only.','市場簡報自 2026 年 12 月 20 日起留存，僅收錄所列日期。自動生成的評論及延遲行情僅供參考。'),z,12)
for i,date in enumerate(dates):
    x,y=34+120*(i//8),270+22*(i%8)
    num=str(3+i*2)
    txt(x,y,date[5:]+'    /    '+pick('p. '+num,'第 '+num+' 頁'),11,pick('G','T'))
    c.linkAbsolute('',num,(x,716-y,x+110,735-y))
photo('markets-hero-nyc',34,478,472,182)
for date in dates:
    data=json.loads(git('show',ref+':'+month+'/'+date+'-'+lang+'.json'))
    assert data['edition']['date']==date
    page(date+'   /   '+pick('Daily Brief No. ','市場簡報第 ')+str(data['edition']['issue'])+pick('',' 期'))
    a=data['article']
    y=para(74,a['headline'],z,22)
    y=para(y,a['dek'],z,14)
    for p in a['paras']: y=para(y,p,z,12)
    for n in data['news'][:3]:
        if y>592: break
        start=y
        y=para(y,n['source']+'  /  '+n['title'][:100],z,9)
        c.linkURL(n['link'],(34,720-y,506,720-start))
    quotes=data['quotes']
    page(date+pick('   /   Prices','   /   行情'))
    txt(34,75,pick('Market snapshot','市場快照'),20,pick('G','T'))
    photo('markets-hero-nyc',34,92,472,116)
    for j,q in enumerate(quotes):
        x,y=34+(j//25)*241,232+16*(j%25)
        assert x<500
        txt(x,y,q['name'][:24],8,pick('G','T'))
        txt(x+226,y,f"{q['price']:,.4f}   {q['pct']:+.2f}%",8,'G',ink,True)
c.save()
doc=pymupdf.open(pdf)
doc.rewrite_images(dpi_threshold=210,dpi_target=180,quality=89)
packed=doc.tobytes(garbage=4,deflate=True)
doc.close()
pdf.write_bytes(packed)
doc=pymupdf.open(pdf)
assert len(doc[1].get_links())>0
doc[0].get_pixmap().save(str(pdf.with_suffix('.jpg')),jpg_quality=91)
print(pdf,len(doc))
