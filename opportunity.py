"""Paper-only opportunity comparison. No client, credentials or order interface."""
import json
from math import isfinite, isclose

START=30.
FEE=.001
SLIP=.0005
DAY=86400000
ROTATE=5
HOLD=7200000
NET_FLOOR=.001
MODES=(('Tek • 7',1,7.,False),('Çift • 7',2,7.,False),
       ('Tek • 14',1,14.,False),('Çift • dinamik',2,7.,True),
       ('Emir beklerken',1,7.,False),('Süre • 2 sa',1,7.,False))


def account():
    return dict(pos={},net=0.,closed=0,wins=0,peak=START,dd=0.,stops=[],secondary=0.,
                secondary_count=0,secondary_wins=0,fees=0.,peak_slots=0,
                gross=0.,spread_cost=0.,slippage=0.,closed_fees=0.,giveback=0.,
                missed=0.,avoided=0.,matched=0,slow=0,timed=0,timed_net=0.,rest={})


def proceeds(p,bid):
    return p['units']*bid*(1-p['slip'])*(1-FEE)-p['cost']


def snapshot(a,now):
    positions=list(a['pos'].values())
    fresh=all(0<=now-p['time']<=60000 for p in positions)
    mark=sum(proceeds(p,p['bid']) for p in positions) if fresh else None
    cash=START+a['net']-sum(p['cost'] for p in positions)
    return dict(cash=cash,mark=mark,total=None if mark is None else a['net']+mark)


def valid(q,now):
    return (isinstance(q,(list,tuple)) and len(q)==3 and isinstance(q[0],int)
            and 0<=now-q[0]<=30000 and all(isinstance(x,(int,float)) and isfinite(x)
            for x in q[1:]) and 0<q[1]<=q[2])


def stale(a,quotes,now):
    return any(not valid(quotes.get(s),now) or quotes[s][0]<p['time']
               for s,p in a['pos'].items())


def blocked(a,s,now):
    # Only count signals that could have used an additional slot.
    return (len(a['pos'])==1 and s not in a['pos']
            and sum(t>now-DAY for t in a['stops'])<2
            and snapshot(a,now)['cash']>=MODES[0][2]*(1+FEE))


