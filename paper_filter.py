"""Paired paper experiment. Reads only local, archived candlesticks."""
import gzip
import json
from datetime import datetime, timezone
from pathlib import Path
from html import escape
from math import fsum
import replay as r

# Require the first scored bar to be beyond all previously examined archives.
ARCHIVE_END = 1798169400000
MODEL = 3
SCENARIOS = (('Normal',r.op.SLIP,0),('İki kat kayma',2*r.op.SLIP,0),
             ('15 dk gecikme',r.op.SLIP,1))


def compare(data,window):
    # Scope cache to one immutable dataset and one experiment.
    frames = {}
    for title,slip,delay in SCENARIOS:
        base = r.replay(data,window,slip,_frames=frames,delay=delay)[MODEL]
        test = r.replay(data,window,slip,_frames=frames,delay=delay,filtered=True)[MODEL]
        yield title,base,test


def experiment(paths,forward=False,*,historical=False):
    if historical and (forward or len(paths)!=3):
        raise ValueError('Expected three independent historical blocks')
    previous = ARCHIVE_END if forward else 0
    for i,path in enumerate(paths):
        with gzip.open(path,'rt',encoding='utf8') as f:
            data = json.load(f)
        start = r.validate(data)
        if historical:
            expected = {x+'USDT' for x in 'BTC ETH BNB SOL XRP ADA DOGE LTC'.split()}
            if set(data)!=expected or start!=1735689600000+i*2880*r.BAR:
                raise ValueError('Unexpected historical sample')
        if start < previous:
            raise ValueError('Previously examined or overlapping data')
        previous = start + (r.TEST[1]-r.TRAIN[0])*r.BAR
        window = (r.TRAIN[0],r.TEST[1]) if forward or historical else r.TEST
        first = next(iter(data.values()))[window[0]][0]
        day = datetime.fromtimestamp(first/1000,timezone.utc).strftime('%d.%m.%Y')
        for title,base,test in compare(data,window):
            yield day,title,base,test


def fixed_drag(row):
    """Incremental round-trip cost, holding quantities and exits fixed."""
    # Existing slippage equals slip * (entry ask + exit bid) * units.
    # Fees on the added entry cost rise, fees on the reduced proceeds fall.
    entry = row['closed'] * r.op.MODES[MODEL][2] / (1+r.op.SLIP)
    exit_value = row['slippage']/r.op.SLIP-entry
    return r.op.SLIP*(entry*(1+r.op.FEE)+exit_value*(1-r.op.FEE))


def number(x):
    return f'{x:+.4f}'.replace('.',',')


def historical_note(rows):
    normal = [row for row in rows if row[1]==SCENARIOS[0][0]]
    base = fsum(b['total'] for _,_,b,t in normal)
    test = fsum(t['total'] for _,_,b,t in normal)
    return f"""<p>1 Ocak – 31 Mart 2025 UTC • BTC, ETH, BNB, SOL, XRP, ADA, DOGE ve LTC / USDT.
    Binance Spot, 15 dk. Üç ayrı 30 günlük dönem. Filtresiz toplam {number(base)},
    filtreli toplam {number(test)} USDT. Kural bu dönemler açılmadan önce sabitlendi.
    Önceki deneyden daha eski tarihler ve farklı bir parite kümesi kullanıldı.
    Parite seçimi ve hayatta kalma yanlılığı mümkündür. Bu bir ileri test değildir.</p>
    <p>Bu rapor kurulumla gelen sabit bir deneydir. Fırsat radarı ise 40–85 saniyelik
    örnekleri kullanır. Filtre gerçek emirleri etkilemez. Getiri garantisi yoktur.</p>"""


