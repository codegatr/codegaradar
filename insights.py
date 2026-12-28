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


def plan_ids(plan,journal):
    # The send and its response are written consecutively. Do not guess by symbol.
    import json
    try:
        if not plan['listClientOrderId'].startswith('AR'):return ()
        with journal.open('rb') as file:
            file.seek(max(0,file.seek(0,2)-16384))
            lines=file.read().splitlines()
        if len(lines)<2:return ()
        sent=lines[-2].decode('utf8').split(maxsplit=3)
        accepted=lines[-1].decode('utf8').split(maxsplit=3)
        if sent[2]!='Gönderim' or json.loads(sent[3])!=plan or accepted[2]!=plan['symbol']:return ()
        ids=json.loads(accepted[3])
        if not isinstance(ids,list) or len(ids)!=3 or any(type(i)!=int or i<0 for i in ids):return ()
        return tuple(ids) if len(set(ids))==3 else ()
    except (OSError,ValueError,KeyError,AttributeError,TypeError,IndexError):
        return ()


def exit_pair(plan,ids,orders,observed,now):
    # Check a single snapshot. No inference about execution, holdings or later fills.
    if not plan:return 'none',''
    if observed is None or not 0<=now-observed<=40:
        return 'unknown','Güncel açık emir verisi bekleniyor'
    if not ids:return 'unknown','Yerel emir grubu eşleştirilemedi'
    try:
        same=[r for r in orders if r['symbol']==plan['symbol'] and r['orderId'] in ids]
        if not same:return 'unknown','Planın açık emirleri bulunamadı • Sonucu kontrol edin'
        if len(same)!=2 or len({r['orderId'] for r in same})!=2:
            return 'check','İki bağlı satış görülmedi • Emirleri kontrol edin'
        group=same[0]['orderListId']
        if type(group)!=int or group<0 or any(r['orderListId']!=group for r in same):
            return 'check','Satış grupları uyuşmuyor'
        legs={r['type']:r for r in same}
        if set(legs)!={'LIMIT_MAKER','STOP_LOSS'} or any(r['side']!='SELL' for r in same):
            return 'check','Hedef ve stop birlikte doğrulanamadı'
        target,stop=legs['LIMIT_MAKER'],legs['STOP_LOSS']
        if stop.get('trailingDelta') is not None:return 'check','Sabit stop doğrulanamadı'
        for order,key,field in ((target,'price','pendingAbovePrice'),(stop,'stopPrice','pendingBelowStopPrice')):
            price=D(order[key])
            if not price.is_finite() or price<=0 or price!=D(plan[field]):
                return 'check','Hedef veya stop fiyatı planla uyuşmuyor'
        if D(stop['stopPrice'])>=D(target['price']):return 'check','Çıkış seviyeleri tutarsız'
        size=D(plan['pendingQuantity'])
        if not size.is_finite() or size<=0 or any(D(r['origQty'])!=size for r in same):
            return 'check','Satış miktarı planla uyuşmuyor'
        if any(r['status']=='PARTIALLY_FILLED' or D(r['executedQty'])>0 for r in same):
            return 'check','Kısmi satış • Kalan miktarı kontrol edin'
        if any(r['status']!='NEW' or D(r['executedQty'])!=0 for r in same):
            return 'check','Satışların açık olduğu doğrulanamadı'
        return 'matched','Hedef ve stop planla eşleşiyor'
    except (TypeError,KeyError,ValueError,ArithmeticError):
        return 'unknown','Eksik emir bilgisi • Eşleşme doğrulanamadı'


class ScanAudit:
    """Last valid screen scan per closed candle. Never used for trade decisions."""
    labels=('Yetersiz parite','Yükseliş oranı düşük','Sinyal yok','Filtre geçti ve sinyal var')

    def __init__(self):
        self.history={}

    def describe(self,rows,now,*,record=False):
        slot=int(now//900)
        passed,reason=C.market_gate(rows,now)
        n=len(rows)
        if not n:return False,'Tarama verisi bekleniyor'
        if not passed and reason.startswith('Mumlar'):
            return False,'Mumlar doğrulanamadı • Yeni tarama bekleniyor'
        rising=sum(C.D(r[-1][-1][4])>C.D(r[-1][-5][4]) for r in rows)
        signals=sum(r[5]=='İzle' for r in rows)
        needed=(3*n+4)//5
        if n<30:
            stage=0
            note=f'{n}/30 parite • En az {30-n} parite daha gerekli'
        elif not passed:
            stage=1
            note=f'1 sa yükselen {rising}/{n} • %60 için {needed} gerekli'
        elif not signals:
            stage=2
            note='Piyasa uygun • Strateji sinyali yok'
        else:
            stage=3
            note=f'{signals} aday • Emir koşulları ayrıca kontrol edilir'
        if record:
            self.history[slot]=stage
            self.history={t:v for t,v in self.history.items() if slot-96<t<=slot}
        return stage==3,note

    def report(self,now):
        slot=int(now//900)
        stages=[v for t,v in self.history.items() if slot-96<t<=slot]
        lines=[f'Son 24 saat • {len(stages)}/96 mum gözlendi','']
        lines.extend(f'{label}    {stages.count(i)}' for i,label in enumerate(self.labels))
        lines.extend(['','Her 15 dakikalık mum için son geçerli ekran taraması sayılır.',
                      'Uygulama açıldığından beri gözlenen mumları içerir.',
                      'İşlem motoru ayrı tarar. Aday sayısı gerçekleşen emir sayısı değildir.'])
        return '\n'.join(lines)
