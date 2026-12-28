"""Offline, chronological paper replay of local 15-minute spot candle archives."""
import csv
import gzip
import json
from datetime import datetime, timezone
from math import isfinite, isclose
from pathlib import Path
import opportunity as op

BAR = 900_000
HALF = .0005
TRAIN = (120, 2040)
TEST = (2040, 3000)


def validate(data, *, expected=TEST[1]):
    if not data:
        raise ValueError('Empty archive')
    first = next(iter(data.values()))[0][0]
    for symbol, bars in data.items():
        if not symbol.endswith('USDT') or len(bars) != expected:
            raise ValueError(symbol)
        for j, b in enumerate(bars):
            t = first + j * BAR
            o, h, l, c = map(float, b[1:5])
            if not (b[0] == t and b[6] == t+BAR-1 and type(b[8]) is int
                    and b[8] >= 0 and 0 < l <= min(o,c) <= max(o,c) <= h
                    and all(map(isfinite, (o,h,l,c)))):
                raise ValueError((symbol,j))
    return first + TRAIN[0]*BAR


def candidates(data, j):
    if j < 97:
        raise ValueError('Insufficient warmup')
    signals = []
    for s, bars in data.items():
        last = bars[j-1]
        ref = float(last[4])
        move = 100*(ref/float(bars[j-2][4])-1)
        if move < .3 or last[8] < 30:
            continue
        base = sum(b[8] for b in bars[j-97:j-1])/96
        if base and last[8] >= 3*base:
            signals.append((s,last[6],ref,move,last[8]/base))
    return sorted(signals,key=lambda x:(-x[4],-x[3],x[0]))


def hurdle(slip, half=HALF):
    """Required mid-to-mid move in percent for +0.10% on cash spent."""
    buy = (1+half)*(1+slip)*(1+op.FEE)
    sell = (1-half)*(1-slip)*(1-op.FEE)
    return 100*(1.001*buy/sell-1)


def screen(signal, bar, slip):
    # Only the completed signal candle is known here.
    _, stamp, close, move, _ = signal
    if bar[6] != stamp or float(bar[4]) != close:
        raise ValueError("Signal/bar mismatch")
    if move <= hurdle(slip):
        return 'cost'
    o, h, l = map(float, bar[1:4])
    if h <= l or close <= o or close < l + .75*(h-l):
        return 'fade'
    return 'keep'


def replay(data, window, slip=op.SLIP, *, delay=0, filtered=False, _frames=None, rotation=False):
    if delay not in (0,1):
        raise ValueError("Expected zero or one delayed bar")
    sim = op.Opportunities(slip=slip)
    sample = next(iter(data.values()))
    books = [(i,sim.books[i]) for i in ((0,op.ROTATE) if rotation else range(4))]
    counts = dict(keep=0,cost=0,fade=0)
    for j in range(*window):
        now = sample[j][0]
        idx = j-delay
        signals = []
        if idx >= window[0]:
            if _frames is None:
                signals = candidates(data,idx)
            else:
                if idx not in _frames:
                    _frames[idx] = candidates(data,idx)
                signals = _frames[idx]
        if filtered:
            passed = []
            for signal in signals:
                bucket = screen(signal,data[signal[0]][j-delay-1],op.SLIP)
                counts[bucket] += 1
                if bucket == 'keep':
                    passed.append(signal)
            signals = passed
        quotes = {}
        for s,*_ in signals:
            price = float(data[s][j][1])
            quotes[s] = (now,price*(1-HALF),price*(1+HALF))
        for i,a in books:
            sim.enter(i,a,signals,quotes,now,max_age=90000+delay*BAR)
            for s in list(a['pos']):
                bar = data[s][j]
                o,h,l,c = [float(x)*(1-HALF) for x in bar[1:5]]
                sim.exit(i,a,s,bar[6],c,l,h,o,HALF,open_time=bar[0])
            sim.mark(a,sample[j][6])
    results = []
    for i,a in books:
        if not isclose(a['gross']-a['spread_cost']-a['slippage']-a['closed_fees'],
                       a['net'],abs_tol=1e-9):
            raise ArithmeticError('Paper ledger mismatch')
        snap = op.snapshot(a,sample[window[1]-1][6])
        results.append(dict(model=op.MODES[i][0],closed=a['closed'],wins=a['wins'],
            gross=a['gross'],spread=a['spread_cost'],slippage=a['slippage'],
            fees=a['closed_fees'],net=a['net'],open_count=len(a['pos']),
            mark=snap['mark'],total=snap['total'],dd_pct=a['dd'],matched=a['matched'],
            missed=a['missed'],avoided=a['avoided'],giveback=a['giveback'],slow=a['slow']))
    if rotation:
        for row,(_,a) in zip(results,books):
            row.update(timed=a['timed'],timed_net=a['timed_net'])
    if filtered:
        for row in results:
            row.update(counts)
    return results


