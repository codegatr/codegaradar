"""Isolated paper portfolios. Inputs are public snapshots, never API keys."""
import json

NAMES=('Radar','Güçlü hacim','Dengeli RSI','İz süren','Süre 60 dk')
FEE=.001
SLIP=.0005
STAKE=7.
START=30.
STEP=900000

def blank():
    return dict(net=0.,peak=START,dd=0.,fees=0.,slip=0.,closed=0,wins=0,pos=None,
                last_bar=0,mark=0.,worst=0.,missing=False)

def signal(row):
    symbol,price,_,_,spread,label,move,rsi,vol=row[:9]
    bar=row[-1][-1]
    if label!='İzle' or not 0<=spread<=.15:return
    return dict(symbol=symbol,close=float(bar[4]),bar=int(bar[6]),rsi=rsi,volume=vol,ref=price)

def accepts(i,s):
    return i in (0,3,4) or (i==1 and s['volume']>=2.5) or (i==2 and 52<=s['rsi']<=62)

def equity(a,mark):
    a['mark']=mark
    value=START+a['net']+mark
    a['peak']=max(value,a['peak'])
    a['dd']=max(a['dd'],100*(1-value/a['peak']))

class Lab:
    def __init__(self,path=None):
        self.path=path
        self.count=0
        self.accounts=[blank() for _ in NAMES]
        self.events=[]
        self.started=self.last=0
        self.pending=[]
        self.error=''
        self.saved=0
        if path and path.exists():
            try:
                data=json.loads(path.read_text('utf8'))
                if len(data['accounts'])!=len(NAMES) or not all(blank().keys()<=a.keys() for a in data['accounts']):raise ValueError()
                self.accounts=data['accounts']
                self.events=data['events']
                self.started=data['started']
                self.last=data['last']
            except Exception:
                self.error='Sanal kayıt okunamadı. Dosya korunuyor.'
                self.path=None

    def save(self):
        if not self.path:return
        try:
            tmp=self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(accounts=self.accounts,events=self.events,
                started=self.started,last=self.last),allow_nan=False),'utf8')
            tmp.replace(self.path)
            self.saved=self.last
            self.error=''
        except (OSError,ValueError):self.error='Sanal kayıt kaydedilemedi.'

    def scan(self,rows,now):
        self.pending=[]
        self.pending=[s for row in rows if (s:=signal(row)) and 0<now-s['bar']<=STEP]
        self.scanned=now

    def event(self,i,ts,action,s,price,net=None):
        self.events.insert(0,[ts,NAMES[i],action,s['symbol'],price,s['rsi'],s['volume'],net])
        del self.events[250:]

    def enter(self,i,a,s,ask,ts):
        if a['pos'] or s['bar']<=a['last_bar'] or START+a['net']<STAKE*(1+FEE):return False
        if not accepts(i,s) or abs(ask/s['close']-1)>.01 or abs(ask/s['ref']-1)>.003:return False
        paid=ask*(1+SLIP)
        units=STAKE/paid
        a['pos']=dict(s,entry=paid,units=units,ts=ts)
        a['fees']+=STAKE*FEE
        a['slip']+=(paid-ask)*units
        a['last_bar']=s['bar']
        self.event(i,ts,'Alım',s,paid)
        return True

    def mark(self,i,a,ts,bid,low,high,opening=None):
        p=a['pos']
        target,stop=p['entry']*1.04,p['entry']*.98
        if ts<p.get('observed',p['ts']):return
        p['observed']=ts
        # Only earlier observations may raise today's stop.
        trailing=i==3 and p.get('peak',0)>=p['entry']*1.02
        if trailing:stop=max(stop,p['peak']*.99)
        reason=None
        if low<=stop:
            reason='İz stop' if trailing else 'Stop'
            raw=min(stop,bid if opening is None else opening)
        elif high>=target:
            reason='Hedef'
            raw=target
        else:
            raw=bid
            if i==4 and ts-p['ts']+int(opening is not None)>=4*STEP:reason='Süre'
            if i==3:p['peak']=max(p.get('peak',0),high)
        price=raw*(1-SLIP)
        proceeds=p['units']*price
        net=proceeds*(1-FEE)-STAKE*(1+FEE)
        if reason:
            a['fees']+=proceeds*FEE
            a['slip']+=(raw-price)*p['units']
            a['net']+=net
            a['wins']+=int(net>0)
            a['closed']+=1
            a['worst']=min(a['worst'],net)
            a['pos']=None
            self.event(i,ts,reason,p,price,net)
        equity(a,0 if reason else net)

    def pulse(self,quotes,now):
        if not quotes or now<=self.last:return
        if not self.started:self.started=now
        self.last=now
        changed=False
        for i,a in enumerate(self.accounts):
            p=a['pos']
            if p:
                q=quotes.get(p['symbol'])
                a['missing']=not q or q[0]<=p['ts'] or not 0<=now-q[0]<=60000 or not 0<q[1]<=q[2]
                if not a['missing']:
                    self.mark(i,a,q[0],q[1],q[1],q[1])
                    changed|=not a['pos'] or i==3
                continue
            for s in self.pending:
                q=quotes.get(s['symbol'])
                if not q or not self.scanned<q[0]<=now or now-self.scanned>90000 or now-s['bar']>STEP:continue
                ts,bid,ask=q
                if now-ts>60000 or not 0<bid<=ask<=bid*1.0015:continue
                if self.enter(i,a,s,ask,ts):
                    self.mark(i,a,ts,bid,bid,bid)
                    changed=True
                    break
        if changed or now-self.saved>=60000:self.save()

