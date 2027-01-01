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
art=Path(__file__).with_name(month+'.png')
version = dates[-1].replace('-','')+'-review-'+hashlib.sha256(
    art.read_bytes()+Path(__file__).read_bytes().replace(b"\r\n",b"\n")+json.dumps(list(archive.values()),sort_keys=True).encode()).hexdigest()[:9]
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

def feature(label,title,dek,rows):
    p=page(label,title,dek)
    for j,(tag,head,body) in enumerate(rows):
        y=159+j*198
        line(p,y,red)
        box(p,45,y+14,506,32,tag,16,True,'#993824')
        box(p,45,y+54,506,36,head,17,True)
        box(p,45,y+96,500,96,body,12)

def cover():
    p=doc.new_page(width=596,height=843)
    p.insert_image(p.rect,filename=str(art),keep_proportion=False)
    for y,size,s in [(15,10,month+'     /     Nº 02     /     '+t('ENGLISH','繁體中文')),
                     (36,46,'Mahayana Monthly'),(103,27,t('The Copper Clock','銅價與時間差')),
                     (145,13,t('When materials move faster than contracts','當原料價格跑在合約之前'))]:
        box(p,20,y,556,size*1.4,s,size,True,'#162b36' if y!=103 else '#913724','center')

def story():
    copper=value(31,price(last,31))
    feature('COVER STORY   /   I',t('The Copper Clock','銅價與時間差'),last+'   /   '+t('Copper futures · USD per pound','銅期貨 · 美元／磅'),[
        (copper,t('A quote is not an invoice','報價不是發票'),
         t('The latest archived copper quote gives a cable maker a starting point. Its supplier may use a monthly average, then add a fabrication premium and freight. A move on the screen reaches the factory through that formula.',
           '本期最新歸檔銅價是電纜廠估算成本的起點。供應商可能按月均價結算，再加上加工費和運費。螢幕上的價格變動，得經過這道公式才會進入工廠的帳本。')),
        ('01 / 02',t('The order book remembers yesterday','訂單記住了昨天的價格'),
         t('A fixed bid to wire a building can remain open for weeks. If the builder signs just before expiry, the cable maker may still have to buy metal at a price its bid never contemplated.',
           '一份建築配線報價可能數週內都有效。若建商在最後一天簽約，電纜廠才去採購，當初報價預留的利潤未必足以吸收這幾週的銅價變化。')),
        ('01 / 03',t('Find the unpriced tonnes','找出還沒定價的噸數'),
         t('Start with committed deliveries. Subtract metal already held for those jobs and purchases with a locked price. The remainder is the volume still exposed to a new supplier quote.',
           '從承諾交付的數量中扣除已為訂單預留的現貨，再扣掉已鎖價的採購量。餘額才是下一張供應商報價單真正會影響的部分。'))])
    feature('COVER STORY   /   II',t('Three dates on one reel','一卷電纜的三個日期'),t('Follow the metal from a purchase order to a bank receipt.','從採購單一路追到銀行入帳。'),[
        ('T₁',t('The mill fixes a price','銅廠定價'),
         t('Record when the mill sets the base price, separately from when payment falls due. A locked purchase removes price uncertainty for that reel, but the supplier still needs to be paid.',
           '銅廠確認基準價與要求付款是兩件事。採購鎖價後，這卷電纜的原料成本已經確定，供應商帳款卻仍可能比客戶回款早到。')),
        ('T₂',t('The customer accepts a reset','客戶接受調價'),
         t('A surcharge may apply only to new shipments after a quarterly review. Separate reels already dispatched from reels still on the loading dock. Their margins can differ despite identical production costs.',
           '季度檢討後的附加費可能只適用於新出貨。把已發運的線卷與仍停在裝貨區的分開看，即使生產成本相同，兩批貨的毛利也可能不同。')),
        ('T₃',t('The bank records cash','銀行入帳'),
         t('If the buyer starts the payment clock at site acceptance, a delayed inspection extends the funding gap. Read the acceptance clause alongside the stated number of credit days.',
           '若買方從工地驗收日才開始計算帳期，一次延期驗收就會拉長墊款時間。讀合約時，付款天數與驗收條件要放在一起看。'))])
    feature('COVER STORY   /   III',t('Who funds the difference?','誰來墊付差額？'),t('Illustrative order · USD 100,000 of copper · no tax or financing costs','假設訂單 · 原料成本十萬美元 · 暫不計稅費與融資成本'),[
        ('+$10,000',t('The cash call','先付出去的錢'),
         t('Assume the metal bill rises by 10% before procurement. The supplier now requires $110,000. If paid before collection, the factory advances the full increase.',
           '假設採購前銅材成本上漲一成，供應商現在要收十一萬美元。若先付款再收款，工廠便要先墊出全部一萬美元的增幅。')),
        ('+$7,000',t('The recovery','能收回的部分'),
         t('The contract allows 70% of the increase to be billed later. That creates a $7,000 claim once approved. Until the buyer pays, the claim cannot fund the next reel.',
           '合約允許日後轉嫁漲幅的七成。調價獲批後，工廠多了七千美元應收款；但在客戶付款前，這筆錢還不能用來採購下一卷銅材。')),
        ('−$3,000',t('The lasting margin loss','留下的毛利缺口'),
         t('After collection, the extra $7,000 of revenue offsets only part of the $10,000 cost increase. Shortening the payment term helps liquidity. Changing the recovery formula changes gross profit.',
           '收款後，新增七千美元收入只抵消了一萬美元成本增幅的一部分。縮短帳期改善流動性；改變轉嫁公式，才會改變這筆訂單的毛利。'))])

