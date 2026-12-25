"""Paper-only opportunity comparison. No client, credentials or order interface."""
import json
from math import isfinite

START=30.
FEE=.001
SLIP=.0005
DAY=86400000
MODES=(('Tek • 7',1,7.,False),('Çift • 7',2,7.,False),
       ('Tek • 14',1,14.,False),('Çift • dinamik',2,7.,True),
       ('Emir beklerken',1,7.,False))


def account():
    return dict(pos={},net=0.,closed=0,wins=0,peak=START,dd=0.,stops=[],secondary=0.,
                secondary_count=0,secondary_wins=0,fees=0.,peak_slots=0)


def proceeds(p,bid):
    return p['units']*bid*(1-SLIP)*(1-FEE)-p['cost']


def snapshot(a,now):
    positions=list(a['pos'].values())
    fresh=all(0<=now-p['time']<=60000 for p in positions)
    mark=sum(proceeds(p,p['bid']) for p in positions) if fresh else None
    cash=START+a['net']-sum(p['cost'] for p in positions)
    return dict(cash=cash,mark=mark,total=None if mark is None else a['net']+mark)


def valid(q,now):
    return q and 0<=now-q[0]<=30000 and 0<q[1]<=q[2] and isfinite(q[2])


class Opportunities:
    def __init__(self,path=None):
        self.path=path
        self.books=[account() for _ in MODES]
        self.events=[]
        self.pending=[]
        self.waiting=None
        self.cool={}
        self.started=self.last=self.seen=self.saved=0
        self.error=''
        if path and path.exists():
            try:
                data=json.loads(path.read_text('utf8'))
                assert_valid(data)
                self.books=data['books']
                self.events=data['events']
                self.cool=data['cool']
                self.started=data['started']
                self.last=data['last']
                self.seen=data['seen']
            except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError):
                self.error='Fırsat kaydı okunamadı. Dosya korunuyor.'
                self.path=None

    def save(self):
        if not self.path:return
        try:
            tmp=self.path.with_suffix('.tmp')
            state=dict(version=1,books=self.books,events=self.events,cool=self.cool,
                       started=self.started,last=self.last,seen=self.seen)
            tmp.write_text(json.dumps(state,allow_nan=False),'utf8')
            tmp.replace(self.path)
            self.saved=self.last
            self.error=''
        except (OSError,ValueError):self.error='Fırsat kaydı yazılamadı.'

    def record(self,i,ts,s,action,p,price,net=None):
        self.events.insert(0,[ts,MODES[i][0],s,action,p['second'],price,p['move'],p['speed'],net])
        del self.events[250:]

    def enter(self,i,a,signals,quotes,now):
        _,capacity,size,_=MODES[i]
        a['stops']=[t for t in a['stops'] if t>now-DAY]
        if len(a['stops'])>=2:return
        for s,stamp,ref,move,speed in signals:
            if len(a['pos'])>=capacity or snapshot(a,now)['cash']<size*(1+FEE):break
            q=quotes.get(s)
            if s in a['pos'] or not valid(q,now) or not stamp<q[0]<=stamp+90000:continue
            ts,bid,ask=q
            if ask>bid*1.0015 or abs(ask/ref-1)>.003:continue
            entry=ask*(1+SLIP)
            p=dict(time=ts,bid=bid,entry=entry,cost=size*(1+FEE),units=size/entry,
                   second=bool(a['pos']),peak=bid,down=0,move=move,speed=speed)
            a['pos'][s]=p
            a['fees']+=size*FEE
            a['peak_slots']=max(a['peak_slots'],len(a['pos']))
            self.record(i,ts,s,'Alım',p,entry)

    def exit(self,i,a,s,ts,bid,low,high,opening=None):
        p=a['pos'][s]
        if ts<=p['time']:return
        if not 0<low<=bid<=high or not isfinite(high):return
        dynamic=MODES[i][3]
        stop=p['entry']*.98
        target=p['cost']*1.001/(p['units']*(1-FEE)*(1-SLIP)*.997)
        previous=p['peak']
        armed=dynamic and previous>=target
        if armed:stop=max(stop,previous*.996)
        p['down']=p['down']+1 if bid<p['bid'] else 0
        p.update(time=ts,bid=bid,peak=max(previous,high))
        if low<=stop:
            reason='İz stop' if armed else 'Stop'
            raw=min(stop,opening if opening is not None else bid)
        elif not dynamic and high>=target:
            reason='Hedef'
            raw=target
        elif armed and p['down']>=2:
            reason='İvme zayıf'
            raw=bid
        else:return
        net=proceeds(p,raw)
        a['net']+=net
        a['closed']+=1
        a['wins']+=int(net>0)
        a['fees']+=raw*(1-SLIP)*p['units']*FEE
        if net<0:a['stops'].append(ts)
        if p['second']:
            a['secondary']+=net
            a['secondary_count']+=1
            a['secondary_wins']+=int(net>0)
        del a['pos'][s]
        self.record(i,ts,s,reason,p,raw*(1-SLIP),net)

    @staticmethod
    def mark(a,now):
        net=snapshot(a,now)['total']
        if net is None:return
        a['peak']=max(a['peak'],START+net)
        a['dd']=max(a['dd'],100*(1-(START+net)/a['peak']))

    def pulse(self,rows,quotes,now,waiting=None):
        if not rows or not quotes or now<=self.last:return
        if not self.started:self.started=now
        self.last=now
        before=sum(a['closed']+len(a['pos']) for a in self.books),sum(a['closed'] for a in self.books)
        for i,a in enumerate(self.books):
            for s in list(a['pos']):
                q=quotes.get(s)
                if valid(q,now):self.exit(i,a,s,q[0],q[1],q[1],q[1])
            if i==4:
                # Only paired observations made while a different local sell is confirmed.
                if waiting and waiting==self.waiting:
                    self.enter(i,a,[x for x in self.pending if x[0]!=waiting],quotes,now)
            else:self.enter(i,a,self.pending,quotes,now)
            self.mark(a,now)
        self.waiting=waiting
        self.cool={s:t for s,t in self.cool.items() if t>now}
        self.pending=[]
        for r in rows:
            s,quote,flag,price,move,rate,speed,spread,seconds=r[:9]
            if quote!='USDT' or flag!='Yukarı' or s in self.cool:continue
            if not seconds or not rate or not 40<=seconds<=85 or rate*seconds/60<30-1e-8:continue
            if not valid(quotes.get(s),now) or not (0<price and isfinite(price) and .3<=move<float('inf') and 3<=speed<float('inf') and 0<=spread<=.15):continue
            self.pending.append((s,now,price,move,speed))
            self.cool[s]=now+300000
        self.pending.sort(key=lambda x:(-x[4],-x[3],x[0]))
        self.seen+=len(self.pending)
        after=sum(a['closed']+len(a['pos']) for a in self.books),sum(a['closed'] for a in self.books)
        if before!=after or self.pending or now-self.saved>=60000:self.save()


def assert_valid(data):
    if data['version']!=1 or len(data['books'])!=len(MODES):raise ValueError()
    for key in ('last','started','seen'):
        if not isinstance(data[key],int) or data[key]<0:raise ValueError()
    if not isinstance(data['cool'],dict) or any(not isinstance(v,int) for v in data['cool'].values()):raise ValueError()
    if not isinstance(data['events'],list) or any(len(e)!=9 for e in data['events']):raise ValueError()
    for a,(_,slots,_,_) in zip(data['books'],MODES):
        if not account().keys()<=a.keys() or len(a['pos'])>slots:raise ValueError()
        for k,v in account().items():
            if isinstance(v,(int,float)) and not isfinite(a[k]):raise ValueError()
        if not isinstance(a['stops'],list) or not all(isinstance(t,int) for t in a['stops']):raise ValueError()
        for p in a['pos'].values():
            if not all(isfinite(p[k]) and p[k]>0 for k in ('time','entry','units','bid','cost','peak','speed','move')):raise ValueError()
            if not isinstance(p['second'],bool) or not isinstance(p['down'],int):raise ValueError()
        if snapshot(a,data['last'])['cash']<0:raise ValueError()
