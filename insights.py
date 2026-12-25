"""Public order book calculations for the UI. No order submission."""
from decimal import Decimal as D
import core as C

def depth(symbol):
    data=C.get('depth',symbol=symbol,limit=20)
    bids,asks=[[(D(p),D(q)) for p,q in data[side] if D(p)>0 and D(q)>0] for side in ('bids','asks')]
    if not bids or not asks or bids[0][0]>=asks[0][0]:raise ValueError('Invalid book')
    return symbol,bids,asks

def impact(asks,amount):
    remaining=D(amount)
    units=D(0)
    for price,volume in asks:
        if price<=0 or volume<=0:raise ValueError()
        cost=min(remaining,price*volume)
        units+=cost/price
        remaining-=cost
        if not remaining and units:
            avg=D(amount)/units
            return avg,max(D(0),(avg/asks[0][0]-1)*100)
    return None

def sample(symbol):
    bars=C.get('klines',symbol=symbol,interval='15m',limit=121)[:-1]
    if len(bars)<50 or not 0<=C.time.time()-bars[-1][6]/1000<900:raise ValueError()
    return symbol,bars[-1][6],float(bars[-1][4]),C.analyse(bars)

def percent(value):
    if 0<value<D('.001'):return '<%0,001'
    return ('%'+format(value,'.3f')).replace('.',',')

def checks(sample,spread):
    _,_,close,(_,move,rsi,vol,fast,slow)=sample
    return [
        ('Kapanış > EMA 9 > EMA 21','Evet' if close>fast>slow else 'Hayır',close>fast>slow),
        ('1 sa   %0 üzeri – %3',f'{move:+.2f}%',0<move<=3),
        ('50 ≤ RSI < 70',f'{rsi:.1f}',50<=rsi<70),
        ('Hacim   ≥ 1,5×',f'{vol:.2f}×',vol>=1.5),
        ('Makas   ≤ %0,15','—' if spread is None else percent(spread),None if spread is None else spread<=D('.15'))]

def week(symbols,api,progress=lambda msg:None,days=7):
    """Compare fixed signal variants on consecutive independent windows."""
    from lab import STEP,split_test
    import threading
    from concurrent.futures import ThreadPoolExecutor, as_completed
    if days not in (7,30):raise ValueError("Invalid range")
    symbols=list(dict.fromkeys(s for s in symbols if s.endswith('USDT')))[:55]
    if len(symbols)<30:raise ValueError('En az 30 USDT paritesi gerekli. Yeni taramayı bekleyin.')
    end=int(api.get('time')['serverTime'])//STEP*STEP-1
    size=120+days*96
    stop=threading.Event()
    def load(symbol):
        if stop.is_set():return
        try:
            bars=[]
            while len(bars)<size:
                if stop.is_set():return
                limit=min(1000,size-len(bars))
                page=api.get('klines',symbol=symbol,interval='15m',limit=limit,endTime=end-len(bars)*STEP)
                if len(page)!=limit:return
                bars=page+bars
            for k,b in enumerate(bars):
                close=end-(size-1-k)*STEP
                if b[6]!=close or b[0]!=close-STEP+1:return
                op,h,l,c=map(float,b[1:5])
                if not (0<l<=op<=h and l<=c<=h<float('inf') and 0<=float(b[7])<float('inf')):return
            return bars
        except api.Slow:
            stop.set()
            raise
        except (ValueError,IndexError,TypeError,KeyError,OSError):return
    data={}
    with ThreadPoolExecutor(3) as pool:
        futures={pool.submit(load,s):s for s in symbols}
        for i,f in enumerate(as_completed(futures),1):
            bars=f.result()
            if bars:data[futures[f]]=bars
            progress(f'Mumlar alınıyor   {i} / {len(symbols)}')
    if len(data)<30:raise ValueError(f'Kesintisiz {days} günlük verisi olan 30 parite bulunamadı.')
    return split_test(data,api.analyse,progress,days)