def playbook():
    feature('BOARDROOM   /   I',t('Audit the reset clause','檢查調價條款'),t('Three tests for the next contract review.','下次審約時，用三個問題檢驗條款。'),[
        ('A',t('Do both sides use the same benchmark?','買賣雙方用的是同一個指標嗎？'),
         t('Put a supplier invoice next to the customer schedule. Match the exchange, contract month, currency and unit. Even a full pass-through leaves a gap if one side uses pounds and the other uses tonnes without consistent conversion.',
           '把供應商發票與客戶調價表並排，逐項核對交易所、合約月、幣別與單位。即使全額轉嫁，若一邊按磅、一邊按噸，又沒有一致的換算方式，仍會出現差額。')),
        ('B',t('When does the cap bind?','何時觸及上限？'),
         t('Replay the largest recent supplier revision under the proposed clause. Mark where the customer ceiling stops recovery. Above that point every further dollar lands with the manufacturer.',
           '將最近一次幅度最大的供應商調價套入新條款，標記客戶願意承擔的上限。越過那一點，往後每一美元的漲幅都要由製造商吸收。')),
        ('C',t('Can a disputed line delay the whole bill?','單項爭議會拖住整張發票嗎？'),
         t('Trace one challenged surcharge through the billing system. If the uncontested base invoice was frozen too, the working capital at risk exceeds the disputed adjustment.',
           '沿著帳務系統追蹤一筆有爭議的附加費。若連沒有爭議的基本貨款也被凍結，受影響的營運資金就遠高於調價本身。'))])
    feature('BOARDROOM   /   II',t('A weekly cash bridge','每週資金缺口表'),t('Pair each operating measure with an owner.','把每一項營運指標交給能核實它的人。'),[
        ('01',t('Procurement: uncovered volume','採購：未鎖價數量'),
         t('Group open orders by shipment week. For each group show the copper requirement, allocated stock and fixed purchases. Reconcile the total against warehouse records to avoid allocating the same reel twice.',
           '按出貨週彙總未交訂單，列出用銅量、已分配庫存與鎖價採購量。逐筆與倉庫核對，避免同一卷銅材被分配給兩筆訂單。')),
        ('02',t('Sales: approved recovery','業務：已確認的調價'),
         t('Split requested surcharges into accepted, pending and rejected amounts. Record the first eligible shipment for each approval. A verbal agreement is not a collection date.',
           '把要求調整的金額分成已核准、待確認與遭拒三組。每筆核准都要註明最早適用的出貨批次，不能把口頭同意當成回款日期。')),
        ('03',t('Treasury: peak funding','財務：資金需求高峰'),
         t('Accumulate supplier payments less receipts by week. Move the largest customer receipt one week later and locate the new peak. A monthly total can hide a midmonth shortfall.',
           '逐週累計支付給供應商的金額，扣除實收款。把最大一筆客戶回款推遲一週，再找出新的資金高峰。整月合計很容易掩蓋月中的缺口。'))])