def breadth_frames(data, j):
    """Use only closed bars preceding execution at open j."""
    if j < TRAIN[0] or len(data) < 30:
        raise ValueError('Need 30 symbols and 120 warmup bars')
    rising = sum(float(b[j-1][4]) > float(b[j-5][4]) for b in data.values())
    signals = candidates(data,j)
    return signals, signals if 5*rising >= 3*len(data) else []


def breadth_audit(data, *, exits=False):
    """Independent paper portfolios. The only difference is market breadth."""
    size = len(next(iter(data.values()), []))
    if size <= TRAIN[0]:
        raise ValueError('Missing scoring window')
    start = validate(data,expected=size)
    window = (TRAIN[0],size)
    frames = ({},{})
    for j in range(*window):
        frames[0][j], frames[1][j] = breadth_frames(data,j)
    for scenario, slip, delay in [('normal',op.SLIP,0),('double',2*op.SLIP,0),
                                  ('delay',op.SLIP,1)]:
        for gated in (True,False):
            cache = frames[int(gated)]
            books = replay(data,window,slip,delay=delay,_frames=cache,rotation=not exits)
            if exits:
                for i in (1,3):
                    yield dict(start_ms=start,bars=size-TRAIN[0],symbols=len(data),
                               scenario=scenario,gated=gated,**books[i])
                continue
            book = books[0]
            yield dict(start_ms=start,bars=size-TRAIN[0],symbols=len(data),
                       scenario=scenario,gated=gated,
                       signals=sum(len(v) for j,v in cache.items() if j+delay<size),
                       **book)


def select(train):
    best = max(train,key=lambda x:x['total'])
    return best['model'] if best['total'] > 0 else 'Nakit'


def evaluate(paths):
    previous = None
    for path in paths:
        with gzip.open(path,'rt',encoding='utf8') as f:
            data = json.load(f)
        start = validate(data)
        if previous is not None and start < previous:
            raise ValueError('Overlapping or reversed windows')
        previous = start + (TEST[1]-TRAIN[0])*BAR
        train = replay(data,TRAIN)
        choice = select(train)
        for phase,rows in [('20g',train),('10g',replay(data,TEST)),
                           ('10g x2 kayma',replay(data,TEST,2*op.SLIP)),
                           ('10g gecikme',replay(data,TEST,delay=1))]:
            for r in rows:
                yield dict(start_utc=datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
                           pairs=len(data),phase=phase,choice=choice,**r)


if __name__ == '__main__':
    import sys
    if len(sys.argv)<3:
        raise SystemExit('python -B replay.py output.csv oldest.json.gz ... newest.json.gz')
    audit = sys.argv[2] in ('--breadth','--exits')
    if audit:
        if len(sys.argv)!=4:
            raise SystemExit('python -B replay.py output.csv --breadth archive.json.gz')
        with gzip.open(sys.argv[3],'rt',encoding='utf8') as f:
            records = list(breadth_audit(json.load(f),exits=sys.argv[2]=='--exits'))
    else:
        records = list(evaluate(sys.argv[2:]))
    with Path(sys.argv[1]).open('x',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=records[0],delimiter=';')
        writer.writeheader()
        for r in records:
            writer.writerow({k:format(v,'.8f').replace('.',',') if isinstance(v,float)
                             else v for k,v in r.items()})
    if audit:
        raise SystemExit(0)
    for phase in ('10g','10g x2 kayma','10g gecikme'):
        rows = [r for r in records if r['phase']==phase]
        for model,*_ in op.MODES[:4]:
            subset = [r for r in rows if r['model']==model]
            print(phase,model,{k:round(sum(r[k] for r in subset),5) for k in
                  ('closed','wins','net','mark','total','matched','missed','avoided','giveback','slow')},
                  'max DD',round(max(r['dd_pct'] for r in subset),3))
        print('Frozen', [r['choice'] for r in rows[::4]],
              sum(r['total'] for r in rows if r['model']==r['choice']))