def report(rows,forward,*,historical=False):
    def table(head,body):
        labels = ''.join(f'<th>{escape(label)}</th>' for label in head)
        cells = ''.join('<tr>'+''.join(f'<td>{escape(str(v))}</td>' for v in line)
                        +'</tr>' for line in body)
        return f'<div><table><thead><tr>{labels}</tr></thead><tbody>{cells}</tbody></table></div>'

    normal = [row for row in rows if row[1]==SCENARIOS[0][0]]
    if not normal:
        raise ValueError('No windows')
    summary = []
    for title,_,_ in SCENARIOS:
        pairs = [(b,t) for _,key,b,t in rows if key==title]
        base = fsum(b['total'] for b,t in pairs)
        test = fsum(t['total'] for b,t in pairs)
        summary.append([title,number(base),number(test),number(test-base),
                        sum(b['closed'] for b,t in pairs),sum(t['closed'] for b,t in pairs),
                        f"{sum(t['total']>0 for b,t in pairs)} / {len(pairs)}"])
    detail = [[day,number(b['total']),number(t['total']),number(t['total']-b['total']),
               number(t['net']),number(t['mark']),f"{t['dd_pct']:.2f}".replace('.',','),
               t['cost'],t['fade'],t['keep']] for day,_,b,t in normal]
    blocked,weak,passed = (sum(t[k] for _,_,_,t in normal) for k in ('cost','fade','keep'))
    drag = fsum(fixed_drag(t) for _,_,_,t in normal)
    closed_net = fsum(t['net'] for _,_,_,t in normal)
    size = 30 if forward or historical else 10
    scope = 'Arşiv sınırı sonrası' if forward else 'Önceden incelenmiş arşiv'
    if historical:
        scope = '2025 ilk çeyrek • Ayrı geçmiş örneklem'
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CODEGA RADAR | Sinyal deneyi</title>
<style>
body{{background:#09111f;color:#f0f5fd;font:16px/1.55 'Segoe UI',sans-serif;margin:4% auto;width:min(1120px,94%)}}
b,h2{{color:#5eeac7}}p{{color:#b9cbe1}}div{{overflow:auto;border:1px solid #2c4055;border-radius:14px}}
table{{width:100%;border-collapse:collapse;background:#101e30;font-variant-numeric:tabular-nums}}
td,th{{text-align:right;padding:12px 10px;border-bottom:1px solid #24364a;white-space:nowrap}}
th{{font-size:13px;color:#a5c5ee;background:#172b42}}td:first-child,th:first-child{{text-align:left}}
tr:hover{{background:#19314b}}h1{{margin:8px 0}}h2{{font-size:19px;margin:28px 0 10px}}
</style><body><b>CODEGA RADAR　/　SANAL DENEY　·　{scope}</b>
<h1>Maliyet filtresi işe yaradı mı?</h1>
<p>Çift dinamik • 2 × 7 USDT • {len(normal)} ayrı {size} günlük dönem • Her dönem 30 USDT ile başlar.
Sonuçlar dönemlerin toplamıdır. Nakit karşılığı 0 USDT. Pozitif fark, filtrenin göreli iyileşmesini gösterir.</p>
{table(['Koşul','Baz K/Z','Filtreli K/Z','Fark','Baz kapanış','Filtreli kapanış','Artıda dönem¹'],summary)}
<p>¹ Filtreli model. K/Z, kapanan işlemlerin neti ile açıkların tahmini satış sonucunu kapsar.
Çift yönlü komisyon, makas ve kayma dahildir. Stres deneylerinde filtre sabit tutulur.</p>
<h2>Kaymanın tek başına etkisi</h2>
<p>Yukarıdaki stres koşusu girişleri ve çıkışları yeniden hesapladığı için işlem kümesi değişebilir.
Normal filtreli kapanışların miktar ve zamanlarını sabit tutarsak iki kat kayma
{number(-drag)} USDT ek etki yapar. Kapalı net {number(closed_net)} yerine {number(closed_net-drag)} USDT olur.
Bu hesap açıkları ve değişen nakit kısıtlarını içermez.</p>
<h2>Normal koşullarda sinyaller</h2>
<p>{blocked+weak+passed} adaydan {blocked} tanesi maliyet eşiğinde, {weak} tanesi mum gücü kontrolünde elendi.
<b>{passed} sinyal kaldı.</b> Kapasite, fiyat sapması ve kayıp sınırı nedeniyle her sinyal pozisyon açmaz.</p>
{table(['Başlangıç UTC','Baz','Filtreli','Fark','Kapalı','Açık ≈','Düşüş %','Eşik altı','Zayıf','Geçti'],detail)}
<h2>Karar kuralı ve sınırlar</h2>
{historical_note(rows) if historical else ''}
<p>Kapanıştan kapanışa artış %{r.hurdle(r.op.SLIP):.4f} eşiğini aşmalı.
Pozitif mum, aralığın üst dörtte birinde kapanmalı. Tahmini maliyetler her yönde %0,10 komisyon
ve %0,05 kayma ile %0,10 toplam makastır. Eşik, geçmiş hareketi sınıflandırır. İleri getiri tahmini sunmaz.</p>
<p>15 dakikalık mumlar içindeki fiyat sırası, likidite ve gerçek dolum bilinmiyor.
Tarihler dönem başlangıcını gösterir.
Dosyanın tarih sınırı kontrolü, verinin başka çalışmalarda görülmediğini kanıtlamaz. Gerçek hesap verisi kullanılmadı.</p></body></html>"""


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--historical',action='store_true')
    parser.add_argument('--forward', action='store_true')
    parser.add_argument('output', type=Path)
    parser.add_argument('archives', nargs='+', type=Path)
    args = parser.parse_args()
    rows = list(experiment(args.archives,args.forward,historical=args.historical))
    page = report(rows,args.forward,historical=args.historical)
    with args.output.open('x',encoding='utf8') as out:
        out.write(page)
