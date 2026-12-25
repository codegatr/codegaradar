"""Read-only valuation of nonzero Spot balances, without a local balance cache."""
from decimal import Decimal as D
import time
import core as C

def positive(n):
    value=D(str(n))
    if not value.is_finite() or value<0:raise ValueError()
    return value

def portfolio(balances,markets):
    prices={}
    listed=set()
    for m in markets:
        listed.update((m.base,m.quote))
        if not m.tick:continue
        price=positive(m.tick[3])
        if price:
            prices[m.base,m.quote]=price
            prices[m.quote,m.base]=1/price
    rows=[]
    for b in balances:
        name=b['asset']
        free,locked=positive(b['free']),positive(b['locked'])
        if not free+locked:continue
        auxiliary=name.startswith('LD') and name not in listed
        price=D(1) if name=='USDT' else prices.get((name,'USDT'))
        route='USDT' if price else 'Fiyat yok'
        if not price:
            for bridge in ('BTC','USDC','TRY','BNB','ETH','EUR'):
                if (name,bridge) in prices and (bridge,'USDT') in prices:
                    price=prices[name,bridge]*prices[bridge,'USDT']
                    route=bridge+' üzerinden'
                    break
        if auxiliary:price=None;route='LD • ayrı'
        rows.append(dict(asset=name,free=free,locked=locked,total=free+locked,price=price,
                         value=(free+locked)*price if price else None,route=route,aux=auxiliary))
    rows.sort(key=lambda r:(r['value'] is None,-(r['value'] or 0),r['asset']))
    return rows

def read():
    data=C.signed(C.load_keys(C.vault),'account',omitZeroBalances='true')
    return time.time(),data['balances']

def summary(rows):
    covered=[r for r in rows if r['value'] is not None]
    free=sum((r['price']*r['free'] for r in covered),D(0))
    locked=sum((r['price']*r['locked'] for r in covered),D(0))
    cash=next((r['free'] for r in rows if r['asset']=='USDT'),D(0))
    return (free+locked,free,locked,cash) if covered or not rows else (None,None,None,cash)