class Opportunities:
    def __init__(self,path=None,*,slip=SLIP):
        if not 0<=slip<.1 or (path and slip!=SLIP):raise ValueError('Invalid paper costs')
        self.slip=slip
        self.path=path
        self.books=[account() for _ in MODES]
        self.events=[]
        self.pending=[]
        self.waiting=None
        self.cool={}
        self.started=self.last=self.seen=self.saved=0
        self.error=''
        self.paused=set()
        if path and path.exists():
            try:
                data=json.loads(path.read_text('utf8'))
                if data.get('version')==2 and len(data['books'])==ROTATE:
                    for old in data['books']:
                        old.update(timed=0,timed_net=0.,rest={})
                    data['books'].append(account())
                    data['version']=3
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
            state=dict(version=3,books=self.books,events=self.events,cool=self.cool,
                       started=self.started,last=self.last,seen=self.seen)
            tmp.write_text(json.dumps(state,allow_nan=False),'utf8')
            tmp.replace(self.path)
            self.saved=self.last
            self.error=''
        except (OSError,ValueError):self.error='Fırsat kaydı yazılamadı.'

    def record(self,i,ts,s,action,p,price,net=None):
        self.events.insert(0,[ts,MODES[i][0],s,action,p['second'],price,p['move'],p['speed'],net])
        del self.events[250:]

    def enter(self,i,a,signals,quotes,now,*,max_age=90000):
        _,capacity,size,_=MODES[i]
        a['stops']=[t for t in a['stops'] if t>now-DAY]
        if len(a['stops'])>=2:return
        if i==ROTATE:
            a['rest']={s:t for s,t in a['rest'].items() if t>now}
        for s,stamp,ref,move,speed in signals:
            if len(a['pos'])>=capacity or snapshot(a,now)['cash']<size*(1+FEE):break
            q=quotes.get(s)
            if s in a['rest'] or s in a['pos'] or not valid(q,now) or not stamp<q[0]<=stamp+max_age:continue
            ts,bid,ask=q
            if ask>bid*1.0015 or abs(ask/ref-1)>.003:continue
            entry=ask*(1+self.slip)
            p=dict(opened=ts,time=ts,bid=bid,entry=entry,ask=ask,mid=(ask+bid)/2,slip=self.slip,
                   blocked=i==1 and 0 not in self.paused and blocked(self.books[0],s,now),cost=size*(1+FEE),units=size/entry,
                   second=bool(a['pos']),peak=bid,down=0,move=move,speed=speed)
            a['pos'][s]=p
            a['fees']+=size*FEE
            a['peak_slots']=max(a['peak_slots'],len(a['pos']))
            self.record(i,ts,s,'Alım',p,entry)

    def exit(self,i,a,s,ts,bid,low,high,opening=None,half_spread=0.,*,open_time=None):
        p=a['pos'][s]
        if ts<=p['time']:return
        if not 0<low<=bid<=high or not isfinite(high) or not 0<=half_spread<1:return
        if opening is not None and not low<=opening<=high:return
        dynamic=MODES[i][3]
        stop=p['entry']*.98
        target=p['cost']*1.001/(p['units']*(1-FEE)*(1-p['slip'])*.997)
        previous=p['peak']
        armed=dynamic and previous>=target
        if armed:stop=max(stop,previous*.996)
        p['down']=p['down']+1 if bid<p['bid'] else 0
        p.update(time=ts,bid=bid,peak=max(previous,high))
        # An opening print is ordered before the unknown intra-bar path.
        # A historical open occurs before the candle low. Never use its future close.
        decision=ts if opening is None else open_time
        quote=bid if opening is None else opening
        if opening is not None and not dynamic and opening>=target:
            reason='Hedef'
            raw=target
        elif (i==ROTATE and decision is not None and p['opened']+HOLD<=decision<=ts and quote<target
              and proceeds(p,quote)>=p['cost']*NET_FLOOR):
            reason='Süre • net'
            raw=quote
        elif dynamic and opening is not None and p.pop('exit_next',False):
            reason='İvme zayıf'
            raw=opening
            if open_time is not None:ts=open_time
        elif low<=stop:
            reason='İz stop' if armed else 'Stop'
            raw=min(stop,opening if opening is not None else bid)
        elif not dynamic and high>=target:
            reason='Hedef'
            raw=target
        elif armed and p['down']>=2:
            if opening is not None:
                # This signal is only available after the candle has closed.
                p['exit_next']=True
                return
            reason='İvme zayıf'
            raw=bid
        else:return
        net=proceeds(p,raw)
        if reason=='Süre • net':
            a['timed']+=1
            a['timed_net']+=net
            a['rest'][s]=decision+300000
        a['net']+=net
        a['closed']+=1
        a['wins']+=int(net>0)
        units=p['units']
        sale_fee=raw*(1-p['slip'])*units*FEE
        a['fees']+=sale_fee
        a['closed_fees']+=sale_fee+p['cost']*FEE/(1+FEE)
        mid=raw/(1-half_spread)
        a['gross']+=(mid-p['mid'])*units
        a['spread_cost']+=(mid-raw+p['ask']-p['mid'])*units
        a['slippage']+=(p['ask']+raw)*p['slip']*units
        # Do not credit a bar high that may have occurred AFTER a stop.
        a['giveback']+=max(0.,proceeds(p,previous)-max(0.,net))
        a['slow']+=int(reason=='İvme zayıf')
        if p['blocked']:
            a['matched']+=1
            a['missed']+=max(0.,net)
            a['avoided']+=max(0.,-net)
        if net<0:a['stops'].append(ts)
        if p['second']:
            a['secondary']+=net
            a['secondary_count']+=1
            a['secondary_wins']+=int(net>0)
        del a['pos'][s]
        self.record(i,decision if reason=='Süre • net' else ts,s,reason,p,raw*(1-p['slip']),net)

    @staticmethod
    def mark(a,now):
        net=snapshot(a,now)['total']
        if net is None:return
        a['peak']=max(a['peak'],START+net)
        a['dd']=max(a['dd'],100*(1-(START+net)/a['peak']))

    def pulse(self,rows,quotes,now,waiting=None):
        if now<=self.last:return
        if not quotes:
            self.pending=[]
            self.waiting=None
            self.paused={i for i,a in enumerate(self.books) if a['pos']}
            return
        if now-self.last>90000:
            self.pending=[]
            self.waiting=None
        if not self.started:self.started=now
        self.last=now
        before=sum(a['closed']+len(a['pos']) for a in self.books),sum(a['closed'] for a in self.books)
        self.paused={i for i,a in enumerate(self.books) if stale(a,quotes,now)}
        for i,a in enumerate(self.books):
            if i in self.paused:continue
            # Reserve slots before any exits from the same batch become known.
            if i!=4:
                self.enter(i,a,self.pending,quotes,now)
            elif waiting and waiting==self.waiting:
                self.enter(i,a,[x for x in self.pending if x[0]!=waiting],quotes,now)
        for i,a in enumerate(self.books):
            for s in list(a['pos']):
                q=quotes.get(s)
                if valid(q,now):
                    if q[0]-a['pos'][s]['time']>90000:
                        a['pos'][s]['down']=0
                        a['pos'][s]['bid']=q[1]
                    self.exit(i,a,s,q[0],q[1],q[1],q[1],half_spread=(q[2]-q[1])/(q[2]+q[1]))
            self.mark(a,now)
        self.waiting=waiting
        self.cool={s:t for s,t in self.cool.items() if t>now}
        self.pending=[]
        for r in rows or ():
            if len(r)<9:continue
            s,quote,flag,price,move,rate,speed,spread,seconds=r[:9]
            if quote!='USDT' or flag!='Yukarı' or s in self.cool:continue
            if not all(isinstance(x,(int,float)) and isfinite(x) for x in (seconds,rate,price,move,speed,spread)) or not rate or not 40<=seconds<=85 or rate*seconds/60<30-1e-8:continue
            if not valid(quotes.get(s),now) or not (0<price and isfinite(price) and .3<=move<float('inf') and 3<=speed<float('inf') and 0<=spread<=.15):continue
            self.pending.append((s,now,price,move,speed))
            self.cool[s]=now+300000
        self.pending.sort(key=lambda x:(-x[4],-x[3],x[0]))
        self.seen+=len(self.pending)
        after=sum(a['closed']+len(a['pos']) for a in self.books),sum(a['closed'] for a in self.books)
        if before!=after or self.pending or now-self.saved>=60000:self.save()