class StopMonitor:
    # Monitor explicit fixed sell triggers from the open-orders response only.
    def __init__(self):
        self.orders={}
        self.warned=set()
        self.observed=None

    def accept(self,orders,now):
        self.observed=None
        if orders is None:return
        active={}
        for o in orders:
            if (o.get('side')!='SELL' or o.get('type') not in ('STOP_LOSS','STOP_LOSS_LIMIT')
                    or o.get('status') not in ('NEW','PARTIALLY_FILLED') or o.get('trailingDelta') is not None):continue
            try:
                stop=D(str(o['stopPrice']))
                if not stop.is_finite() or stop<=0:continue
                active[o['symbol'],int(o['orderId'])]=stop
            except (KeyError,TypeError,ValueError,ArithmeticError):continue
        self.warned.intersection_update(active)
        self.orders=active
        self.observed=now

    def check(self,snapshot,now):
        if self.observed is None or not 0<=now-self.observed<=40:return [],[]
        fresh=[]
        alerts=[]
        for key,stop in self.orders.items():
            symbol=key[0]
            tick=snapshot.get(symbol)
            if not tick or not -2<=now-tick[0]<=30:continue
            price=D(str(tick[2]))
            if not price.is_finite() or price<=0:continue
            gap=100*(price-stop)/stop
            item=(gap,symbol,price,stop)
            fresh.append(item)
            if gap>D('0.75'):self.warned.discard(key)
            if gap<=D('0.5') and key not in self.warned:
                alerts.append(item)
                self.warned.add(key)
        return sorted(fresh),sorted(alerts)


def summary_fresh(stamp,now):
    return type(stamp) is int and -5000<=now-stamp<=120000


class SessionView:
    # Presentation only. Never infer a fill from a disappearing order.
    def __init__(self,mode):
        self.mode=mode
        self.scans=self.targets=0
        self.last=''
        self.note='Oturum doğrulanıyor'
        self.deadline=0
        self.stage='start'
        self.observed=None
        self.history=[]

    def accept(self,event,stamp,observed=None):
        stage,note,due=event
        self.observed=observed
        self.stage,self.note,self.deadline=stage,note,due
        self.scans+=int(stage=='scan')
        self.targets+=int(stage=='Hedef')
        if stage in ('Hedef','Stop','Boş'):
            self.last=note+' • '+stamp
        if not self.history or self.history[-1][1]!=note:
            self.history.append((stamp,note))
            del self.history[:-8]

    def finish(self,failed,stopped):
        self.deadline=0
        if failed:self.note='Doğrulama veya işlem hatası • Yeni alım kapalı'
        elif stopped:self.note='Kullanıcı durdurdu • Yeni alım kapalı'
        elif self.stage=='blocked':self.note='Oturum bitti • '+self.note
        elif self.stage=='Stop':self.note='Stop gerçekleşti • Oturum kapandı'
        elif self.mode=='Yalnızca takip':self.note='Takip tamamlandı • Yeni alım için oturum başlatın'
        elif self.stage=='Hedef':self.note='Alım sınırına ulaşıldı • Oturum tamamlandı'
        else:self.note='Oturum tamamlandı • Yeni alım kapalı'
        self.stage='done'

    def delayed(self,now):
        if self.stage=='done':return False
        if self.deadline:return now>self.deadline+30
        return self.observed is not None and now-self.observed>90

    def lines(self,now,stopping=False):
        head='Son oturum' if self.stage=='done' else self.mode
        if self.mode=='Yalnızca takip':
            head+='   /   Yeni alım kapalı'
        else:
            head+=f'   /   {self.scans} tarama   •   {self.targets} hedef'
        note=self.note
        if stopping:note='Durdurma istendi • Yeni alım kapalı'
        elif self.delayed(now):note='Yanıt gecikti • Son durum doğrulanamadı'
        elif self.deadline:
            left=max(0,int(self.deadline-now+.999))
            action='Kontrol' if self.stage=='open' else 'Tarama'
            note+=f'   /   {action} ~{left} sn' if left else '   /   Yanıt bekleniyor'
        return head,note,self.last