def replay(rows,analyse):
    # Current universe, historical candles only. No current RSI or price is reused.
    lab=Lab()
    bars={r[0]:r[-1] for r in rows if len(r[-1])>=51}
    if not bars:return lab
    end=max(b[-1][6] for b in bars.values())
    bars={s:b for s,b in bars.items() if b[-1][6]==end and all(y[6]-x[6]==STEP for x,y in zip(b,b[1:]))}
    if not bars:return lab
    lab.count=len(bars)
    n=min(map(len,bars.values()))
    bars={s:b[-n:] for s,b in bars.items()}
    lab.started=next(iter(bars.values()))[50][0]
    lab.last=end
    for j in range(50,n):
        picks=[]
        for symbol,b in bars.items():
            try:label,move,rsi,vol,*_=analyse(b[:j])
            except (ZeroDivisionError,ValueError):continue
            if label=='İzle':
                prev=b[j-1]
                picks.append(dict(symbol=symbol,close=float(prev[4]),bar=prev[6],rsi=rsi,volume=vol,ref=float(prev[4])))
        picks.sort(key=lambda s:(-s['volume'],s['symbol']))
        for i,a in enumerate(lab.accounts):
            if not a['pos']:
                for s in picks:
                    bar=bars[s['symbol']][j]
                    if lab.enter(i,a,s,float(bar[1])*1.0005,bar[0]):break
            if a['pos']:
                bar=bars[a['pos']['symbol']][j]
                op,hi,lo,close=[float(x)*.9995 for x in bar[1:5]]
                lab.mark(i,a,bar[6],close,lo,hi,opening=op)
    return lab

