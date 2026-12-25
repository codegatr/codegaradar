import json,time,subprocess,urllib.parse,threading,queue,webbrowser,os,sys
from concurrent.futures import ThreadPoolExecutor



class Slow(Exception): pass
def get(path,**params):
    url='https://www.binance.com/bapi/asset/v2/public/asset-service/product/get-products' if path=='products' else 'https://api.binance.com/api/v3/'+path
    if params:url+='?'+urllib.parse.urlencode(params)
    p=subprocess.run([os.path.join(os.environ['SystemRoot'],'System32','curl.exe'),'-q','-sS','--max-time','15','--compressed','-w','\n%{http_code}',url],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    data,_,code=p.stdout.rpartition(b'\n')
    if code in (b'429',b'418'):raise Slow('API sınırı • Taramayı durdurdum')
    if code!=b'200':raise ValueError('Bağlantı hatası '+code.decode())
    return json.loads(data)

def ema(a,n):
    v=sum(a[:n])/n
    for x in a[n:]:v+=(x-v)*2/(n+1)
    return v

def analyse(bars):
    prices=[float(x[4]) for x in bars]
    diff=[b-a for a,b in zip(prices,prices[1:])]
    def smooth(d):
        v=sum(d[:14])/14
        for x in d[14:]:v=(13*v+x)/14
        return v
    u=smooth([max(x,0) for x in diff])
    d=smooth([max(-x,0) for x in diff])
    r=100*u/(u+d) if u+d else 50
    vol=float(bars[-1][7])*20/sum(float(x[7]) for x in bars[-21:-1])
    fast,slow=ema(prices,9),ema(prices,21)
    move=100*(prices[-1]/prices[-5]-1)
    label='Yatay'
    if prices[-1]>fast>slow and move>0:label='Yükseliş'
    if prices[-1]<fast<slow and move<0:label='Düşüş'
    if label=='Yükseliş' and vol>=1.5 and 50<=r<70 and move<=3:label='İzle'
    return label,move,r,vol,fast,slow

cache={}
motion=(0,{})
def measure_speed(rows):
    global motion
    # Publish one immutable snapshot for both UI and trading scans.
    speed={}
    for s,quote,flag,p,change,rate,ratio,spread,seconds,*_ in rows:
        if (seconds or 0)<40 or rate is None or rate*seconds/60<30 or not ratio or spread is None:continue
        speed[s]=(abs(change)*60/seconds,min(ratio,20),rate,change)
    motion=(time.monotonic(),speed)

def speeds():
    timestamp,values=motion
    return values if time.monotonic()-timestamp<90 else {}

def shortlist(pool,limit):
    ranked=sorted(pool,reverse=True)
    chosen=ranked[:limit]
    speed=speeds()
    movers=[t for t in ranked[limit:] if t[1] in speed and speed[t[1]][0]>=.15]
    return chosen+sorted(movers,key=lambda t:speed[t[1]],reverse=True)[:15]

def ranked_signals(rows):
    speed=speeds()
    def priority(row):
        movement,ratio,rate,change=speed.get(row[0],(0,0,0,0))
        return row[5]=='İzle',change>0 and ratio>=2,movement if change>0 else 0,row[8]
    return sorted(rows,key=priority,reverse=True)

def scan(limit=40):
    products=get('products',includeEtf='false')['data']
    supply={x['s']:float(x.get('cs') or 0) for x in products if x.get('q')=='USDT' and x.get('st')=='TRADING' and not any(k in str(x.get('tags')).lower() for k in ('stablecoin','monitoring','leveraged','stock','etf'))}
    ticks=get('ticker/24hr')
    pool=[]
    for x in ticks:
        s=x['symbol']
        if not s.endswith('USDT') or s[:-4] in 'USDC FDUSD TUSD USDP DAI USDE USD1 USDS U USDD XUSD RLUSD'.split():continue
        v=float(x['quoteVolume'])
        b,a=float(x['bidPrice']),float(x['askPrice'])
        cap=supply.get(s,0)*float(x['lastPrice'])
        if not 20e6<=cap<=300e6 or not s.isascii() or not s.isalnum():continue
        if v>=1e6 and b>0 and 1<=a/b<=1.003 and abs(time.time()-x['closeTime']/1000)<90:
            pool.append((v,s,float(x['lastPrice']),float(x['priceChangePercent']),100*(a/b-1),x['closeTime'],cap))
    if not pool:raise ValueError('Güncel fiyat bulunamadı • Sistem saatini kontrol edin')
    stop=threading.Event()
    def one(t):
        v,s,p,ch,spread,ts,cap=t
        end=ts//900000*900000-1
        if stop.is_set():return
        try:
            bars=cache.get(s,[])
            if not bars or bars[-1][6]!=end:
                bars=get('klines',symbol=s,interval='15m',limit=120,endTime=end)
                if len(bars)<50 or bars[-1][6]!=end:return
                cache[s]=bars
            return (s,p,ch,v,spread,*analyse(bars),cap,bars)
        except Slow:
            stop.set()
            raise
        except Exception:return
    with ThreadPoolExecutor(5) as ex:
        rows=list(filter(None,ex.map(one,shortlist(pool,limit))))
    if not rows:raise ValueError('Mum verisi alınamadı')
    return len(pool),rows

def price(x):return f'{x:,.8f}'.rstrip('0').rstrip('.')


from decimal import Decimal as D
import uuid,hashlib,hmac,http.client,ssl

from pathlib import Path
folder=Path(os.environ['LOCALAPPDATA'])/'AksoyRadar'
folder.mkdir(exist_ok=True)
lock=folder/'kontrol.txt'
def log(msg):
    with (folder/'islemler.txt').open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S ')+msg+'\n')

def stop_window(now=None):
    now=time.time() if now is None else now
    journal=folder/'islemler.txt'
    if not journal.exists():return 0,0
    times=[]
    for line in journal.read_text(encoding='utf8').splitlines():
        parts=line.split()
        if len(parts)<4 or parts[3]!='Stop' or not parts[2].endswith('USDT'):continue
        instant=time.mktime(time.strptime(line[:19],'%Y-%m-%d %H:%M:%S'))
        if instant>now-86400:times.append(instant)
    return len(times),sorted(times)[-2]+86400 if len(times)>=2 else 0

def entry_pause(*,pause_enabled=True):
    try:count,until=stop_window()
    except (ValueError,OSError,OverflowError):return 'İşlem günlüğü doğrulanamadı. Alımlar durdu.'
    if until and pause_enabled is not False:return f'{count} stop / 24 sa • Yeni alım için en erken '+time.strftime('%d.%m %H:%M:%S',time.localtime(until))
    return ''

def require_entry(*,pause_enabled=True):
    message=entry_pause(pause_enabled=pause_enabled)
    if message:raise ValueError('API • '+message)

def signed(keys,path,method='GET',**kw):
    ts=get('time')['serverTime']
    q=urllib.parse.urlencode(dict(**kw,recvWindow=5000,timestamp=ts))
    q+='&signature='+hmac.new(keys[1].encode(),q.encode(),hashlib.sha256).hexdigest()
    conn=http.client.HTTPSConnection('api.binance.com',timeout=12,context=ssl.create_default_context())
    try:
        route='/sapi/v1/account/apiRestrictions' if path=='permissions' else '/api/v3/'+path
        if path=='earnUSDT' and method=='GET':route='/sapi/v1/simple-earn/flexible/position'
        conn.request(method,route+('?'+q if method=='GET' else ''),body=q if method=='POST' else None,headers={'X-MBX-APIKEY':keys[0],'Content-Type':'application/x-www-form-urlencoded'})
        res=conn.getresponse()
        data=json.loads(res.read())
        if res.status!=200:raise ValueError('Binance hata kodu '+str(data.get('code')))
        return data
    finally:conn.close()

def check(keys,amount=None,*,details=False):
    rights=signed(keys,'permissions')
    if rights.get('enableWithdrawals') is not False or rights.get('enableAlphaWithdrawals'):
        raise ValueError('API • Çekim izninin kapalı olduğu doğrulanamadı')
    if not rights.get('ipRestrict'):raise ValueError('API • Güvenilir IP kısıtlaması eksik')
    if not rights.get('enableReading') or not rights.get('enableSpotAndMarginTrading'):
        raise ValueError('API • Okuma veya Spot işlem yetkisi eksik')
    a=signed(keys,'account')
    free=next((D(b['free']) for b in a['balances'] if b['asset']=='USDT'),D(0))
    if not a['canTrade']:raise ValueError('Spot işlem izni hesap düzeyinde kapalı.')
    if amount is not None:
        if D(amount) not in (D('6'),D('6.50'),D('7'),D('7.49')):raise ValueError('API • Geçersiz alım tutarı')
        required=D(amount)+D('0.02')
        if free<required:
            raise ValueError(f'API • Bakiye yetersiz. Serbest {free:.4f} USDT, gereken {required:.2f} USDT. Spot kilitlerini ve Earn aboneliğini kontrol edin.')
    if details:
        locked=next((D(b['locked']) for b in a['balances'] if b['asset']=='USDT'),D(0))
        return free,locked
    return free

def balance_report(keys,amount):
    free,locked=check(keys,details=True)
    needed=D(amount)+D('0.02')
    lines=[f'Kontrol başarılı • Spot serbest {free:f} USDT • Kilitli {locked:f} USDT']
    if free<needed:
        lines.append(f'İlk alım için {needed:.2f} USDT gerekli. Eksik {needed-free:f} USDT.')
    else:lines.append(f'İlk alım için gereken {needed:.2f} USDT mevcut.')
    try:
        data=signed(keys,'earnUSDT',asset='USDT')
        rows=data['rows']
        if len(rows)!=int(data['total']):raise ValueError()
        rows=[x for x in rows if x['asset']=='USDT']
        total=sum((D(x['totalAmount']) for x in rows),D(0))
        lines.append(f'Esnek Earn {total:f} USDT • Spot bakiyesine dahil değil.')
        if any(x.get('autoSubscribe') is True for x in rows):
            lines.append('Otomatik abonelik açık. Spot USDT Earn’e taşınabilir.')
    except Exception:lines.append('Earn bakiyesi doğrulanamadı.')
    return '\n'.join(lines)

def commission_ceiling(data,symbol):
    # Ignore fee discounts. Include side charges and tax.
    try:
        if data['symbol']!=symbol:raise ValueError()
        rates=[]
        for side in ('buyer','seller'):
            total=D(0)
            for name in ('standardCommission','specialCommission','taxCommission'):
                block=data[name]
                maker,taker,extra=(D(str(block[k])) for k in ('maker','taker',side))
                if not all(v.is_finite() and 0<=v<1 for v in (maker,taker,extra)):raise ValueError()
                total+=max(maker,taker)+extra
            if total>=1:raise ValueError()
            rates.append(total)
        return tuple(rates)
    except (KeyError,TypeError,ArithmeticError,ValueError):
        raise ValueError('API • Komisyon doğrulanamadı. Yeni alım yapılmadı.') from None


def net_limit(buy,qty,sell,tick,rates):
    # Cover the full purchase even when rounding leaves a small balance unsold.
    from decimal import ROUND_CEILING
    entry,exit_fee=rates
    if not (buy>0 and qty>0 and tick>0 and 0<=entry<1 and 0<=exit_fee<1 and 0<sell<=qty*(1-entry)):
        raise ValueError('API • Komisyon sonrası satış miktarı doğrulanamadı.')
    minimum=buy*qty*(1+entry)*D('1.001')
    unit=sell*(1-exit_fee)
    target=(minimum/(unit*tick)).to_integral_value(rounding=ROUND_CEILING)*tick
    if target*unit<minimum:target+=tick
    return target


def make_order(row,amount='7.49',*,rates=None):
    s,p,_,_,spread,label,*_=row
    if label!='İzle' or spread>0.15:return
    info=get('exchangeInfo',symbol=s)['symbols'][0]
    if not (info['status']=='TRADING' and info['isSpotTradingAllowed'] and info['otoAllowed'] and info['ocoAllowed'] and 'STOP_LOSS' in info['orderTypes']):return
    filters={x['filterType']:x for x in info['filters']}
    tick=D(filters['PRICE_FILTER']['tickSize'])
    step=D(filters['LOT_SIZE']['stepSize'])
    book=get('ticker/bookTicker',symbol=s)
    buy,bid=D(book['askPrice']),D(book['bidPrice'])
    if not 0<bid<=buy<=bid*D('1.0015') or abs(float(buy)/p-1)>.003 or abs(float(buy)/float(row[-1][-1][4])-1)>.01:return
    qty=D(amount)//(buy*step)*step
    sell=qty*D('.997')//step*step
    take=buy*D('1.04')//tick*tick if rates is None else net_limit(buy,qty,sell,tick,rates)
    stop=buy*D('.98')//tick*tick
    if qty<=0 or qty*buy>D(amount) or sell<qty*D('.99') or not take>buy>stop>buy*D('.977') or D(book['askQty'])<qty:return
    if sell<D(filters['LOT_SIZE']['minQty']) or sell*stop<D(filters.get('NOTIONAL',filters.get('MIN_NOTIONAL',{})).get('minNotional','0')):return
    return dict(symbol=s,listClientOrderId='AR'+uuid.uuid4().hex,workingType='LIMIT',workingSide='BUY',workingTimeInForce='FOK',workingPrice=format(buy,'f'),workingQuantity=format(qty,'f'),pendingSide='SELL',pendingQuantity=format(sell,'f'),pendingAboveType='LIMIT_MAKER',pendingAbovePrice=format(take,'f'),pendingBelowType='STOP_LOSS',pendingBelowStopPrice=format(stop,'f'))

# Serialize version changes with the entire send and local journal commit.
transition=threading.Lock()

def market_gate(rows,now=None):
    """Only closed, aligned USDT candles count. Never authorize an order here."""
    now=time.time() if now is None else now
    end=int(now//900)*900000-1
    seen=set()
    rising=0
    try:
        for row in rows:
            symbol=row[0]
            bars=row[-1]
            if not symbol.endswith('USDT') or symbol in seen or len(bars)<5:raise ValueError()
            closes=[]
            for i in range(5):
                bar=bars[-1-i]
                if bar[6]!=end-i*900000:raise ValueError()
                price=D(bar[4])
                if not price.is_finite() or price<=0:raise ValueError()
                closes.append(price)
            seen.add(symbol)
            rising+=int(closes[0]>closes[-1])
    except (ArithmeticError,ValueError,TypeError,IndexError,KeyError,AttributeError):
        return False,'Mumlar doğrulanamadı • Alım bekliyor'
    n=len(seen)
    if n<30:return False,f'Veri bekleniyor • {n}/30 parite'
    ok=5*rising>=3*n
    return ok,f'1 sa yükselen {rising}/{n} (%{100*rising/n:.1f}) • '+('Eşik geçti' if ok else 'Alım bekliyor')

def execute(keys,row,event,amount='7.49',*,universe=(),quick=False,pause_enabled=True):
    with transition:
        if event.is_set():return
        return submit(keys,row,event,amount,universe=universe,quick=quick,pause_enabled=pause_enabled)

def submit(keys,row,event,amount,*,universe=(),quick=False,pause_enabled=True):
    if not any(r is row for r in universe) or not market_gate(universe)[0]:return
    if not D('6')<=D(amount)<=D('7.49'):raise ValueError('Bütçe aralık dışı')
    rates=None
    if quick:
        if row[5]!='İzle' or row[4]>.15:return
        try:rates=commission_ceiling(signed(keys,'account/commission',symbol=row[0]),row[0])
        except Exception:raise ValueError('API • Komisyon doğrulanamadı. Yeni alım yapılmadı.') from None
    order=make_order(row,amount,rates=rates)
    if not order:return
    s=order['symbol']
    if signed(keys,'openOrders',symbol=s):return
    check(keys,amount)
    if event.is_set() or not 0<=time.time()-row[-1][-1][6]/1000<900:return
    require_entry(pause_enabled=pause_enabled)
    if not market_gate(universe)[0]:return
    with lock.open('x',encoding='utf8') as f:f.write(json.dumps(order))
    log('Gönderim '+json.dumps(order))
    if event.is_set():
        lock.unlink()
        return
    result=signed(keys,'orderList/otoco','POST',**order)
    ids=[x['orderId'] for x in result['orders']]
    if len(ids)!=3:raise ValueError('Emir listesi eksik')
    log(s+' '+str(ids))
    return s,ids

def confirmed_target(symbol,ids,orders):
    # A filled target must belong to this exact bracket, with its sibling retired.
    if len(orders)!=3 or len(set(ids))!=3 or {x.get('orderId') for x in orders}!=set(ids):return False
    if any(x.get('symbol')!=symbol for x in orders):return False
    group=orders[0].get('orderListId')
    if type(group)!=int or group<0 or any(x.get('orderListId')!=group for x in orders):return False
    expected={('BUY','LIMIT'):'FILLED',('SELL','LIMIT_MAKER'):'FILLED'}
    for x in orders:
        pair=x.get('side'),x.get('type')
        if pair==('SELL','STOP_LOSS'):
            if x.get('status') not in ('CANCELED','EXPIRED') or D(x['executedQty'])!=0:return False
        elif pair in expected:
            if x.get('status')!=expected.pop(pair) or not D(x['executedQty'])==D(x['origQty'])>0:return False
        else:return False
    return not expected


def rotation_cash(symbol,ids,orders,by_order):
    # Cash returned vs full spend. Leftover base units have zero liquidation credit.
    if not symbol.endswith('USDT') or not confirmed_target(symbol,ids,orders):
        raise ValueError('Ungrouped exits')
    zero=D('0')
    spent=received=inventory=zero
    seen=set()
    for order in sorted(orders,key=lambda x:x['side']!='BUY'):
        if order['status']!='FILLED':continue
        buying=order['side']=='BUY'
        oid=order['orderId']
        qty=value=zero
        fills=by_order[oid]
        if not isinstance(fills,list) or not fills:raise ValueError('Missing fills')
        for f in fills:
            if (f['symbol']!=symbol or f['orderId']!=oid or f['orderListId']!=order['orderListId']
                or f['isBuyer'] is not buying or type(f['id'])!=int or f['id'] in seen):
                raise ValueError('Unmatched fill')
            seen.add(f['id'])
            units,cash,fee=(D(str(f[k])) for k in ('qty','quoteQty','commission'))
            if not all(n.is_finite() for n in (units,cash,fee)) or min(units,cash)<=0 or fee<0:
                raise ValueError('Invalid fill')
            asset=f['commissionAsset']
            if fee and asset not in (symbol[:-4],'USDT'):raise ValueError('Unpriced fee')
            base_fee=fee if asset==symbol[:-4] else zero
            quote_fee=fee-base_fee
            qty+=units
            value+=cash
            if buying:
                spent+=cash+quote_fee
                inventory+=units-base_fee
            else:
                received+=cash-quote_fee
                inventory-=units+base_fee
            if inventory<0:raise ValueError('Sale exceeds inventory')
        if qty!=D(order['executedQty']) or value!=D(order['cummulativeQuoteQty']):
            raise ValueError('Incomplete fills')
    return spent,received


def rotation_guard(keys,active,orders):
    symbol,ids=active
    try:
        if not confirmed_target(symbol,ids,orders):raise ValueError()
        fills={o['orderId']:signed(keys,'myTrades',symbol=symbol,orderId=o['orderId'],limit=1000)
               for o in orders if o['status']=='FILLED'}
        spent,received=rotation_cash(symbol,ids,orders,fills)
        if received<spent*D('1.001'):
            return 'Net nakit artışı %0,10 altında • Yeni alım durdu'
    except Exception:
        return 'Gerçekleşmeler veya komisyon doğrulanamadı • Yeni alım durdu'
    return ''


def status(keys,active,notify=None,*,strict=False,receipt=None):
    s,ids=active
    orders=[signed(keys,'order',symbol=s,orderId=i) for i in ids]
    buy=next(x for x in orders if x['side']=='BUY')
    sells=[x for x in orders if x['side']=='SELL']
    if notify:
        for order in [buy,*sells]:
            if order['status']=='FILLED' and order.get('symbol')==s and order.get('orderId') in ids:
                notify(('fill',order))
    if buy['status']=='EXPIRED' and D(buy['executedQty'])==0:
        if strict and not (len(set(ids))==3 and len(sells)==2
                and {x.get('orderId') for x in orders}==set(ids)
                and all(x.get('symbol')==s and D(x['executedQty'])==0 for x in orders)
                and all(x['status'] in ('EXPIRED','CANCELED') for x in sells)):
            raise ValueError('Çıkış durumu doğrulanamadı. Yeni alım durdu.')
        return 'Boş'
    if buy['status']=='FILLED' and len(sells)==2:
        for x in sells:
            if x['status']=='FILLED':
                if x['type']!='LIMIT_MAKER':return 'Stop'
                if strict and not confirmed_target(s,ids,orders):
                    raise ValueError('Çıkış grubu doğrulanamadı. Yeni alım durdu.')
                if receipt is not None:receipt.extend(orders)
                return 'Hedef'
        if all(x['status'] in ('NEW','PARTIALLY_FILLED') for x in sells):return 'Açık'
    raise ValueError('Çıkış emirlerini hemen kontrol edin')

def cycle_event(out,stage,note,delay=0):
    out.put(('cycle',(stage,note,time.monotonic()+delay if delay else 0)))


def trade(keys,event,out,max_orders=2,amount='7.49',*,quick=False,continuous=False,pause_enabled=True):
    try:
        if max_orders not in (1,2) or lock.exists():raise ValueError('Önceki emri kontrol edin')
        require_entry(pause_enabled=pause_enabled)
        free=check(keys,amount)
        out.put(('trade',f'ETKİN   •   {free:.2f} USDT serbest   •   Sinyal bekleniyor'))
        count=0
        last=None
        sent_close={}  # Session-local high water mark per symbol, including unfilled FOKs.
        while (continuous or count<max_orders) and not event.is_set():
            if continuous and count:
                if lock.exists():raise ValueError('Önceki emir kaydı var. Yeni alım durdu.')
                require_entry(pause_enabled=pause_enabled)
            cycle_event(out,'scan','Güncel pariteler sıralanıyor')
            _,rows=scan()
            passed,reason=market_gate(rows)
            out.put(('trade','Piyasa filtresi • '+reason))
            if not passed:
                cycle_event(out,'filter',reason,60)
                if event.wait(60):return
                continue
            rotate=False
            checked=skipped=0
            waiting='Önceki parite hariç uygun sinyal yok' if last else 'Uygun sinyal yok'
            for row in ranked_signals(rows):
                if event.is_set():return
                if row[5]!='İzle':continue
                if continuous:
                    closed=row[-1][-1][6]
                    if type(closed)!=int or closed<=0:
                        raise ValueError('API • Mum zamanı doğrulanamadı.')
                    if closed<=sent_close.get(row[0],0):
                        skipped+=1
                        continue
                if row[0]==last:continue
                checked+=1
                cycle_event(out,'candidate',row[0]+' • Giriş koşulları denetleniyor')
                active=execute(keys,row,event,amount,universe=rows,quick=quick,pause_enabled=pause_enabled)
                if not active:
                    waiting=f'{checked} aday incelendi • Emir koşulları sağlanmadı'
                    continue
                count+=1
                last=active[0]
                if continuous:sent_close[last]=closed
                cycle_event(out,'sent',last+' • Emir sonucu bekleniyor')
                out.put(('trade',last+' gönderildi • Çıkışlar doğrulanıyor'))
                while True:
                    time.sleep(3)
                    receipt=[]
                    state=status(keys,active,out.put,strict=continuous,receipt=receipt)
                    if state!='Açık':break
                    out.put(('trade',last+' • İki satış emri açık • Yeni alım beklemede'))
                    follow=continuous or count<max_orders
                    cycle_event(out,'open',last+(' • Hedef sonrası net tutar kontrol edilecek' if follow else ' • Son alım, satıştan sonra oturum bitecek'),15 if quick else 45)
                    time.sleep(12 if quick else 42)
                with transition:
                    log(last+' '+state)
                    lock.unlink()
                cycle_event(out,state,last+' • '+state)
                out.put(('trade',last+' • '+state))
                if state=='Boş' and continuous:
                    count-=1
                    waiting='Alım dolmadı'
                    out.put(('trade','Alım dolmadı • 60 saniye sonra yeniden taranacak'))
                    break
                if state!='Hedef' or (not continuous and count>=max_orders):return
                if event.is_set():return
                cycle_event(out,'settle',last+' • Gerçekleşen ücretler denetleniyor')
                blocked=rotation_guard(keys,active,receipt)
                if blocked:
                    cycle_event(out,'blocked',blocked)
                    out.put(('trade',blocked))
                    return
                waiting='Hedef tamamlandı'
                rotate=continuous or quick
                break
            if rotate:
                out.put(('trade',f'{count}. hedef doldu • Diğer pariteler yeniden taranıyor'))
                continue
            if skipped:
                waiting=(waiting+' • ' if checked else '')+f'{skipped} eski sinyal atlandı'
            cycle_event(out,'wait',waiting,60)
            if event.wait(60):return
    except Exception as e:
        msg=str(e) if type(e)==ValueError and str(e).startswith(('API •','Binance hata','Spot işlem','Önceki','Çıkış','Bağlantı')) else 'Bağlantı veya emir hatası'
        out.put(('error',msg))
    finally:out.put(('done',''))
def read_pair(values):
    import re
    pair=[]
    for name,raw in zip(('API Key','Secret Key'),values):
        value=re.sub(r'[\u200b-\u200f\u2060\ufeff]', '',raw).strip()
        value=re.sub(r'^'+name.replace(' ',r'\s*')+r'\s*[:=]\s*','',value,flags=re.I)
        if len(value)>1 and value[0]==value[-1] and value[0] in ('"',"'"):
            value=value[1:-1].strip()
        if not value:raise ValueError(name+' boş.')
        if '*' in value or '•' in value:
            raise ValueError(name+' maskeli kopyalanmış. Orijinal değeri kullanın.')
        if len(''.join(value.split()))==64:
            value=''.join(value.split())
        if any(c.isspace() for c in value):
            raise ValueError(name+' içinde boşluk veya satır sonu var.')
        if not value.isascii() or not value.isalnum():
            raise ValueError(name+' içinde beklenmeyen karakter var. Etiketsiz kopyalayın.')
        if len(value)<32:raise ValueError(name+' eksik görünüyor. Tamamını kopyalayın.')
        if len(value)>64 and len(value)%64==0 and value==value[:64]*(len(value)//64):
            raise ValueError(name+' birden fazla kez yapıştırılmış.')
        pair.append(value)
    if pair[0]==pair[1]:raise ValueError('İki alan aynı. API Key ve Secret Key farklı olmalı.')
    return tuple(pair)

vault=folder/'binance.dpapi'
def protect(data, *, decrypt=False):
    import ctypes as c
    class Blob(c.Structure):
        _fields_=[('size',c.c_uint32),('ptr',c.c_void_p)]
    crypt=c.WinDLL('crypt32',use_last_error=True)
    free=c.WinDLL('kernel32').LocalFree
    free.argtypes=[c.c_void_p]
    free.restype=c.c_void_p
    fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes=[c.POINTER(Blob),c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p,c.c_uint32,c.POINTER(Blob)]
    fn.restype=c.c_int
    buf=c.create_string_buffer(data)
    src=Blob(len(data),c.addressof(buf))
    dest=Blob()
    try:
        if not fn(c.byref(src),None,None,None,None,1,c.byref(dest)):
            raise c.WinError(c.get_last_error())
        return c.string_at(dest.ptr,dest.size)
    finally:
        c.memset(c.addressof(buf),0,len(buf))
        if dest.ptr:
            c.memset(dest.ptr,0,dest.size)
            free(dest.ptr)

def load_keys(path):
    data=json.loads(protect(path.read_bytes(),decrypt=True))
    if not isinstance(data,list) or len(data)!=2 or not all(isinstance(x,str) for x in data):
        raise ValueError('Kayıt okunamadı')
    return read_pair(data)

def store_keys(path,keys):
    temp=path.with_name(uuid.uuid4().hex+'.tmp')
    try:
        temp.write_bytes(protect(json.dumps(keys).encode()))
        if load_keys(temp)!=tuple(keys):raise ValueError('Kayıt doğrulanamadı')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)

def legacy():
    try:
        raw=subprocess.check_output([os.path.join(os.environ['SystemRoot'],'System32','tasklist.exe'),'/FO','CSV','/NH','/FI','IMAGENAME eq AksoyRadar*'],timeout=5,creationflags=subprocess.CREATE_NO_WINDOW)
        return any(b'"AksoyRadar'+v+b'.exe"' in raw for v in [b'',b'-1.1',b'-1.2',b'-1.3',b'-1.4',b'-1.5'])
    except Exception:return True

"""CODEGA RADAR - BOT • salt okunur Spot hareket ekranı."""
import json, os, queue, subprocess, threading, time, urllib.parse
from collections import deque



class Limit(Exception): pass
def public(path, **args):
    url='https://api.binance.com/api/v3/'+path
    if args:url+='?'+urllib.parse.urlencode(args)
    result=subprocess.run([os.path.join(os.environ['SystemRoot'],'System32','curl.exe'),'-q','-sS','--compressed','--max-time','12','-w','\n%{http_code}',url],capture_output=True,timeout=17,creationflags=subprocess.CREATE_NO_WINDOW)
    body,_,code=result.stdout.rpartition(b'\n')
    if code in (b'418',b'429'):raise Limit()
    if code!=b'200':raise ValueError()
    return json.loads(body)

from universe import Universe

class Pulse:
    def __init__(self):
        self.snap=deque(maxlen=7)
        self.pairs={}
        self.updated=0
        self.lab_quotes={}
        self.universe=Universe()
    def fetch(self):
        if time.time()-self.updated>900:
            data=public('exchangeInfo',permissions='SPOT',symbolStatus='TRADING',showPermissionSets='false')
            pairs={x['symbol']:x['quoteAsset'] for x in data['symbols'] if x.get('isSpotTradingAllowed') and x.get('status')=='TRADING'}
            if not pairs:raise ValueError()
            self.universe.bases={x['symbol']:x['baseAsset'] for x in data['symbols'] if x['symbol'] in pairs}
            self.pairs=pairs
            self.updated=time.time()
        ticks=public('ticker/24hr')
        prices={t['symbol']:float(t['priceChangePercent']) for t in ticks}
        rows=[(*x,prices[x[0]]) for x in self.measure(ticks,time.time())]
        measure_speed(rows)
        try:
            self.universe.refresh(self.pairs,rows,{s:t[0] for s,t in self.snap[-1].items()},time.time())
        except Exception:
            self.universe.updated=0
        return rows
    def measure(self,ticks,now):
        fresh={}
        quotes={}
        rows=[]
        for x in ticks:
            s=x['symbol']
            if s not in self.pairs:continue
            t=x['closeTime']/1000
            p=float(x['lastPrice'])
            if abs(now-t)>60 or p<=0:continue
            n=int(x['lastId'])
            if n<0:continue
            fresh[s]=(t,n,p)
            ask,bid=float(x['askPrice']),float(x['bidPrice'])
            spread=100*(ask/bid-1) if ask>=bid>0 else None
            if spread is not None:quotes[s]=(int(x['closeTime']),bid,ask)
            history=[h[s] for h in self.snap if s in h and 10<=t-h[s][0]<=85 and h[s][1]<=n]
            rate=ratio=change=seconds=None
            flag='Ölçülüyor'
            if history:
                t0,n0,p0=min(history,key=lambda a:abs(t-a[0]-60))
                seconds=t-t0
                rate=(n-n0)*60/seconds
                change=100*(p/p0-1)
                avg=int(x['count'])/1440
                ratio=rate/avg if avg else None
                flag='Normal' if seconds>=40 else 'İlk ölçüm'
                if seconds>=40 and n-n0>=30 and ratio is not None and ratio>=3:
                    flag='Yukarı' if change>=0.3 else 'Aşağı' if change<=-0.3 else 'Yoğun'
            rows.append((s,self.pairs[s],flag,p,change,rate,ratio,spread,seconds,int(x['count'])))
        if not rows:raise ValueError()
        self.lab_quotes=quotes
        self.snap.append(fresh)
        return rows

