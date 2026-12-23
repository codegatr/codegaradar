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