def split_test(data,analyse,progress,days=7):
    cut={7:4,30:20}[days]
    if not data or any(len(b)!=120+96*days for b in data.values()):raise ValueError('Missing candles')
    frames=[]
    for j in range(120,120+days*96):
        if (j-120)%96==0:progress(f'Sinyaller hesaplanıyor   {(j-120)//96+1} / {days} gün')
        picks=[]
        rising={s for s,b in data.items() if float(b[j-1][4])>float(b[j-5][4])}
        # A falling pair may be excluded, so use the smallest possible universe.
        if len(rising)*5<(len(data)-int(len(data)>30))*3:
            frames.append((j,rising,picks))
            continue
        for symbol,b in data.items():
            prev=b[j-1]
            price=float(prev[4])
            try:label,_,rsi,vol,*_=analyse(b[j-120:j])
            except (ZeroDivisionError,ValueError):continue
            if label=='İzle':
                picks.append(dict(symbol=symbol,close=price,bar=prev[6],rsi=rsi,volume=vol,ref=price))
        picks.sort(key=lambda s:(-s['volume'],s['symbol']))
        frames.append((j,rising,picks))
    result=_play(data,frames,cut)
    checks=frames[cut*96:]
    result['without']={}
    if len(data)>30:
        for k,symbol in enumerate(sorted(data),1):
            progress(f'Pariteler tek tek çıkarılıyor   {k} / {len(data)}')
            trial=_play(data,checks,cut,symbol)
            result['without'][symbol]=[stressed(a) for a in trial['test']]
    return result


def _play(data,frames,cut,omit=None):
    count=len(data)-int(omit is not None)
    train,test=Lab(),Lab()
    daily=[]
    bars=next(iter(data.values()))
    for model in (train,test):
        for a in model.accounts:a.update(streak=0,max_streak=0)
    for j,rising,signals in frames:
        up=len(rising)-int(omit in rising)
        picks=signals if up*5>=count*3 else ()
        book=train if j<120+cut*96 else test
        for i,a in enumerate(book.accounts):
            if not a['pos']:
                for s in picks:
                    if s['symbol']==omit:continue
                    bar=data[s['symbol']][j]
                    if book.enter(i,a,s,float(bar[1])*1.0005,bar[0]):break
            if a['pos']:
                bar=data[a['pos']['symbol']][j]
                op,hi,lo,close=[float(x)*.9995 for x in bar[1:5]]
                prev_net=a['net']
                book.mark(i,a,bar[6],close,lo,hi,opening=op)
                if not a['pos']:
                    a['streak']=a['streak']+1 if a['net']<prev_net else 0
                    a['max_streak']=max(a['streak'],a['max_streak'])
        if (j-119)%96==0:
            daily.append(dict(end=bars[j][6],phase='train' if book is train else 'test',
                models=[dict(net=a['net'],mark=a['mark'],dd=a['dd'],closed=a['closed'],
                    wins=a['wins'],stress=stressed(a),streak=a['max_streak']) for a in book.accounts]))
    return dict(daily=daily,symbols=sorted(s for s in data if s!=omit),count=count,start=bars[120][0],split=bars[120+cut*96][0],end=bars[-1][6],
                train=train.accounts,test=test.accounts)

def total(a):
    return a['net']+a['mark']

def leader(result):
    eligible=[i for i,a in enumerate(result['train']) if a['closed'] and total(a)>0]
    return max(eligible,key=lambda i:total(result['train'][i]),default=None)

def stressed(a):
    # Fixed fill times and quantities. Reprice each side with one extra SLIP.
    bought=STAKE*(a['closed']+int(bool(a['pos'])))*(1+FEE)
    sold=bought+total(a)
    return total(a)-SLIP*(bought/(1+SLIP)+sold/(1-SLIP))


def resilient(result):
    return [name for name,a,b in zip(NAMES,result['train'],result['test'])
            if a['closed'] and b['closed'] and min(stressed(a),stressed(b))>0]


def changes(result,index):
    previous=0.
    phase=None
    for day in result['daily']:
        if phase!=day['phase']:
            previous=0.
            phase=day['phase']
        current=total(day['models'][index])
        yield current-previous
        previous=current


def sensitivity(result,index):
    scenarios=[(values[index],symbol) for symbol,values in result['without'].items()]
    if not scenarios:return None
    worst,symbol=min(scenarios)
    return sum(v>0 for v,_ in scenarios),len(scenarios),worst,symbol