def assert_valid(data):
    if data['version']!=3 or len(data['books'])!=len(MODES):raise ValueError()
    for key in ('last','started','seen'):
        if not isinstance(data[key],int) or data[key]<0:raise ValueError()
    if not isinstance(data['cool'],dict) or any(not isinstance(v,int) for v in data['cool'].values()):raise ValueError()
    if data['started']>data['last'] or not isinstance(data['events'],list) or len(data['events'])>250:raise ValueError()
    for e in data['events']:
        if not isinstance(e,list) or len(e)!=9:raise ValueError()
        ts,name,s,why,second,price,move,speed,net=e
        if type(ts)!=int or not 0<=ts<=data['last'] or type(second)!=bool:raise ValueError()
        if not all(isinstance(x,str) for x in (name,s,why)):raise ValueError()
        if not all(isfinite(x) and x>0 for x in (price,move,speed)):raise ValueError()
        if net is not None and not isfinite(net):raise ValueError()
    for a,(_,slots,size,_) in zip(data['books'],MODES):
        if not account().keys()<=a.keys() or len(a['pos'])>slots:raise ValueError()
        for k,v in account().items():
            if isinstance(v,(int,float)) and not isfinite(a[k]):raise ValueError()
        if not 0<=a['wins']<=a['closed'] or not 0<=a['matched']<=a['closed']:raise ValueError()
        if not isclose(a['gross']-a['closed_fees']-a['spread_cost']-a['slippage'],a['net'],abs_tol=1e-8):raise ValueError()
        if not isclose(a['fees'],a['closed_fees']+len(a['pos'])*size*FEE,abs_tol=1e-8):raise ValueError()
        if not isinstance(a['stops'],list) or not all(isinstance(t,int) for t in a['stops']):raise ValueError()
        if not isinstance(a['rest'],dict) or any(type(t)!=int for t in a['rest'].values()):raise ValueError()
        if not 0<=a['timed']<=a['wins'] or a['timed_net']<0:raise ValueError()
        for p in a['pos'].values():
            if a is data['books'][ROTATE] and not 0<p['opened']<=p['time']:raise ValueError()
            if not all(isfinite(p[k]) and p[k]>0 for k in ('time','entry','units','bid','cost','peak','speed','move')):raise ValueError()
            if p['time']>data['last'] or p['peak']<p['bid'] or p['down']<0:raise ValueError()
            if not isclose(p['cost'],size*(1+FEE)) or not isclose(p['units']*p['entry'],size):raise ValueError()
            if not isclose(p['entry'],p['ask']*(1+SLIP)):raise ValueError()
            if p['slip']!=SLIP or not 0<p['mid']<=p['ask']<float('inf') or not isinstance(p['blocked'],bool):raise ValueError()
            if not isinstance(p['second'],bool) or not isinstance(p['down'],int):raise ValueError()
        if snapshot(a,data['last'])['cash']<0:raise ValueError()