def outlook():
    feature('OUTLOOK',t('Three prices to revisit','下次覆核的三個價格'),last+'   /   '+t('Latest archived observations, not synchronized closes','最新歸檔快照，非同步收盤價'),[
        (value(31,price(last,31)),t('Copper · raw material exposure','銅 · 原料曝險'),
         t('Compare the next supplier reset with the same pricing window in the contract. A holiday quote can carry forward the previous session and cannot establish a new trend on its own.',
           '下次供應商調價時，先比較合約指定期間的均價。假日報價可能沿用上一交易日的行情，單靠一筆快照無法判斷新趨勢。')),
        (value(30,price(last,30)),t('Brent · freight adjustments','布蘭特原油 · 運費調整'),
         t('Ask which fuel index the carrier uses and when it resets. Brent provides context, but it cannot replace a route-specific fuel surcharge schedule.',
           '向承運商確認燃料指數與調整日期。布蘭特原油提供背景，卻不能代替個別航線的燃料附加費表。')),
        (value(17,price(last,17))+'%',t('US ten-year yield · funding context','美國十年期公債殖利率 · 融資環境'),
         t('Use the actual rate on the working capital facility to cost a longer collection period. The Treasury yield is a reference for the broader market, not a factory’s short-term borrowing rate.',
           '估算回款延後的成本時，應使用企業營運額度的實際利率。公債殖利率反映大環境，並非工廠短期借款的報價。'))])
    p=doc.new_page(width=596,height=843)
    p.draw_rect(p.rect,fill=(.06,.15,.20),color=None)
    p.insert_image((39,36,230,104),filename=str(root/'assets/img/MAHAYANA_CAPITAL_logo_web_white_v2.png'))
    box(p,45,136,506,40,t('Between the invoice and the payment','從開票到收款之間'),22,True,'white')
    box(p,45,191,506,32,'MAHAYANA MONTHLY     /     '+month,11,True,'#edb384')
    with Image.open(art) as im:
        stream=BytesIO()
        ImageOps.fit(im.convert('RGB'),(1192,776),centering=(.5,.9)).save(stream,'JPEG',quality=92)
    p.insert_image((0,244,596,632),stream=stream.getvalue())
    box(p,45,672,506,65,t('Source: Mahayana Global Markets Brief. Quotes may be delayed. For information only; not investment advice.','資料來源：Mahayana 全球金融市場簡報。報價可能延遲，僅供參考，不構成投資建議。'),11,False,'white')
    box(p,45,749,506,26,'www.mahayanacap.com/'+t('','zh-tw/')+'markets/',13,True,'white')
    box(p,45,784,506,22,'© '+month[:4]+' Mahayana Capital Partners LLC',9,False,'white')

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
    if len(dates)==1:
        rates=[q[last][i]['pct'] for i in indices]
        scale=142/max(.01,*map(abs,rates))
        box(p,45,y,506,24,t('Latest reported change (%)','行情來源最新漲跌幅（%）'),11,True)
        for j,(i,v) in enumerate(zip(indices,rates)):
            top=y+40+j*56
            box(p,45,top,120,24,name(i),11,True)
            box(p,465,top,80,24,f'{v:+.2f}%',11,True,align='right')
            p.draw_line((310,top-7),(310,top+26),color=black)
            if v: p.draw_line((310,top+9),(310+v*scale,top+9),color=green if v>0 else red,width=13)
        return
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
    global doc,t,toc,q,last,price,name,delta
    zh=edition=='zh-tw'
    t=lambda en,tw: tw if zh else en
    last=dates[-1]
    records={d:archive[d,t('en','zh')] for d in dates}
    symbols=[a['symbol'] for a in records[first]['quotes']]
    assert len(set(symbols))==35 and symbols[17]=='^TNX' and symbols[30]=='BZ=F' and symbols[31]=='HG=F'
    q={}
    for d,r in records.items():
        mapped={a['symbol']:a for a in r['quotes']}
        q[d]=[mapped[s] for s in symbols]
    price=lambda d,i:q[d][i]['price']
    name=lambda i:q[last][i]['name']
    delta=lambda i:"—" if first==last else change(i,price(first,i),price(last,i))
    file=root/f'markets/monthly/{month}-{edition}.pdf'
    site=root/('zh-tw/' if zh else '')/'markets/index.html'
    html=site.read_text(encoding='utf8')
    if f'{file.name}?v={version}' in html: return
    doc=pdf.open()
    toc=[]
    span=first if first==last else first+' – '+last
    cover()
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
    section(t('Cover story · The Copper Clock','封面專題 · 銅價與時間差'))
    story()
    groups=[
        (t('Global equities','環球股市'),range(17),[0,5,14],0,'global-capital-flows'),
        (t('Rates and currencies','利率與匯市'),range(17,27),[21,23,25],1,'markets-hero-nyc'),
        (t('Commodities and digital assets','大宗商品與數位資產'),range(27,35),[27,30,31],2,'ai-data-center')]
    for k,(title,ids,tracks,para,photo) in enumerate(groups):
        section(title)
        label=f'0{k+2}  /  SPECIAL REPORT'
        p=page(label,title,span+'   /   '+t('Snapshot','行情快照') if first==last else span+'   /   '+t('Percentage change from first snapshot','相對首日快照的百分比變化'))
        image=BytesIO()
        with Image.open(root/f'assets/img/markets/{photo}.webp') as source:
            ImageOps.fit(source.convert('RGB'),(1012,234)).save(image,'JPEG',quality=90)
        p.insert_image((45,151,551,268),stream=image.getvalue())
        plot(p,tracks,285)
        box(p,45,537,506,30,last+'   /   '+t('Trading desk','交易台觀察'),13,True,'#8d2027')
        box(p,45,578,506,95,records[last]['article']['paras'][para],11)
        box(p,45,686,506,80,'    ·    '.join(name(i)+'  '+('' if first==last else value(i,price(first,i))+' → ')+value(i,price(last,i)) for i in tracks),10,True)
        p=page(label,title+'   /   '+t('Scorecard','行情對照'),span)
        table(p,ids,[first,last] if first!=last else [last],147,True)
    section(t('Boardroom playbook','董事會實務手冊'))
    playbook()
    section(t('Trading desk chronicles','交易台紀實'))
    for batch in chunks(dates,3):
        p=page('05  /  TRADING DESK CHRONICLES',t('Trading desk chronicles','交易台紀實'),(batch[0] if len(batch)==1 else batch[0]+' – '+batch[-1]))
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
            p=page('06  /  STATISTICAL APPENDIX',title,(batch[0] if len(batch)==1 else batch[0]+' – '+batch[-1])+'   /   '+t('Archived quotes by date','各日歸檔快照'))
            table(p,indices,batch,150)
    section(t('Outlook and risks','前瞻與風險'))
    outlook()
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
    doc.set_metadata({'title':'Mahayana Monthly · '+month+' · '+edition,'author':'Mahayana Capital'})
    doc.subset_fonts()
    result=doc.tobytes(garbage=4,deflate=True)
    count=len(doc)
    doc.close()
    with pdf.open(stream=result,filetype='pdf') as check:
        assert 'www.mahayanacap.com' in check[-1].get_text().lower()
        check[0].get_pixmap().save(str(file.with_suffix('.jpg')),jpg_quality=92)
        assert month in check[-2].get_text()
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
