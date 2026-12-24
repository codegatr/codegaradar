"""Read-only rolling 24-hour report for locally recorded Spot order groups."""
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
import json
import core as C

DAY=86400000
TZ=timezone(timedelta(hours=3))

def stamp(ms):
    return datetime.fromtimestamp(ms/1000,TZ).strftime('%d.%m.%Y  %H:%M:%S')

def groups(lines,start):
    indexed={}
    missing=False
    pending=False
    for line in lines:
        fields=line.split(maxsplit=3)
        if len(fields)<3:continue
        symbol=fields[2]
        if symbol=='Gönderim':
            missing |= pending
            pending=True
        elif symbol.endswith('USDT') and len(fields)==4:
            if fields[3].startswith('['):
                ids=tuple(sorted(set(json.loads(fields[3]))))
                if len(ids)!=3:raise ValueError()
                indexed[symbol,ids]=None
                pending=False
            elif fields[3].split()[0] in ('Stop','Hedef','Boş'):
                for key in reversed(indexed):
                    if key[0]==symbol:
                        indexed[key]=int(datetime.strptime(line[:19],'%Y-%m-%d %H:%M:%S').timestamp()*1000)
                        break
    return [key for key,end in indexed.items() if end is None or end>=start-60000],missing or pending

def calculate(symbol,trades,end,price,active,start=None):
    if start is None:start=end-DAY
    qty=cost=fees=realized=sold=spent=received=D(0)
    latest=None
    realized_events=[]
    for t in sorted(trades,key=lambda r:(r['time'],r['id'])):
        if t['time']>end:continue
        inside=t['time']>start
        units,value,fee=map(D,(t['qty'],t['quoteQty'],t['commission']))
        asset=t['commissionAsset']
        if fee and asset not in (symbol[:-4],'USDT'):
            raise ValueError('Komisyon para birimi desteklenmiyor')
        base=fee if asset==symbol[:-4] else D(0)
        quote=fee-base
        if inside:
            latest=t['time']
            fees+=quote+base*D(t['price'])
        if t['isBuyer']:
            qty+=units-base
            cost+=value+quote
            if inside:spent+=value+quote
        else:
            if units+base>qty or not qty:raise ValueError('Eksik maliyet')
            matched=cost*(units+base)/qty
            qty-=units+base
            cost-=matched
            if inside:
                sold+=units
                received+=value-quote
                realized+=value-quote-matched
                realized_events.append((t["time"],value-quote-matched))
    if latest is None and not active:return None
    mark=qty*price-cost if active and price is not None else None
    return dict(symbol=symbol,time=latest,events=realized_events,spent=spent,received=received,fees=fees,
                sold=sold,net=realized,qty=qty,active=active,mark=mark,price=price)

def match_exit(item,orders,available):
    # OCO legs share one quantity. Never add both exit orders.
    sizes=[D(o['origQty'])-D(o['executedQty']) for o in orders if o['side']=='SELL']
    if not sizes or not item['qty'] or available is None or min(sizes)<=0 or min(sizes)!=max(sizes) or available<max(sizes) or item['qty']<max(sizes):
        item['mark']=None
        return False
    item['covered']=max(sizes)
    if item['mark'] is not None:item['mark']*=item['covered']/item['qty']
    return True

def window_start(end,days):
    if days not in (1,7,30,None):raise ValueError('Geçersiz dönem')
    return max(0,end-days*DAY) if days else 0

def report(session=None,*,days=1):
    end=C.get('time')['serverTime']
    journal=C.folder/'islemler.txt'
    lines=journal.read_text(encoding='utf8').splitlines() if journal.exists() else []
    start=window_start(end,days)
    entries,missing=groups(lines,min(start,session) if session is not None else start)
    warnings=['Emir kimliği eksik bir kayıt var.'] if missing else []
    rows=[]
    session_rows=[]
    def result():
        daily=(end,sorted(rows,key=lambda r:r['time'] or 0,reverse=True),warnings)
        return daily if session is None else (daily,(end,session_rows,warnings))
    if not entries:return result()
    keys=C.load_keys(C.vault)
    opened=C.signed(keys,'openOrders')
    balances={}
    if opened:
        try:
            account=C.signed(keys,'account')
            balances={b['asset']:D(b['free'])+D(b['locked']) for b in account['balances']}
        except Exception:pass
    active={(r['symbol'],r['orderId']) for r in opened}
    try:prices={r['symbol']:D(r['price']) for r in C.get('ticker/price')}
    except Exception:prices={}
    bysymbol=defaultdict(list)
    for symbol,ids in entries:bysymbol[symbol].append(ids)
    for symbol,orders in bysymbol.items():
        try:
            fills=C.signed(keys,'myTrades',symbol=symbol,limit=1000)
            if len(fills)==1000:raise ValueError('Geçmiş sınırı')
        except Exception:
            warnings.append(symbol+' için işlem geçmişi eksik.')
            continue
        for ids in orders:
            selected=[t for t in fills if t['orderId'] in ids]
            isopen=any((symbol,i) in active for i in ids)
            if not selected:
                try:
                    records=[C.signed(keys,'order',symbol=symbol,orderId=i) for i in ids]
                    if not isopen and all(D(r['executedQty'])==0 for r in records):continue
                except Exception:pass
                warnings.append(symbol+' gerçekleşmeleri doğrulanamadı.')
                continue
            try:
                item=calculate(symbol,selected,end,prices.get(symbol),isopen,start)
                if session is not None:
                    period=calculate(symbol,selected,end,prices.get(symbol),isopen,session)
                    if period:session_rows.append(period)
                if item:
                    rows.append(item)
                    if isopen:
                        legs=[o for o in opened if o['symbol']==symbol and o['orderId'] in ids]
                        if not match_exit(item,legs,balances.get(symbol[:-4])):
                            warnings.append(symbol+' açık miktarı doğrulanamadı.')
                        else:
                            if session is not None:
                                period.update(covered=item['covered'],mark=item['mark'])
                            if item['mark'] is None:warnings.append(symbol+' için son fiyat yok.')
            except Exception:
                warnings.append(symbol+' maliyet veya komisyon bilgisi eksik.')
    return result()


def totals(data,quotes=None):
    if not data or data[2]:return None
    closed=opened=D(0)
    for r in data[1]:
        closed+=r['net']
        if r['active']:
            if r['mark'] is None or 'covered' not in r:return None
            price=r['price'] if quotes is None else quotes.get(r['symbol'])
            if price is None or price<=0:return None
            opened+=r['mark']+(price-r['price'])*r['covered']
    return closed,opened,closed+opened


def realized_path(rows):
    points=[D(0)]
    for _,net in sorted((event for r in rows for event in r['events']),key=lambda x:x[0]):
        points.append(points[-1]+net)
    return points
