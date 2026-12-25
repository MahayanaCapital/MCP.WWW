"""Recompose the monthly sections from paired archive dates, never append a digest."""
import hashlib, json, re, subprocess
from pathlib import Path
from html import escape
from datetime import datetime, timezone, timedelta
import pymupdf as pdf
from PIL import Image, ImageOps
from io import BytesIO

root = Path(__file__).resolve().parents[1]
config = json.loads(Path(__file__).with_name('monthly-editions.json').read_text())
month = max(config)
first = config[month]['first_date']
today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
ref = 'origin/market-archive'

def git(*args):
    return subprocess.check_output(['git', *args], cwd=root)

paths = set(git('ls-tree','-r','--name-only',ref,'--',month).decode().splitlines())
dates = sorted({Path(f).name[:10] for f in paths if first <= Path(f).name[:10] <= today})
assert dates and dates[0] == first
archive = {}
for date in dates:
    for lang in ('en','zh'):
        data = json.loads(git('show', f'{ref}:{month}/{date}-{lang}.json'))
        assert data['edition']['date'] == date and data['lang'] == lang
        archive[date,lang] = data
version = dates[-1].replace('-','')+'-review-'+hashlib.sha256(
    Path(__file__).read_bytes()+json.dumps(list(archive.values()),sort_keys=True).encode()).hexdigest()[:9]
paper=(.982,.973,.957)
red=(.62,.1,.16)
green=(.03,.38,.32)
black=(.07,.08,.11)
gray=(.81,.79,.76)

def chunks(seq,n):
    return [seq[i:i+n] for i in range(0,len(seq),n)]

def box(p,x,y,w,h,text,size=11,bold=False,color='#191b22',align='left'):
    style=f'body{{margin:0;font-family:serif;font-size:{size}pt;line-height:1.3;color:{color};text-align:{align};font-weight:{"bold" if bold else "normal"};}}'
    spare,_=p.insert_htmlbox((x,y,x+w,y+h),escape(str(text)),css=style,scale_low=.78)
    if spare<0: raise ValueError((p.number,text))

def line(p,y,c=gray):
    p.draw_line((45,y),(551,y),color=c,width=.6)

def page(label,title,dek):
    p=doc.new_page(width=596,height=843)
    p.draw_rect(p.rect,color=None,fill=paper)
    p.insert_text((45,50),'MAHAYANA MONTHLY',fontname='hebo',fontsize=8,color=red)
    box(p,180,40,371,15,label,8,True,align='right')
    line(p,58,black)
    box(p,45,73,506,37,title,21,True)
    box(p,45,112,506,36,dek,10)
    line(p,782)
    p.insert_text((45,800),'Mahayana Capital   /   '+month,fontsize=8,color=black)
    p.insert_text((537,800),str(p.number+1).zfill(2),fontsize=9,color=red)
    return p

def section(title):
    toc.append([1,title,len(doc)+1])

def original(a,b):
    doc.insert_pdf(src,from_page=a-1,to_page=b-1,links=False)

def value(i,x):
    return f'{x:,.4f}' if i in range(17,27) or abs(x)<10 else f'{x:,.2f}'

def change(i,a,b):
    if i in (17,18,19): return f'{(b-a)*100:+.1f} bp'
    return f'{(b/a-1)*100:+.2f}%' if a else '—'

def table(p,indices,days,y,summary=False):
    labels=[t('Benchmark','資產')]+[d[5:].replace('-','/') for d in days]+[t('Period','區間')]
    if summary: labels.append(t('Latest %','最新漲跌'))
    step=380/(len(labels)-1)
    def row(y,fields,header=False):
        if header: p.draw_rect((45,y,551,y+23),color=None,fill=black)
        for j,s in enumerate(fields):
            x=51 if not j else 165+(j-1)*step
            color='white' if header else '#126b59' if s.startswith('+') else '#a42b34' if s.startswith('-') else '#181a21'
            box(p,x,y+5,110 if not j else step-3,16,s,9 if len(labels)<8 else 8,header,color,'right' if j else 'left')
    row(y,labels,True)
    for j,i in enumerate(indices):
        y+=24
        if j%2==0: p.draw_rect((45,y,551,y+24),color=None,fill=(1,1,1))
        fields=[name(i)]+[value(i,price(d,i)) for d in days]+[delta(i)]
        if summary: fields.append(f"{q[last][i]['pct']:+.2f}%")
        row(y,fields)
    line(p,y+25)
    box(p,45,y+38,506,60,t('Period: first to last archived quote for this issue. Yields use basis points. Latest % is the source’s reported change, not the difference between snapshots.',
        '區間為本期首末兩次歸檔報價的變化，殖利率以基點計。最新漲跌採行情來源公布的變動率，並非兩次快照之差。'),9)

