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
if month=='2026-09':
    txt(32,38,'MAHAYANA CAPITAL      /      PREMIERE ISSUE',10,'B',paper)
    txt(508,38,'SEPTEMBER 2026',10,'B',paper,True)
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
if month=='2026-09':
    en,zh=[BeautifulSoup(git('show','7b5ba22:'+prefix+'markets/index.html'),'html.parser') for prefix in ('','zh-tw/')]
    def get(doc,sel): return doc.select_one(sel).get_text(' ',strip=True)
    txt(34,169,'13 September 2026     /     Global Capital Review',15,'I')
    for i,(e,t) in enumerate([('Past the noise','穿越噪音'),('AI in finance','金融業的人工智能'),('Capital flows','全球資本流動'),('Research notes','研究短箋'),('Market snapshot','市場快照')]):
        y=225+i*65
        rule(y-23)
        txt(34,y+7,'0'+str(i+3),14,'B',red)
        txt(88,y+7,e,19)
        txt(504,y+6,t,14,'T',red,True)
        c.linkAbsolute('',str(i+3),(34,700-y,506,741-y))
    para(555,'This inaugural collection preserves the one September edition in our archive. Figures reproduce the original issue, including illustrative examples. They are not verified closing prices or investment advice.',False,11)
    para(623,'本期收錄九月留存的唯一一期市場評論。數據及示例依原刊重印，未經獨立核實，僅供回顧參考。',True,11)
    page('Markets')
    photo('markets-feature-wall-street',0,60,540,262)
    txt(34,371,'Resilience returns',34)
    txt(34,406,'穿越噪音，市場重新尋找韌性',19,'T',red)
    y=para(436,get(en,'.brief-feature article p'))
    y=para(y,get(zh,'.brief-feature article p'),True)
    rule(y+4)
    txt(34,y+30,'S&P 500     /     '+get(en,'.brief-chart-card strong')+'     '+get(en,'.brief-chart-card b'),16,'B',red)
    para(y+44,get(en,'.brief-chart-card p'),False,10)
    page('Technology')
    heading('From insight to advantage','從洞察到優勢')
    photo('ai-data-center',34,145,472,140)
    y=para(304,get(en,'.brief-ai-lead article p'),False,11)
    y=para(y,get(zh,'.brief-ai-lead article p'),True,11)
    for a,b in zip(en.select('.brief-ai-cards article'),zh.select('.brief-ai-cards article')):
        rule(y)
        txt(34,y+20,get(a,'h3'),14,'B',red)
        txt(506,y+20,get(b,'h3'),12,'T',red,True)
        y=para(y+29,get(a,'p')+'  '+get(a,'.metric-card h4')+' / '+get(a,'.metric-card small')+'   '+a.canvas['data-bars'].replace(',',' to '),False,10)
        y=para(y-4,get(b,'p'),True,10)
    page('Global capital')
    heading('Where capital travels','更深度互聯的投資世界')
    photo('global-capital-flows',0,145,540,268)
    for i,doc in enumerate([en,zh]):
        y=para(430 if not i else y,' '.join(get(doc,s) for s in ['.brief-flows article p','.brief-flows aside']),bool(i))
    page('Research')
    heading('Ideas for a changing world','變革世界中的新思考')
    for i,(a,b) in enumerate(zip(en.select('.brief-research-grid a'),zh.select('.brief-research-grid a'))):
        y=152+i*170
        rule(y)
        photo(Path(a.img['src']).stem,34,y+14,125,137)
        txt(174,y+20,get(a,'small'),10,'I',red)
        txt(174,y+43,get(a,'h3'),15,'B')
        txt(174,y+64,get(b,'h3'),13,'T',red)
        k=para(y+75,get(a,'p'),False,11,174,330)
        para(k-5,get(b,'p'),True,10,174,330)
    page('Data')
    heading('The regional ledger','區域市場快照   /   2026.09.13')
    for i,(a,b) in enumerate(zip(en.select('.snapshot-grid article'),zh.select('.snapshot-grid article'))):
        y=163+i*100
        txt(34,y,get(a,'h3'),14,'B',red)
        txt(505,y,get(b,'h3'),12,'T',red,True)
        rule(y+8)
        for j,row in enumerate(a.select('dl div')):
            txt(34,y+27+j*19,get(row,'dt'))
            txt(505,y+27+j*19,get(row,'dd'),12,'G',ink,True)
    for i,row in enumerate(en.select('.pulse-cell')[-2:]):
        txt(34,580+22*i,get(row,'span'))
        txt(505,580+22*i,get(row,'strong')+'    '+get(row,'b'),12,'G',ink,True)
    para(629,'Source: Mahayana Capital, Global Capital Review, 13 September 2026. Reprinted as published. The changes shown are from that edition, not monthly returns.',False,10)

else:
    ref='origin/market-archive'
    files=git('ls-tree','-r','--name-only',ref,month).splitlines()
    dates=sorted({Path(f).name[:10] for f in files})
    assert dates
    para(148,'Daily editions, Shanghai time. Prices via Yahoo Finance may be delayed. Automated commentary for information only. Dates absent from the list were unavailable.',False,11)
    para(203,'按上海時間收錄可取得的每日簡報。行情可能延遲，內容僅供參考。',True,11)
    for i,date in enumerate(dates):
        x,y=34+240*(i//16),267+24*(i%16)
        txt(x,y,date+'     /     '+str(3+i*3),12)
        c.linkAbsolute('',str(3+i*3),(x,716-y,x+190,735-y))
    for date in dates:
        for lang in ['en','zh']:
            data=json.loads(git('show',ref+':'+month+'/'+date+'-'+lang+'.json'))
            assert data['edition']['date']==date
            page(date+'   /   '+lang.upper()+'   /   No. '+str(data['edition']['issue']))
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
        for j,q in enumerate(quotes):
            x,y=34+(j//34)*241,103+16*(j%34)
            assert x<500
            txt(x,y,q['name'][:24],8)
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
