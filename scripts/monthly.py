import sys,subprocess,json
from pathlib import Path
from bs4 import BeautifulSoup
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
out=Path('markets/monthly')
out.mkdir(exist_ok=True)
pdf=out/(month+'.pdf')
for f,name in zip('GBIT',['georgia','georgiab','georgiai','msjh']):
    fm.registerFont(TTFont(f,'C:/Windows/Fonts/'+name+('.ttc' if f=='T' else '.ttf')))
c=Canvas(str(pdf),pagesize=(540,720))
c.setTitle('Mahayana Monthly | '+month+' | '+title)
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
    if label.startswith('Insights   /'):
        c.setPageSize((756,1008))
        c.scale(1.4,1.4)
    key=str(c.getPageNumber())
    c.bookmarkPage(key)
    c.addOutlineEntry(label,key)
    c.setFillColor(HexColor(paper))
    c.rect(0,0,540,720,fill=1,stroke=0)
    txt(34,32,'Mahayana Monthly',12,'B',red)
    txt(506,32,label,10,'G',red,True)
    rule(44)
    rule(679)
    txt(34,698,'Mahayana Capital    /    '+month,9)
    txt(506,698,key.zfill(2),10,'B',red,True)
def heading(en,zh):
    txt(34,91,en,29,'G')
    txt(34,122,zh,17,'T',red)
def git(*args):
    return subprocess.check_output(['git',*args]).decode('utf8')
image('scripts/'+month+'.png',0,0,540,720)
if month=='2026-12':
    txt(32,38,'MAHAYANA CAPITAL      /      VOL. 1   /   NO. 1',10,'B',paper)
    txt(508,38,'DECEMBER 2026',10,'B',paper,True)
    txt(29,106,'Mahayana Monthly',52,'G',paper)
    txt(34,153,title,23,'I',paper)
    txt(35,183,subtitle,14,'T',paper)
else:
    txt(32,55,'Mahayana Monthly',28,'B',paper)
    txt(508,54,month,14,'G',paper,True)
    txt(32,115,title,31,'G',paper)
    txt(34,148,subtitle,18,'T',paper)
page('Contents')
heading('In this issue','本期目錄')
ref='origin/market-archive'
files=git('ls-tree','-r','--name-only',ref,month).splitlines()
dates=sorted({Path(f).name[:10] for f in files})
assert dates
essays=[]
for path in sorted(Path('insights').glob('*/index.html')):
    en=BeautifulSoup(path.read_text(encoding='utf8'),'html.parser')
    stamp=en.select_one('.article-deck').get_text(' ',strip=True)
    import datetime
    if month!='2026-12' and datetime.date.fromisoformat(month+'-01').strftime('%B %Y') not in stamp and month not in stamp:
        continue
    zh=BeautifulSoup((Path('zh-tw')/path).read_text(encoding='utf8'),'html.parser')
    essays.append((en,zh))
front=2+(len(essays)+11)//12
txt(34,158,'Market editions   /   '+dates[0]+'   -   '+dates[-1],14,'B',red)
para(177,'The Shanghai archive begins on 20 December 2026. Only listed editions are available. Automated commentary uses delayed quotes from Yahoo Finance and is provided for information only.',False,11)
para(239,'市場簡報自 2026 年 12 月 20 日起留存，僅收錄所列日期。自動生成的評論及延遲行情僅供參考。',True,11)
for i,date in enumerate(dates):
    x,y=34+120*(i//8),302+22*(i%8)
    num=str(front+1+i*3)
    txt(x,y,date[5:]+'    /    p. '+num,11)
    c.linkAbsolute('',num,(x,716-y,x+110,735-y))
if essays:
    txt(34,495,str(len(essays))+' essays   /   English and Traditional Chinese',16,'I',red)
    txt(34,526,'洞見全文    /    英文與繁體中文隔頁對讀',13,'T')
    c.linkAbsolute('','3',(34,180,506,250))
photo('markets-hero-nyc',34,550,472,110)
for i,pair in enumerate(essays):
    if i%12==0:
        page('Essay index')
        heading('Insights','洞見目錄')
    y=160+i%12*43
    rule(y-13)
    for z,doc in enumerate(pair):
        num=str(front+1+len(dates)*3+2*i+z)
        txt(34,y+17*z,num,10,'B',red)
        name=doc.h1.get_text(' ',strip=True)
        font='T' if z else 'G'
        txt(65,y+17*z,name,min(11,438/fm.stringWidth(name,font,1)),font)
        c.linkAbsolute('',num,(34,716-y-17*z,506,732-y-17*z))
for date in dates:
    for lang in ['en','zh']:
        data=json.loads(git('show',ref+':'+month+'/'+date+'-'+lang+'.json'))
        assert data['edition']['date']==date
        page(date+'   /   '+lang.upper()+'   /   Daily Brief No. '+str(data['edition']['issue']))
        z=lang=='zh'
        a=data['article']
        y=para(74,a['headline'],z,22)
        y=para(y,a['dek'],z,14)
        for p in a['paras']: y=para(y,p,z,12)
        for n in data['news'][:3]:
            if y>592: break
            start=y
            y=para(y,n['source']+'  /  '+n['title'][:100],z,9)
            c.linkURL(n['link'],(34,720-y,506,720-start))
        if not z: quotes=data['quotes']
    page(date+'   /   Prices')
    txt(34,75,'Market snapshot',20)
    photo('markets-hero-nyc',34,92,472,116)
    for j,q in enumerate(quotes):
        x,y=34+(j//25)*241,232+16*(j%25)
        assert x<500
        txt(x,y,q['name'][:24],8)
        txt(x+226,y,f"{q['price']:,.4f}   {q['pct']:+.2f}%",8,'G',ink,True)
for en,zh in essays:
    for z,doc in enumerate((en,zh)):
        page('Insights   /   '+en.select_one('.article-author h2').text+('   /   TC' if z else '   /   EN'))
        blocks=[('title',doc.h1.get_text(' ',strip=True)),('deck',doc.select_one('.article-deck p').get_text(' ',strip=True))]
        for el in doc.select('.article-body h2,.article-body h3,.article-body p,.article-body li,.article-body blockquote'):
            blocks.append((el.name,el.get_text(' ',strip=True)))
        for trial in range(0,80):
            size=(14 if z else 13)-trial*.1
            rows=[]
            for kind,s in blocks:
                emph=kind in ('h2','h3','title','blockquote')
                fs=size*({'title':2,'h2':1.22,'h3':1.06,'deck':1.08}.get(kind,1))
                font='T' if z else ('B' if emph else 'G')
                obj=Paragraph(escape(s),ParagraphStyle('essay',fontName=font,fontSize=fs,leading=fs*1.33,textColor=HexColor(red if emph else ink),wordWrap='CJK' if z else None))
                rows.append((obj,obj.wrap(472,720)[1],size*(.25 if kind in ('h2','h3','li') else .58)))
            space=592-sum(h+g for _,h,g in rows)
            if space>=85: break
        assert size>=6.2 and space>=85,(en.h1.text,size)
        y=62
        for k,(obj,h,g) in enumerate(rows):
            obj.drawOn(c,34,720-y-h)
            y+=h+g
            if k==0:
                txt(34,y+10,doc.select_one('.article-author h2').text,10,'T' if z else 'I',red)
                y+=22
                height=min(245,space)
                image('assets/'+doc.select_one('.article-lead-image img')['src'].split('assets/')[1],34,y,472,height)
                y+=height+10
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