def plot(p,indices,y):
    # Normalize to the first observation; dates are archive dates, not trading sessions.
    series=[[100*(price(d,i)/price(first,i)-1) for d in dates] for i in indices]
    high=max(.1,max(map(max,series)))
    low=min(-.1,min(map(min,series)))
    p.draw_rect((45,y,551,y+226),color=gray,fill=(1,1,1),width=.4)
    def py(v): return y+48+140*(high-v)/(high-low)
    def px(j): return 102+j*424/max(1,len(dates)-1)
    for v in (high,0,low):
        p.draw_line((98,py(v)),(530,py(v)),color=gray,width=.5)
        p.insert_text((52,py(v)+3),f'{v:+.2f}%',fontsize=8)
    for j,d in enumerate(dates):
        if j%max(1,(len(dates)+6)//7)==0 or (j==len(dates)-1 and len(dates)<8):
            p.insert_text((px(j)-11,y+210),d[5:],fontsize=8)
    for k,(i,points,c) in enumerate(zip(indices,series,[red,green,(.18,.28,.5)])):
        x=58+k*164
        p.draw_rect((x,y+15,x+8,y+22),fill=c,color=None)
        box(p,x+13,y+12,145,20,name(i)+'  '+delta(i),9,True)
        pts=[(px(j),py(v)) for j,v in enumerate(points)]
        if len(pts)>1: p.draw_polyline(pts,color=c,width=1.6)
        for pt in pts: p.draw_circle(pt,2,color=c,fill=c)

def compose(edition):
    global doc,src,t,toc,q,last,price,name,delta
    zh=edition=='zh-tw'
    t=lambda en,tw: tw if zh else en
    last=dates[-1]
    records={d:archive[d,t('en','zh')] for d in dates}
    symbols=[a['symbol'] for a in records[first]['quotes']]
    assert len(set(symbols))==35 and symbols[17]=='^TNX' and symbols[30]=='BZ=F'
    q={}
    for d,r in records.items():
        mapped={a['symbol']:a for a in r['quotes']}
        q[d]=[mapped[s] for s in symbols]
    price=lambda d,i:q[d][i]['price']
    name=lambda i:q[last][i]['name']
    delta=lambda i:change(i,price(first,i),price(last,i))
    file=root/f'markets/monthly/{month}-{edition}.pdf'
    site=root/('zh-tw/' if zh else '')/'markets/index.html'
    html=site.read_text(encoding='utf8')
    if f'{file.name}?v={version}' in html: return
    src=pdf.open(file)
    doc=pdf.open()
    toc=[]
    span=first+' – '+last
    original(1,1)
    page(t('CONTENTS','目錄'),t('Inside this issue','本期目錄與編者按'),span+'   /   '+t('Market review','全球市場回顧'))
    section(t('Executive dashboard','市場總覽'))
    p=page('01  /  EXECUTIVE DASHBOARD',t('Six benchmarks in focus','全球市場六大指標'),span+'   /   '+t('Latest quote and change across the review period','最新報價與本期首末快照變化'))
    for j,i in enumerate([0,17,14,21,30,33]):
        x=45+j%3*170
        y=153+j//3*85
        p.draw_rect((x,y,x+165,y+80),fill=(1,1,1),color=None)
        p.draw_line((x,y),(x+165,y),color=red if j%2 else green,width=2)
        box(p,x+8,y+8,149,16,name(i),9)
        box(p,x+8,y+25,149,30,value(i,price(last,i))+('%' if i==17 else ''),17,True)
        box(p,x+8,y+55,149,20,delta(i),10,True)
    plot(p,[0,30,27],345)
    box(p,45,593,505,45,records[last]['article']['headline'],17,True)
    box(p,45,646,505,90,records[last]['article']['dek'],12)
    section(t('Cover story · Capital discipline','封面專題 · 資本紀律'))
    original(4,6)
    groups=[
        (t('Global equities','環球股市'),range(17),[0,5,14],0,'global-capital-flows'),
        (t('Rates and currencies','利率與匯市'),range(17,27),[21,23,25],1,'markets-hero-nyc'),
        (t('Commodities and digital assets','大宗商品與數位資產'),range(27,35),[27,30,33],2,'ai-data-center')]
    for k,(title,ids,tracks,para,photo) in enumerate(groups):
        section(title)
        label=f'0{k+2}  /  SPECIAL REPORT'
        p=page(label,title,span+'   /   '+t('Percentage change from first snapshot','相對首日快照的百分比變化'))
        image=BytesIO()
        with Image.open(root/f'assets/img/markets/{photo}.webp') as source:
            ImageOps.fit(source.convert('RGB'),(1012,234)).save(image,'JPEG',quality=90)
        p.insert_image((45,151,551,268),stream=image.getvalue())
        plot(p,tracks,285)
        box(p,45,537,506,30,last+'   /   '+t('Trading desk','交易台觀察'),13,True,'#8d2027')
        box(p,45,578,506,95,records[last]['article']['paras'][para],11)
        box(p,45,686,506,80,'    ·    '.join(name(i)+'  '+value(i,price(first,i))+' → '+value(i,price(last,i)) for i in tracks),10,True)
        p=page(label,title+'   /   '+t('Scorecard','行情對照'),span)
        table(p,ids,[first,last] if first!=last else [last],147,True)
    section(t('Boardroom playbook','董事會實務手冊'))
    original(13,14)
    section(t('Trading desk chronicles','交易台紀實'))
    for batch in chunks(dates,3):
        p=page('05  /  TRADING DESK CHRONICLES',t('Trading desk chronicles','交易台紀實'),batch[0]+' – '+batch[-1])
        for j,d in enumerate(batch):
            r=records[d]
            a=r['article']
            y=143+206*j
            line(p,y,red)
            box(p,45,y+8,505,18,d+'    /    '+r['edition']['time']+' UTC+8     ·     No. '+str(r['edition']['issue']),9,True,'#962332')
            box(p,45,y+29,505,31,a['headline'],15,True)
            box(p,45,y+59,505,90,'  '.join([a['dek'],*a['paras'][1:3]]),10)
            box(p,45,y+152,505,40,'    ·    '.join(name(i)+'  '+value(i,price(d,i)) for i in [0,17,30]),10,True)
    section(t('Statistical appendix','統計附錄'))
    for batch in chunks(dates,5):
        for title,indices in [(t('Equity indices','全球股市'),range(17)),(t('Rates, FX, commodities and crypto','利率、外匯、商品與數位資產'),range(17,35))]:
            p=page('06  /  STATISTICAL APPENDIX',title,batch[0]+' – '+batch[-1]+'   /   '+t('Archived quotes by date','各日歸檔快照'))
            table(p,indices,batch,150)
    section(t('Outlook and risks','前瞻與風險'))
    # Only the superseded edition had daily sheets after the back cover.
    end=next(i+1 for i in range(len(src)-1,13,-1) if 'www.mahayanacap.com' in src[i].get_text().lower())
    original(end-1,end)
    doc.set_toc(toc)
    p=doc[1]
    for j,(_,title,num) in enumerate(toc):
        y=148+48*j
        line(p,y)
        box(p,45,y+12,48,24,f'{num:02}',13,True,'#971e2a')
        box(p,100,y+12,440,26,title,13,True)
        p.insert_link({'kind':pdf.LINK_GOTO,'from':pdf.Rect(45,y,551,y+46),'page':num-1})
    box(p,45,614,505,138,t('Editor’s note. The cover and boardroom essays retain their original publication context. The dashboard, reports and ledgers use the latest archived snapshots for each date, not synchronized closing prices. Quotes may repeat when venues are closed. Source: Mahayana Global Markets Brief.',
        '編者按：封面與董事會專題保留撰稿當時的市場背景。總覽、專題行情、交易台紀實與統計附錄依各日最後歸檔快照編製，並非各市場同步收盤價。遇休市，報價可能沿用前一交易日。資料來源：Mahayana 全球金融市場簡報。'),11)
    if len(doc)!=20:
        p=doc[-2]
        p.draw_rect((533,788,555,806),color=None,fill=paper)
        p.insert_text((538,800),str(len(doc)-1),fontsize=9,color=red)
    doc.set_metadata({'title':'Mahayana Monthly · '+month+' · '+edition,'author':'Mahayana Capital'})
    src.close()
    doc.subset_fonts()
    result=doc.tobytes(garbage=4,deflate=True)
    count=len(doc)
    doc.close()
    with pdf.open(stream=result,filetype='pdf') as check:
        assert 'www.mahayanacap.com' in check[-1].get_text().lower()
        assert '2027' in check[-2].get_text()
        assert len(check[1].get_links())==len(toc)
        assert all(d in ''.join(check[i].get_text() for i in range(14,toc[-2][2]-1)) for d in dates)
        assert len(result)<24*1024**2
    html,n=re.subn(re.escape(file.name)+r'(?:\?v=[^"\s]+)?',file.name+'?v='+version,html)
    assert n>=2
    html=re.sub(r'(繁體中文版 · |English edition · )\d+( 頁| pages)',rf'\g<1>{count}\g<2>',html,count=1)
    html=html.replace('四日完整統計附錄','逐日統計附錄')
    status=t('Market review: ','市場回顧：')+span
    html,n=re.subn(r'<p class="monthly-coverage">.*?</p>',f'<p class="monthly-coverage">{status}</p>',html,count=1)
    assert n==1
    file.write_bytes(result)
    site.write_text(html,encoding='utf8',newline='\n')
    print(edition,span,count,len(result))

for edition in ('en','zh-tw'):
    compose(edition)
