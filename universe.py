"""Public Spot watchlist only. Never used to place orders."""
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True)
class Pair:
    symbol:str
    base:str
    quote:str
    tick:tuple|None=None
    five:float|None=None
    fifteen:float|None=None
    @property
    def fast(self):
        return self.tick is not None and self.tick[2] in ('Yukarı','Aşağı','Yoğun')

class Universe:
    def __init__(self):
        self.samples={}
        self.bases={}
        self.snapshot=()
        self.updated=0

    def refresh(self,pairs,rows,times,now):
        ticks={r[0]:r for r in rows}
        output=[]
        for s,q in pairs.items():
            base=self.bases.get(s,s[:-len(q)])
            t=ticks.get(s)
            moves=[None,None]
            if t:
                stamp=times[s]
                hist=self.samples.setdefault(s,deque(maxlen=80))
                if not hist or stamp>hist[-1][0]:
                    hist.append((stamp,t[3]))
                for i,span in enumerate((300,900)):
                    if not hist or stamp-hist[0][0]<span-30:continue
                    sample=min(hist,key=lambda z:abs(stamp-z[0]-span))
                    if abs(stamp-sample[0]-span)<=30:
                        moves[i]=100*(t[3]/sample[1]-1)
            output.append(Pair(s,base,q,t,*moves))
        self.samples={s:v for s,v in self.samples.items() if s in pairs}
        self.snapshot=tuple(output)
        self.updated=now

def select(pairs,query='',quote='',group=0,sort=0,unique=False,stars=()):
    query=query.strip().casefold()
    chosen=[]
    for p in pairs:
        if quote and p.quote!=quote:continue
        if query and query not in p.symbol.casefold():continue
        r=p.tick
        if group==1 and not p.fast:continue
        if group==2 and not (r and r[10]>0):continue
        if group==3 and not (r and r[10]<0):continue
        if group==4 and p.symbol not in stars:continue
        if group==5 and r:continue
        if group==6 and not (r and r[7] is not None and r[7]<=.15):continue
        chosen.append(p)
    def key(p):
        r=p.tick
        if not r:return (2,0,0,p.symbol)
        speed=r[6] if (r[8] or 0)>=40 and (r[5] or 0)*r[8]/60>=30 else None
        val=(speed,r[5],p.five,p.fifteen,r[10],-r[10],r[9],-r[7] if r[7]!=None else None)[sort]
        return (int(val is None),-(val or 0),-r[9],p.symbol)
    chosen.sort(key=key)
    if unique:
        bybase={}
        for p in chosen:bybase.setdefault(p.base,p)
        return list(bybase.values())
    return chosen
