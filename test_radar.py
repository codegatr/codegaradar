import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import updater as u
from terminal import progress

class WeekTests(unittest.TestCase):
    def test_gaps_and_duplicates(self):
        import insights,core,lab
        from unittest.mock import Mock
        api=Mock(Slow=core.Slow)
        bars=[[j*lab.STEP,1,1,1,1,0,(j+1)*lab.STEP-1,1] for j in range(792)]
        bars[2][6]-=1
        api.get.side_effect=lambda path,**kw:dict(serverTime=792*lab.STEP) if path=='time' else bars
        with self.assertRaises(ValueError):insights.week(['AUSDT']*40,api)
        api.get.assert_not_called()
        with self.assertRaises(ValueError):insights.week([str(j)+'USDT' for j in range(30)],api)
        api.analyse.assert_not_called()

    def test_independent_windows(self):
        import lab
        bars=[[j*lab.STEP,1+j*.0001,1.1,.999+j*.0001,1+j*.0001,0,(j+1)*lab.STEP-1,1] for j in range(792)]
        def analyse(b):
            self.assertEqual(len(b),120)
            return ('İzle' if b[-1] is bars[502] else '—',1,58,3)
        r=lab.split_test({'AUSDT':bars},analyse,lambda m:None)
        self.assertEqual(r['train'][0]['closed'],1)
        self.assertEqual(r['test'][0],dict(lab.blank(),streak=0,max_streak=0))
        self.assertEqual(r['split'],504*lab.STEP)
        self.assertEqual(lab.leader(r),0)
        r['test'][1]['net']=999
        self.assertEqual(lab.leader(r),0)

    def test_extra_cost_for_open_and_closed(self):
        import lab
        a=lab.blank()
        self.assertEqual(lab.stressed(a),0)
        a.update(closed=1,net=.2)
        self.assertTrue(.192<lab.stressed(a)<.194)
        a.update(pos={'symbol':'TEST'},mark=-.2)
        self.assertTrue(-.015<lab.stressed(a)<-.013)


class MonthTests(unittest.TestCase):
    def test_pages_are_adjacent(self):
        import core,lab,insights
        from unittest.mock import Mock
        api=Mock(Slow=core.Slow)
        def fetch(path,**kw):
            if path=='time':return dict(serverTime=3000*lab.STEP+100)
            stop=(kw['endTime']+1)//lab.STEP
            self.assertEqual(kw['limit'],1000)
            return [[j*lab.STEP,1,1,1,1,0,(j+1)*lab.STEP-1,1] for j in range(stop-1000,stop)]
        api.get.side_effect=fetch
        with patch('lab.split_test') as run:
            insights.week([str(j)+'USDT' for j in range(30)],api,days=30)
            data=run.call_args.args[0]
            self.assertEqual(len(data),30)
            self.assertEqual(data['0USDT'][0][0],0)
            self.assertEqual(data['0USDT'][-1][6],3000*lab.STEP-1)
            self.assertEqual(api.get.call_count,91)

    def test_cut_and_streak(self):
        import lab,io,csv,terminal
        bars=[[j*lab.STEP,1+j*.0001,1.5,.9,1+j*.0001,0,(j+1)*lab.STEP-1,1] for j in range(3000)]
        def signal(past):
            return ('İzle' if past[-1][0]//lab.STEP in (2038,2039,2040,2041) else '—',1,58,3)
        r=lab.split_test({'AUSDT':bars},signal,lambda m:None,30)
        self.assertEqual(r['split'],2040*lab.STEP)
        self.assertEqual(len(r['daily']),30)
        self.assertEqual(r['train'][0]['max_streak'],1)
        self.assertEqual(r['test'][0]['max_streak'],3)
        self.assertIsNone(lab.sensitivity(r,0))
        self.assertEqual(lab.resilient(r),[])
        increments=list(lab.changes(r,0))
        self.assertAlmostEqual(sum(increments[:20]),lab.total(r['train'][0]))
        self.assertAlmostEqual(sum(increments[20:]),lab.total(r['test'][0]))
        output=io.StringIO()
        terminal.export_trial(output,r)
        output.seek(0)
        rows=list(csv.reader(output,delimiter=';'))
        self.assertEqual(len(rows),151)
        self.assertTrue(all(len(row)==len(rows[0]) for row in rows))

    def test_exclusion_recalculates_market(self):
        import lab
        bar=[lab.STEP,1,1.06,1,1,0,2*lab.STEP-1,1]
        data={str(i):[bar]*792 for i in range(31)}
        picks=[dict(symbol=s,close=1,bar=lab.STEP-1,rsi=58,volume=3,ref=1) for s in ('0','30')]
        frames=[(504,set(list(data)[:18]),picks)]
        self.assertEqual(lab._play(data,frames,4)['test'][0]['closed'],0)
        self.assertEqual(lab._play(data,frames,4,'0')['test'][0]['closed'],0)
        self.assertEqual(lab._play(data,frames,4,'30')['test'][0]['closed'],1)
        self.assertEqual(lab.sensitivity({'without':{'A':[1],'B':[-1]}},0),(1,2,-1,'B'))

    def test_excluded_symbol_cannot_be_bought(self):
        import lab
        data={s:[[lab.STEP,1,1.06,1,1,0,2*lab.STEP-1,1]]*792 for s in ('A','B')}
        picks=[dict(symbol='A',close=1,bar=lab.STEP-1,rsi=58,volume=3,ref=1)]
        frames=[(504,set(data),picks)]
        self.assertEqual(lab._play(data,frames,4,'A')['test'][0]['closed'],0)
        self.assertEqual(lab._play(data,frames,4,'B')['test'][0]['closed'],1)


class ExitPairTests(unittest.TestCase):
    def setUp(self):
        import insights
        self.i=insights
        self.plan=dict(symbol='ABCUSDT',listClientOrderId='AR123',pendingQuantity='10',
                       pendingAbovePrice='105',pendingBelowStopPrice='97')
        self.ids=(7,8,9)
        self.rows=[dict(symbol='ABCUSDT',orderId=i,orderListId=44,side='SELL',type=t,
                        price='105.0',stopPrice='97.00',origQty='10.0',executedQty='0',status='NEW')
                   for i,t in [(8,'LIMIT_MAKER'),(9,'STOP_LOSS')]]

    def result(self,orders=None,now=100,ids=None):
        return self.i.exit_pair(self.plan,self.ids if ids is None else ids,
                                self.rows if orders is None else orders,100,now)[0]

    def test_exact_pair_with_unrelated_orders(self):
        self.assertEqual(self.result([dict(self.rows[1],orderId=21),*reversed(self.rows)]),'matched')
        self.assertEqual(self.result([dict(x,orderId=x['orderId']+20) for x in self.rows]),'unknown')

    def test_bad_group(self):
        for change in [dict(orderListId=45),dict(orderId=8),dict(side='BUY'),dict(symbol='OTHERUSDT'),
                       dict(type='LIMIT_MAKER'),dict(trailingDelta=10),dict(status='CANCELED')]:
            with patch.dict(self.rows[1],change):
                self.assertEqual(self.result(),'check')

    def test_bad_quantity_or_trigger(self):
        for change in [dict(origQty='9'),dict(stopPrice='96'),dict(executedQty='1'),
                       dict(status='PARTIALLY_FILLED'),dict(stopPrice='NaN')]:
            with patch.dict(self.rows[1],change):
                self.assertNotEqual(self.result(),'matched')
        self.rows[0]['price']='106'
        self.assertEqual(self.result(),'check')

    def test_stale_or_missing(self):
        self.assertEqual(self.result(now=140),'matched')
        for stamp in (99,141):
            self.assertEqual(self.result(now=stamp),'unknown')
        self.assertEqual(self.result(ids=()),'unknown')
        self.assertEqual(self.result([]),'unknown')
        self.assertEqual(self.result(self.rows[:1]),'check')

    def test_journal_matching(self):
        import json
        with TemporaryDirectory() as folder:
            path=Path(folder)/'log.txt'
            stamp='2026-12-25 12:23:45 '
            send=stamp+'Gönderim '+json.dumps(self.plan)+'\n'
            path.write_text(send+stamp+'ABCUSDT [7, 8, 9]\n','utf8')
            self.assertEqual(self.i.plan_ids(self.plan,path),self.ids)
            self.assertFalse(self.i.plan_ids(dict(self.plan,listClientOrderId='AR999'),path))
            for text in ['ABCUSDT [7,7,9]','ABCUSDT [7,8', 'OTHERUSDT [7,8,9]', 'ABCUSDT Hedef']:
                path.write_text(send+stamp+text,'utf8')
                self.assertFalse(self.i.plan_ids(self.plan,path))

    def test_window_clears_status(self):
        import terminal as t,sys
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'vault',Path(tmp)/'empty'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal();w.timer.stop()
            w.order=self.plan;w.planids=self.ids;w.pairorders=self.rows;w.pairseen=100
            w.draw_pair(100);w.titleinfo()
            self.assertIn('eşleşti',w.windowTitle())
            w.draw_pair(150);w.titleinfo()
            self.assertNotIn('eşleşti',w.windowTitle())
            self.assertIn('doğrulanamadı',w.windowTitle())
            w.order={};w.draw_pair(151)
            self.assertTrue(w.pairline.isHidden())
            w.deleteLater()


class StopMonitorTests(unittest.TestCase):
    def setUp(self):
        import insights
        self.m=insights.StopMonitor()
        self.order=dict(symbol='AUSDT',orderId=8,stopPrice='100',type='STOP_LOSS',side='SELL',status='NEW')
        self.m.accept([self.order],100)
    def prices(self,price,now=100):
        return self.m.check({'AUSDT':(100,1,price)},now)
    def test_exact_threshold_once_and_reset(self):
        self.assertFalse(self.prices(100.501)[1])
        self.assertTrue(self.prices(100.5)[1])
        self.m.accept([self.order],100)
        self.assertFalse(self.prices(100.1)[1])
        self.prices(100.75)
        self.assertFalse(self.prices(100)[1])
        self.prices(100.76)
        self.assertTrue(self.prices(99.5)[1])
    def test_replaced_order_and_network_error(self):
        self.prices(100)
        self.m.accept(None,101)
        self.assertEqual(self.prices(100,102),([],[]))
        self.m.accept([self.order],102)
        self.assertFalse(self.prices(100,102)[1])
        self.m.accept([dict(self.order,orderId=9)],103)
        self.assertTrue(self.prices(100,103)[1])
        self.m.accept([],104)
        self.assertEqual(self.prices(100,105),([],[]))
    def test_invalid_or_old(self):
        for price in [0,-1,float('inf'),float('nan')]:
            self.assertEqual(self.prices(price),([],[]))
        self.assertEqual(self.prices(100,131),([],[]))
        self.assertEqual(self.m.check({'AUSDT':(141,1,100)},141),([],[]))
        self.assertEqual(self.m.check({},120),([],[]))
    def test_only_fixed_stops(self):
        self.m.accept([dict(self.order,**change) for change in [
            dict(side='BUY'),dict(status='FILLED'),dict(status='PENDING_NEW'),dict(stopPrice='-1'),
            dict(type='LIMIT'),dict(stopPrice='NaN'),dict(trailingDelta=100)]],100)
        self.assertEqual(self.prices(100),([],[]))
        self.m.accept([dict(self.order,type='STOP_LOSS_LIMIT',status='PARTIALLY_FILLED')],100)
        self.assertTrue(self.prices(100)[1])


class RotationCashTests(unittest.TestCase):
    def setUp(self):
        import core
        self.c=core
        self.active=('XYZUSDT',[1,2,3])
        self.orders=[dict(symbol='XYZUSDT',orderId=i+1,orderListId=77,side=side,type=kind,status=state,
                          executedQty=q,origQty=q,cummulativeQuoteQty=v)
                     for i,(side,kind,state,q,v) in enumerate([
                        ('BUY','LIMIT','FILLED','10','7'),
                        ('SELL','LIMIT_MAKER','FILLED','9.97','7.014'),
                        ('SELL','STOP_LOSS','CANCELED','0','0')])]
        self.fills={1:[],2:[]}
        for j,(oid,q,v,fee,asset) in enumerate([(1,'4','2.8','.004','XYZ'),
                                                 (1,'6','4.2','.006','XYZ'),
                                                 (2,'9.97','7.014','.007','USDT')]):
            self.fills[oid].append(dict(symbol='XYZUSDT',orderId=oid,orderListId=77,id=j,isBuyer=oid==1,
                                        qty=q,quoteQty=v,commission=fee,commissionAsset=asset))

    def guard(self):
        with patch.object(self.c,'signed',side_effect=lambda k,path,**kw:self.fills[kw['orderId']]) as req:
            result=self.c.rotation_guard(None,self.active,self.orders)
            self.assertTrue(all(x.args==(None,'myTrades') for x in req.call_args_list))
            return result

    def test_exact_floor_and_partial_fills(self):
        self.assertEqual(self.guard(),'')
        self.fills[2][0]['commission']='.00700001'
        self.assertIn('altında',self.guard())

    def test_full_purchase_even_with_dust(self):
        self.orders[1]['cummulativeQuoteQty']=self.fills[2][0]['quoteQty']='7.001'
        self.assertIn('altında',self.guard())

    def test_external_or_missing_fee(self):
        self.fills[1][0]['commissionAsset']='BNB'
        self.assertIn('doğrulanamadı',self.guard())
        del self.fills[1][0]['commission']
        self.assertIn('doğrulanamadı',self.guard())

    def test_wrong_or_duplicate_fills(self):
        for changes in [dict(orderListId=78),dict(orderId=3),dict(isBuyer=True),dict(symbol='ABCUSDT'),
                        dict(id=0),dict(qty='9.96'),dict(quoteQty='8'),dict(commission='NaN'),dict(commission='-1')]:
            with self.subTest(changes=changes):
                with patch.dict(self.fills[2][0],changes):
                    self.assertIn('doğrulanamadı',self.guard())
        self.fills[1].pop()
        self.assertIn('doğrulanamadı',self.guard())

    def test_base_fees_cannot_consume_other_inventory(self):
        self.fills[2][0].update(commissionAsset='XYZ',commission='.021')
        self.assertIn('doğrulanamadı',self.guard())

    def test_buy_quote_commission(self):
        self.fills[1][0]['commissionAsset']='USDT'
        self.assertIn('altında',self.guard())

    def test_receipt_and_failed_read(self):
        receipt=[]
        with patch.object(self.c,'signed',side_effect=self.orders):
            self.assertEqual(self.c.status(None,self.active,strict=True,receipt=receipt),'Hedef')
        self.assertEqual(receipt,self.orders)
        with patch.object(self.c,'signed',side_effect=TimeoutError()):
            self.assertIn('doğrulanamadı',self.c.rotation_guard(None,self.active,receipt))


class OpportunityTests(unittest.TestCase):
    def setUp(self):
        import opportunity
        self.op=opportunity
        self.m=opportunity.Opportunities()

    def pulse(self,t,prices,waiting=None,delay=0):
        rows=[(s,'USDT','Yukarı',p,.4,60,4,.01,50,900) for s,p in prices.items()]
        quotes={s:(t-delay,p,p*1.0001) for s,p in prices.items()}
        self.m.pulse(rows,quotes,t,waiting)

    def test_capacity_and_reserved_cash(self):
        prices={'AUSDT':10,'BUSDT':20,'CUSDT':30}
        self.pulse(100000,prices)
        self.assertEqual(self.m.events,[])
        self.pulse(115000,prices)
        self.assertEqual([len(b['pos']) for b in self.m.books],[1,2,1,2,0,1])
        self.assertAlmostEqual(self.op.snapshot(self.m.books[1],115000)['cash'],30-14*1.001)
        self.assertAlmostEqual(self.op.snapshot(self.m.books[2],115000)['cash'],30-14*1.001)
        self.assertEqual(self.m.seen,3)
        self.assertIsNone(self.op.snapshot(self.m.books[1],176000)['total'])

    def test_emergency_gap_and_second_attribution(self):
        self.pulse(100000,{'AUSDT':10,'BUSDT':20})
        self.pulse(115000,{'AUSDT':10,'BUSDT':20})
        self.pulse(130000,{'AUSDT':10.1,'BUSDT':19})
        a=self.m.books[1]
        self.assertEqual((a['closed'],a['secondary_count'],a['secondary_wins']),(2,1,0))
        self.assertLess(a['secondary'],-.35)
        self.assertAlmostEqual(a['net']-self.m.books[0]['net'],a['secondary'])
        self.assertIn('AUSDT',self.m.books[3]['pos'])
        self.pulse(145000,{'AUSDT':10.05})
        self.assertFalse(self.m.books[3]['pos'])
        self.assertEqual(self.m.events[0][3],'İz stop')

    def test_no_lookahead_or_chase(self):
        for delay,price in [(15000,10),(0,10.1),(31000,10)]:
            self.setUp()
            self.pulse(100000,{'AUSDT':10})
            self.pulse(115000,{'AUSDT':price},delay=delay)
            self.assertEqual(self.m.events,[])

    def test_only_while_confirmed_and_distinct(self):
        prices={'AUSDT':10,'BUSDT':20}
        self.pulse(100000,prices,'AUSDT')
        self.pulse(115000,prices,'AUSDT')
        self.assertEqual(list(self.m.books[4]['pos']),['BUSDT'])
        self.pulse(130000,{'BUSDT':21})
        self.assertEqual(self.m.books[4]['closed'],1)
        self.setUp()
        self.pulse(100000,prices,'AUSDT')
        self.pulse(115000,prices,None)
        self.assertFalse(self.m.books[4]['pos'])

    def test_two_stops_and_persistence(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'paper.json'
            self.m=self.op.Opportunities(path)
            prices={'AUSDT':10,'BUSDT':20}
            self.pulse(100000,prices)
            self.pulse(115000,prices)
            self.m=self.op.Opportunities(path)
            self.pulse(130000,{'AUSDT':9,'BUSDT':19})
            self.pulse(500000,prices)
            self.pulse(515000,prices)
            self.assertFalse(self.m.books[1]['pos'])
            self.assertEqual(len(self.m.books[1]['stops']),2)
            self.assertTrue(self.m.books[0]['pos'])
            path.write_text('broken','utf8')
            m=self.op.Opportunities(path);m.save()
            self.assertTrue(m.error)
            self.assertEqual(path.read_text('utf8'),'broken')

    def test_slowdown_and_same_time(self):
        for t,p in [(100000,10),(115000,10),(130000,10.2),(130000,9),(145000,10.19),(160000,10.18)]:
            self.pulse(t,{'AUSDT':p})
        self.assertEqual(self.m.events[0][3],'İvme zayıf')
        self.assertGreater(self.m.books[3]['net'],self.m.books[0]['net'])

    def test_no_exchange_import(self):
        import ast
        tree=ast.parse(Path(self.op.__file__).read_text('utf8'))
        self.assertEqual({n.module if isinstance(n,ast.ImportFrom) else n.names[0].name for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))},{'json','math'})


class QuickTests(unittest.TestCase):
    def rates(self):
        zero=dict(maker='0',taker='0',buyer='0',seller='0')
        return dict(symbol='ABCUSDT',standardCommission=dict(zero,maker='.0009',taker='.001'),
                    specialCommission=dict(zero,seller='.0001'),taxCommission=dict(zero,buyer='.0002'))

    def test_side_charges_no_discount(self):
        import core as c
        self.assertEqual(c.commission_ceiling(self.rates(),'ABCUSDT'),(c.D('.0012'),c.D('.0011')))
        for invalid in [{},dict(self.rates(),symbol='OTHER'),dict(self.rates(),taxCommission={})]:
            with self.assertRaises(ValueError):c.commission_ceiling(invalid,'ABCUSDT')

    def test_roundup_and_full_entry(self):
        import core as c
        D=c.D
        rates=(D('.001'),D('.001'))
        for tick in map(D,('.00001','.0000001','.0001')):
            buy,qty,sell=D('.04241'),D('165'),D('164.5')
            target=c.net_limit(buy,qty,sell,tick,rates)
            minimum=buy*qty*D('1.001')**2
            self.assertGreaterEqual(target*sell*D('.999'),minimum)
            self.assertLess((target-tick)*sell*D('.999'),minimum)
            self.assertEqual(target%tick,0)
        with self.assertRaises(ValueError):c.net_limit(buy,qty,qty,tick,rates)

    def test_missing_fee_cannot_submit(self):
        import core as c,threading
        row=('ABCUSDT',1,0,1,.01,'İzle')
        with patch.object(c,'market_gate',return_value=(True,'')),patch.object(c,'signed',return_value={}) as api,patch.object(c,'make_order') as make:
            with self.assertRaises(ValueError):c.submit(None,row,threading.Event(),'7',universe=[row],quick=True)
            api.assert_called_once_with(None,'account/commission',symbol='ABCUSDT')
            make.assert_not_called()

    def test_two_different_entries_only_after_target(self):
        import core as c,queue,threading
        from unittest.mock import Mock
        rows=[(s,1,0,1,.01,'İzle') for s in ('ABCUSDT','XYZUSDT')]
        for state,n in [('Hedef',2),('Stop',1)]:
            stop=Mock(spec=threading.Event);stop.is_set.return_value=False;stop.wait.return_value=True
            with TemporaryDirectory() as tmp,patch.object(c,'lock',Path(tmp)/'x'),patch.object(c,'log'),patch.object(c,'require_entry'),patch.object(c,'check',return_value=10),patch.object(c,'market_gate',return_value=(True,'')),patch.object(c,'scan',return_value=(30,rows)) as scan,patch.object(c,'ranked_signals',return_value=rows),patch.object(c,'execute') as run,patch.object(c,'status',return_value=state),patch.object(c.time,'sleep'),patch.object(c,'signed') as api:
                def enter(keys,row,*args,**kwargs):
                    c.lock.touch()
                    return row[0],[1,2,3]
                run.side_effect=enter
                with patch.object(c,'rotation_guard',return_value=''):
                    c.trade(None,stop,queue.Queue(),2,'7',quick=True)
                self.assertEqual([x.args[1][0] for x in run.call_args_list],[x[0] for x in rows[:n]])
                self.assertEqual(scan.call_count,n)
                stop.wait.assert_not_called()
                api.assert_not_called()

    def run_sequence(self,states,*,halt=False,same_bar=False,third=False,block=''):
        import core as c,queue,threading
        from unittest.mock import Mock
        symbols=['ABCUSDT','XYZUSDT']
        if third:symbols.append('DEFUSDT')
        def scan_rows():
            stamp=899999 if same_bar else scan.call_count*900000-1
            return 30,[(s,1,0,1,.01,'İzle',[[0]*6+[stamp]]) for s in symbols]
        stop=Mock(spec=threading.Event)
        stop.is_set.return_value=False
        stop.wait.return_value=same_bar
        bus=queue.Queue()
        with TemporaryDirectory() as tmp,patch.object(c,'lock',Path(tmp)/'x'),patch.object(c,'log'),patch.object(c,'require_entry'),patch.object(c,'check',return_value=10),patch.object(c,'market_gate',return_value=(True,'')),patch.object(c,'scan',side_effect=scan_rows) as scan,patch.object(c,'ranked_signals',side_effect=lambda rows:rows),patch.object(c,'execute') as run,patch.object(c,'status') as status,patch.object(c.time,'sleep'),patch.object(c,'signed') as api:
            def enter(keys,row,*args,**kwargs):
                c.lock.touch(exist_ok=False)
                return row[0],[1,2,3]
            def result(*args,strict,receipt):
                if not strict:raise ValueError()
                if halt:stop.is_set.return_value=True
                state=next(iterator)
                if isinstance(state,Exception):raise state
                return state
            iterator=iter(states)
            run.side_effect=enter
            status.side_effect=result
            with patch.object(c,'rotation_guard',return_value=block):
                c.trade(None,stop,bus,1,'7',continuous=True)
            api.assert_not_called()
            self.assertEqual(scan.call_count,run.call_count+int(same_bar and not third))
            self.assertTrue(all(call.args[3]=='7' for call in run.call_args_list))
            return [call.args[1][0] for call in run.call_args_list],c.lock.exists(),stop.wait.call_count,list(bus.queue)

    def test_same_candle_ab_no_reentry(self):
        pairs,locked,waits,events=self.run_sequence(['Hedef','Hedef'],same_bar=True)
        self.assertEqual(pairs,['ABCUSDT','XYZUSDT'])
        self.assertFalse(locked)
        self.assertEqual(waits,1)
        self.assertIn('2 eski sinyal',events[-2][1][1])

    def test_same_candle_third_symbol_still_eligible(self):
        pairs,_,_,events=self.run_sequence(['Hedef','Hedef','Stop'],same_bar=True,third=True)
        self.assertEqual(pairs,['ABCUSDT','XYZUSDT','DEFUSDT'])
        self.assertEqual(events[-2][1],'DEFUSDT • Stop')

    def test_stale_summary_limits(self):
        import insights
        for age in (-5001,-5000,0,120000,120001):
            self.assertEqual(insights.summary_fresh(200000,200000+age),-5000<=age<=120000)
        self.assertFalse(insights.summary_fresh(None,200000))

    def test_session_late_and_recovery(self):
        import insights
        view=insights.SessionView('Sürekli')
        view.accept(('open','Çıkış izleniyor',145),'14:00:00',100)
        self.assertFalse(view.delayed(175))
        self.assertTrue(view.delayed(176))
        self.assertIn('doğrulanamadı',view.lines(176)[1])
        view.accept(('scan','Tarama',0),'14:01:20',180)
        self.assertFalse(view.delayed(180))
        self.assertTrue(view.delayed(271))
        self.assertEqual(view.targets,0)
        view.finish(True,False)
        self.assertFalse(view.delayed(400))

    def test_continuous_until_stop(self):
        pairs,locked,waits,events=self.run_sequence(['Hedef']*3+['Stop'])
        self.assertEqual(pairs,['ABCUSDT','XYZUSDT']*2)
        self.assertFalse(locked)
        self.assertEqual(waits,0)
        self.assertEqual(events[-2][1],'XYZUSDT • Stop')

    def test_continuous_halt(self):
        self.assertEqual(len(self.run_sequence(['Hedef'],halt=True)[0]),1)

    def test_continuous_uncertain(self):
        pairs,locked,_,events=self.run_sequence([ValueError('Çıkış durumu')])
        self.assertEqual(len(pairs),1)
        self.assertTrue(locked)
        self.assertEqual(events[-2][0],'error')

    def test_continuous_empty(self):
        pairs,_,waits,_=self.run_sequence(['Boş','Stop'])
        self.assertEqual(len(pairs),2)
        self.assertEqual(waits,1)

    def test_continuous_strict_exit(self):
        import core as c
        orders=[dict(symbol='XUSDT',orderId=i+1,orderListId=4,side=side,type=kind,status=state,
                     executedQty=qty,origQty='1') for i,(side,kind,state,qty) in enumerate([
            ('BUY','LIMIT','FILLED','1'),('SELL','LIMIT_MAKER','FILLED','1'),('SELL','STOP_LOSS','EXPIRED','0')])]
        def read(data):
            with patch.object(c,'signed',side_effect=data):
                return c.status(None,('XUSDT',[1,2,3]),strict=True)
        self.assertEqual(read(orders),'Hedef')
        for change in [dict(status='NEW'),dict(orderListId=8),dict(orderId=1),dict(executedQty='.1'),dict(symbol='YUSDT')]:
            with self.assertRaises(ValueError):read(orders[:2]+[dict(orders[2],**change)])
        empty=[dict(x,status='EXPIRED',executedQty='0') for x in orders]
        self.assertEqual(read(empty),'Boş')
        with self.assertRaises(ValueError):read(empty[:2]+[dict(empty[2],status='NEW')])

    def test_continuous_ui_is_opt_in(self):
        import terminal as t,sys
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'vault',Path(tmp)/'empty'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal();w.timer.stop()
            self.assertFalse(w.loopmode.isChecked())
            w.loopmode.setChecked(True)
            self.assertFalse(w.orders.isEnabled())
            self.assertIn('sınırsız',w.maxtext.text())
            self.assertIn('Sürekli',w.accept.text())
            w.trading=True;w.testmode=False;w.pending=('file','sig')
            with patch.object(sys,'frozen',True,create=True),patch.object(t.updater,'launch') as launch:
                w.updates(100)
                launch.assert_not_called()
            w.testmode=True;w.trading=False;w.loopmode.setChecked(False)
            self.assertTrue(w.orders.isEnabled())
            w.deleteLater()

    def test_session_target_and_stop_history(self):
        import insights
        view=insights.SessionView('Sürekli')
        events=self.run_sequence(['Açık','Hedef','Hedef','Stop'])[-1]
        for kind,data in events:
            if kind=='cycle':view.accept(data,'12:19:00')
        view.finish(False,False)
        self.assertEqual((view.scans,view.targets),(3,2))
        self.assertEqual(len(view.history),8)
        head,note,last=view.lines(1)
        self.assertIn('Son oturum',head)
        self.assertIn('Stop',note)
        self.assertIn('ABCUSDT',last)

    def test_session_timer_does_not_infer_trade(self):
        import insights
        view=insights.SessionView('Yalnızca takip')
        view.accept(('open','TESTUSDT',145),'14:10:00')
        self.assertIn('45 sn',view.lines(100)[1])
        self.assertIn('Yanıt',view.lines(146)[1])
        self.assertIn('kapalı',view.lines(146)[0])
        self.assertEqual(view.targets,0)
        self.assertNotIn('sn',view.lines(101,True)[1])
        view.accept(('Hedef','TESTUSDT • Hedef',0),'14:11:00')
        view.finish(False,False)
        self.assertIn('oturum başlatın',view.lines(150)[1])

    def test_session_failures(self):
        import insights
        for failed,stopped,key in [(True,False,'hatası'),(False,True,'durdurdu')]:
            view=insights.SessionView('Sürekli')
            view.accept(('filter','Piyasa bekliyor',300),'13:00:00')
            view.finish(failed,stopped)
            self.assertIn(key,view.lines(290)[1])
            self.assertNotIn('sn',view.lines(290)[1])

    def test_session_bus_is_separate(self):
        import queue,terminal as t
        bus=queue.Queue()
        t.C.cycle_event(t.TradeBus(bus),'scan','Tarama')
        self.assertEqual(bus.get_nowait(),('cycle',('scan','Tarama',0),0))

    def test_stop_title_privacy_and_expiry(self):
        import terminal as t,sys,time
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'vault',Path(tmp)/'empty'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal();w.timer.stop()
            w.stopwatch.accept([dict(side='SELL',type='STOP_LOSS',status='NEW',stopPrice='100',orderId=1,symbol='AUSDT')],time.time())
            w.feed.snap=[{'AUSDT':(time.time(),0,100.4)}]
            w.tick={'AUSDT':True}
            w.cfg['hide']=False
            w.show_stops();w.titleinfo()
            self.assertIn('Stop mesafesi %0.400',w.windowTitle())
            w.cfg['hide']=True;w.titleinfo()
            self.assertNotIn('Stop mesafesi',w.windowTitle())
            w.cfg['hide']=False
            w.stopwatch.observed-=50
            w.show_stops();w.titleinfo()
            self.assertNotIn('Stop mesafesi',w.windowTitle())
            w.deleteLater()

    def test_guard_ends_cycle_with_reason(self):
        import insights
        pairs,locked,_,events=self.run_sequence(['Hedef'],block='Net nakit artışı yetersiz')
        self.assertEqual(pairs,['ABCUSDT'])
        self.assertFalse(locked)
        view=insights.SessionView('Sürekli')
        for kind,data in events:
            if kind=='cycle':view.accept(data,'15:00')
        view.finish(False,False)
        self.assertIn('Net nakit',view.lines(0)[1])
        self.assertEqual(view.targets,1)

    def test_exit_variants(self):
        import lab
        book=lab.Quick()
        row=('ABCUSDT',100,0,1,.01,'İzle',1,69,1.7,0,0,0,[[0,0,0,0,100,0,1000]])
        book.observe([row],1500,(True,''))
        book.pulse({'ABCUSDT':(2000,99.99,100)},2000)
        self.assertTrue(all(a['pos'] for a in book.accounts))
        book.pulse({'ABCUSDT':(3000,100.8,100.81)},3000)
        self.assertEqual([a['closed'] for a in book.accounts],[0,1,0])
        self.assertGreater(book.accounts[1]['net'],.007)
        self.assertEqual(book.events[0][1],book.names[1])


class MatchedTests(unittest.TestCase):
    def setUp(self):
        import lab
        self.m=lab.Matched()
    def scan(self,t=1000,vol=3,ok=True):
        row=('DEMOUSDT',100,0,1,.1,'İzle',1,60,vol,0,0,0,[[0,0,0,0,100,0,t]])
        self.m.observe([row],t+1,(ok,'gate'))
    def quote(self,t,bid,ask):
        self.m.pulse({'DEMOUSDT':(t,bid,ask)},t)
    def test_future_only_and_shared_gate(self):
        self.scan(ok=False);self.quote(1100,100,100.05)
        self.scan(vol=2.49);self.quote(1200,100,100.05)
        self.scan(1400);self.quote(1401,100,100.05)
        self.assertEqual(self.m.events,[])
        self.quote(1402,100,100.05)
        self.assertEqual(self.m.events[0][7],[True]*4)
        self.assertTrue(all(r['mark'] is None for r in self.m.results(70000)))
    def test_matched_cash_and_skip(self):
        self.scan();self.quote(1100,100,100.08)
        self.assertEqual(self.m.events[0][7],[True,False,True,False])
        self.quote(1200,96,96.01)
        self.scan(901000);self.quote(901100,100.1,100.12)
        self.assertEqual(self.m.events[0][7],[True,True,False,False])
        self.quote(901200,105,105.01)
        rows=list(self.m.results(901201))
        self.assertEqual([r['closed'] for r in rows],[2,1,1,0])
        self.assertGreater(rows[1]['avoided'],0)
        self.assertGreater(rows[2]['missed'],0)
        self.assertLess(rows[1]['stress'],rows[1]['net'])
        for r in rows:self.assertAlmostEqual(r['delta'],r['avoided']-r['missed'])
    def test_restart_and_no_second_entry(self):
        import lab
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'matched.json'
            self.m=lab.Matched(p)
            self.scan();self.quote(1100,100,100.12)
            self.m=lab.Matched(p);self.quote(1200,97,97.01)
            self.m=lab.Matched(p);self.scan();self.quote(1300,100,100.01)
            self.assertFalse(self.m.error)
            self.assertEqual(len(self.m.events),2)
            self.assertEqual(list(self.m.results(1300))[3]['skipped'],1)
            self.assertIsNone(self.m.accounts[0]['pos'])
    def test_broken_rules_do_not_overwrite(self):
        import lab,json
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'matched.json'
            a=lab.blank();a.update(closed=3,rules=[])
            raw=json.dumps(dict(accounts=[a],started=1,last=1,events=[]))
            p.write_text(raw,'utf8')
            m=lab.Matched(p);m.save()
            self.assertTrue(m.error)
            self.assertEqual(p.read_text('utf8'),raw)


class WalletTests(unittest.TestCase):
    def test_spot_totals(self):
        import wallet as w,universe
        def pair(s,q,p):return universe.Pair(s+q,s,q,(0,0,0,p))
        markets=[pair('AAA','BTC',.01),pair('BTC','USDT',100),pair('USDT','TRY',50)]
        balances=[dict(asset=a,free=f,locked=l) for a,f,l in [('AAA','3','2'),('TRY','50','0'),('USDT','4','1'),('ZERO','0','0'),('ZZ','10','0'),('LDUSDT','55','0')]]
        rows=w.portfolio(balances,markets)
        self.assertEqual(len(rows),5)
        self.assertEqual(w.summary(rows),(11,8,3,4))
        self.assertEqual(sum(r['value'] is None for r in rows),2)
        self.assertEqual(w.summary(w.portfolio(balances,[])),(5,4,1,4))
        self.assertEqual(w.summary(w.portfolio(balances[:1],[])),(None,None,None,0))

    def test_read_only(self):
        import wallet as w
        with patch.object(w.C,'load_keys',return_value=None),patch.object(w.C,'signed',return_value={'balances':[]}) as req:
            self.assertEqual(w.read()[1],[])
            req.assert_called_once_with(None,'account',omitZeroBalances='true')

    def test_wallet_hide(self):
        import terminal as t
        app=t.QApplication.instance() or t.QApplication([])
        w=t.WalletWindow(None)
        w.balances=[dict(asset='USDT',free='12',locked='3')]
        w.mask.setChecked(True);w.render()
        self.assertEqual(w.figures[0].text(),'••••')
        self.assertEqual(w.tbl.model().index(0,2).data(),'••••')
        w.mask.setChecked(False)
        self.assertEqual(w.figures[0].text(),'15.0000')
        w.close()
        self.assertIsNone(w.balances)

    def test_windows_update_only_on_certificate_error(self):
        url='https://api.github.com/repos/'+u.REPO+'/releases/latest'
        with patch.object(u.sys,'platform','win32'),patch.object(u.urllib.request,'urlopen') as net,patch.object(u,'windows_fetch',return_value=b'ok') as win:
            net.side_effect=u.urllib.error.URLError(u.ssl.SSLCertVerificationError())
            self.assertEqual(u.fetch(url,100),b'ok')
            win.assert_called_once_with(url,100,None)
            net.side_effect=u.urllib.error.URLError('timeout')
            with self.assertRaises(u.urllib.error.URLError):u.fetch(url,100)
            self.assertEqual(win.call_count,1)

    def test_windows_stream_rejects_errors_and_overflow(self):
        import io
        url='https://github.com/'+u.REPO+'/releases/download/v1/test'
        with patch.object(u.subprocess,'Popen') as popen,patch.object(u.subprocess,'CREATE_NO_WINDOW',0,create=True),patch.dict(u.os.environ,{'SystemRoot':'C:/Windows'}):
            proc=popen.return_value.__enter__.return_value
            proc.stdout=io.BytesIO(b'12345')
            with self.assertRaises(ValueError):u.windows_fetch(url,4,None)
            proc.stdout=io.BytesIO(b'1234')
            proc.wait.return_value=60
            with self.assertRaises(OSError):u.windows_fetch(url,4,None)
            proc.stdout=io.BytesIO(b'1234')
            proc.wait.return_value=0
            self.assertEqual(u.windows_fetch(url,4,None),b'1234')
            cmd=popen.call_args.args[0]
            self.assertNotIn('--insecure',cmd)
            self.assertEqual(cmd[cmd.index('--proto-redir')+1],'=https')
            with self.assertRaises(ValueError):u.windows_fetch('https://github.com.example.org/',4,None)

    def test_progress_stream(self):
        import io
        from unittest.mock import Mock
        for size in (0,400000,400001):
            stream=io.BytesIO(b'x'*400000)
            stream.headers={'Content-Length':str(size)}
            progress=Mock()
            with patch.object(u.urllib.request,'urlopen',return_value=stream):
                if size==400001:
                    with self.assertRaises(ValueError):u.fetch('https://example.org',500000,progress)
                else:
                    self.assertEqual(len(u.fetch('https://example.org',500000,progress)),400000)
                    progress.assert_called_with(400000,size)

    def test_card(self):
        import terminal as t
        app=t.QApplication.instance() or t.QApplication([])
        w=t.UpdateCard();w.setAttribute(t.Qt.WA_DontShowOnScreen)
        w.display(app.primaryScreen(),'vX','a','b','c',35)
        self.assertEqual(w.progress.value(),35)
        w.display(app.primaryScreen(),'vX','a','b','c',finish=True,error=True)
        self.assertFalse(w.active)
        self.assertEqual(w.progress.value(),0)
        w.hide()

class EntryTests(unittest.TestCase):
    def rows(self,winners,n=30):
        return [(f'X{i}USDT',1,0,0,.1,'İzle',0,0,2,
                 [[0,0,0,0,str(101 if j==4 and i<winners else 100),0,(j+1)*900000-1] for j in range(5)]) for i in range(n)]

    def test_scan_audit_counts_distinct_candles(self):
        import insights
        audit=insights.ScanAudit()
        self.assertIn('3 parite daha',audit.describe(self.rows(22,27),4501,record=True)[1])
        self.assertIn('19 gerekli',audit.describe(self.rows(18,31),4502,record=True)[1])
        self.assertEqual(audit.history,{5:1})
        self.assertTrue(audit.describe(self.rows(18),4503,record=True)[0])
        self.assertIn('1/96',audit.report(4504))
        self.assertIn('0/96',audit.report(4504+86400))
        self.assertFalse(audit.describe(self.rows(18),5401,record=True)[0])
        self.assertEqual(audit.history,{5:3})
        self.assertFalse(audit.describe([],5401)[0])

    def test_breadth(self):
        import core as c
        for n,w,passed in [(29,29,False),(30,17,False),(30,18,True),(31,18,False),(31,19,True)]:
            self.assertEqual(c.market_gate(self.rows(w,n),4501)[0],passed)
        self.assertFalse(c.market_gate(self.rows(30),5400)[0])
        rows=self.rows(30);rows[0]=rows[-1]
        self.assertFalse(c.market_gate(rows,4501)[0])
        rows=self.rows(30);rows[1][-1][1][4]='NaN'
        self.assertFalse(c.market_gate(rows,4501)[0])

    def test_weak_market_blocks_submit(self):
        import core as c,threading
        rows=self.rows(17)
        with patch.object(c.time,'time',return_value=4501),patch.object(c,'make_order') as make,patch.object(c,'signed') as api:
            self.assertIsNone(c.execute(None,rows[0],threading.Event(),universe=rows))
            self.assertIsNone(c.execute(None,rows[0],threading.Event()))
            make.assert_not_called();api.assert_not_called()

    def test_virtual_grid(self):
        import terminal as t
        app=t.QApplication.instance() or t.QApplication([])
        grid=t.table(['Parite','Fiyat'])
        t.fill(grid,[[('ABC',t.T),'1'],['DEF','2']])
        grid.selectRow(0)
        t.fill(grid,[['DEF','3'],['ABC','4']])
        self.assertEqual(grid.currentIndex().row(),1)
        self.assertEqual(grid.symbol(1),'ABC')
        grid.columns(['Durum'])
        t.fill(grid,[['Test']])
        self.assertEqual(grid.model().columnCount(),1)
        self.assertEqual(grid.symbol(0),'Test')
        grid.close()

class UniverseTests(unittest.TestCase):
    def sample(self,s,price=100,ratio=5,seconds=60):
        return (s,'USDT','Yukarı',price,1,60,ratio,.1,seconds,1000,1)

    def test_history_and_stale(self):
        import universe as u
        book=u.Universe()
        pairs={'XUSDT':'USDT','YTRY':'TRY'}
        for t,price in [(1,100),(601,110),(901,121)]:
            book.refresh(pairs,[self.sample('XUSDT',price)],{'XUSDT':t},t)
        x,y=book.snapshot
        self.assertAlmostEqual(x.five,10)
        self.assertAlmostEqual(x.fifteen,21)
        self.assertIsNone(y.tick)
        self.assertEqual(u.select(book.snapshot,group=5),[y])
        self.assertEqual(u.select(book.snapshot,group=1),[x])
        book.refresh(pairs,[self.sample('XUSDT')],{'XUSDT':1450},1450)
        self.assertIsNone(book.snapshot[0].fifteen)
        self.assertIsNone(book.snapshot[0].five)

    def test_best_pair_after_filtering(self):
        import universe as u
        x=u.Pair('XUSDT','X','USDT',self.sample('XUSDT'))
        y=u.Pair('XTRY','X','TRY',self.sample('XTRY',ratio=8))
        z=u.Pair('币安人生USDT','币安人生','USDT')
        self.assertEqual(u.select([x,y,z],unique=True),[y,z])
        self.assertEqual(u.select([x,y,z],'x','USDT',unique=True),[x])
        self.assertEqual(u.select([x,y,z],'币安'),[z])
        self.assertEqual(u.select([x,y,z],group=4,stars={'XTRY'}),[y])

    def test_no_new_data_requests(self):
        import core
        info=dict(symbols=[dict(symbol='XUSDT',baseAsset='X',quoteAsset='USDT',isSpotTradingAllowed=True,status='TRADING')])
        tick=dict(symbol='XUSDT',closeTime=100000,lastId=5,priceChangePercent='1',lastPrice='10',bidPrice='10',askPrice='10.01',count=100)
        with patch.object(core,'public',side_effect=[info,[tick]]) as api,patch.object(core.time,'time',return_value=100),patch.object(core,'motion',(0,{})):
            feed=core.Pulse();feed.updated=-1000
            result=feed.fetch()
            self.assertEqual(api.call_count,2)
            self.assertEqual(len(result[0]),11)
            self.assertEqual(result[0],feed.universe.snapshot[0].tick)

class PaperTests(unittest.TestCase):
    def sample(self,rsi=60,vol=2):
        return ('ABCUSDT',100,0,1,.1,'İzle',1,rsi,vol,0,0,0,[[0,0,0,0,100,0,1000]])

    def test_wait_for_next_snapshot(self):
        import lab
        l=lab.Lab()
        l.scan([self.sample()],1100)
        for ts,bid,ask in [(1100,100,100),(1150,90,100),(1170,101,100)]:
            l.pulse({'ABCUSDT':(ts,bid,ask)},ts+1)
            self.assertFalse(l.events)
        l.pulse({'ABCUSDT':(1200,99.9,100)},1201)
        self.assertEqual([bool(a['pos']) for a in l.accounts],[True,False,True,True,True])
        self.assertLess(l.accounts[0]['mark'],0)
        l.pulse({'ABCUSDT':(1350,105,105.1)},1351)
        a=l.accounts[0]
        self.assertAlmostEqual(a['net'],7*1.04*.9995*.999-7*1.001)
        self.assertEqual(a['wins'],1)
        l.pulse({'ABCUSDT':(1500,100,100)},1501)
        self.assertIsNone(a['pos'])

    def test_save_and_gap(self):
        import lab
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'lab.json'
            l=lab.Lab(p)
            l.scan([self.sample(66,3)],1050)
            l.pulse({'ABCUSDT':(1150,100,100)},1151)
            l=lab.Lab(p)
            self.assertEqual([bool(a['pos']) for a in l.accounts],[True,True,False,True,True])
            l.pulse({'ABCUSDT':(1250,90,91)},1251)
            a=l.accounts[0]
            self.assertLess(a['net'],-.7)
            self.assertAlmostEqual(a['dd'],-a['net']*100/30)
            self.assertEqual(lab.Lab(p).events,l.events)

    def test_no_lookahead_and_both_levels(self):
        import lab
        bars=[[i*lab.STEP,100,110,90,100,0,(i+1)*lab.STEP-1] for i in range(51)]
        def analyse(past):
            self.assertEqual(len(past),50)
            self.assertLess(past[-1][6],bars[50][0])
            return 'İzle',1,55,3
        l=lab.replay([('ABCUSDT',bars)],analyse)
        for a in l.accounts:
            self.assertEqual(a['closed'],1)
            self.assertLess(a['net'],-.14)
        self.assertEqual(l.events[0][2],'Stop')

    def test_trailing_uses_prior_peak(self):
        import lab
        book=lab.Lab();a=book.accounts[3]
        book.enter(3,a,lab.signal(self.sample()),100,1200)
        book.mark(3,a,1300,102,99,103,opening=100)
        self.assertEqual(a['closed'],0)
        book.mark(3,a,1400,101,101,102,opening=102)
        self.assertEqual(book.events[0][2],'İz stop')
        self.assertAlmostEqual(book.events[0][4],103*.99*(1-lab.SLIP))
        self.assertGreater(a['net'],0)

    def test_timed_exit_and_fixed_control(self):
        import lab
        book=lab.Lab()
        for i in (0,4):
            a=book.accounts[i]
            book.enter(i,a,lab.signal(self.sample()),100,1200)
            book.mark(i,a,1200+4*lab.STEP-1,100,100,100)
            self.assertEqual(a['closed'],0)
            book.mark(i,a,1200+4*lab.STEP,100,100,100)
        self.assertEqual(book.events[0][2],'Süre')
        self.assertIsNotNone(book.accounts[0]['pos'])
        self.assertIsNone(book.accounts[4]['pos'])

    def test_window_and_path(self):
        import pnl
        end=50*pnl.DAY
        for days in [1,7,30,None]:
            self.assertEqual(pnl.window_start(end,days),end-(days or 50)*pnl.DAY)
        self.assertEqual(pnl.realized_path([dict(events=[(3,1)]),dict(events=[(1,-4),(2,2)])]),[0,-4,-2,-1])
        with self.assertRaises(ValueError):pnl.window_start(end,2)

    def test_no_exchange_access(self):
        import lab,ast
        tree=ast.parse(Path(lab.__file__).read_text('utf8'))
        imports=[alias.name for node in ast.walk(tree) if isinstance(node,(ast.Import,ast.ImportFrom)) for alias in node.names]
        self.assertEqual(imports,['json'])

class Tests(unittest.TestCase):
    def test_session_period_and_fee(self):
        import pnl as p
        buy=dict(id=1,time=10,isBuyer=True,qty='2',price='2',quoteQty='4',commission='0.02',commissionAsset='USDT')
        sell=dict(buy,id=2,time=20,isBuyer=False,qty='1',price='3',quoteQty='3')
        now=p.DAY+30
        item=p.calculate('ABCUSDT',[buy,sell],now,p.D(3),True,15)
        self.assertEqual(item['net'],p.D('0.97'))
        self.assertEqual(p.calculate('ABCUSDT',[buy,sell],now,p.D(3),True)['net'],0)
        exits=[dict(side='SELL',origQty='1',executedQty='0')]*2
        self.assertTrue(p.match_exit(item,exits,p.D(1)))
        data=(now,[item],[])
        self.assertEqual(p.totals(data,{'ABCUSDT':p.D('1.5')}),(p.D('0.97'),p.D('-0.51'),p.D('0.46')))
        self.assertIsNone(p.totals(data,{}))
        self.assertIsNone(p.totals((now,[item],['missing'])))
        self.assertEqual(p.totals((now,[],[])),(0,0,0))

    def test_session_lifetime(self):
        import continuity as c,json
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            plan=folder/'missing'
            self.assertEqual(c.begin(folder,plan,10),10)
            self.assertEqual(c.begin(folder,plan,20),10)
            c.save(folder,10,22,(1,2,3))
            self.assertEqual(json.loads((folder/'oturumlar.jsonl').read_text())['end'],22)
            self.assertEqual(c.begin(folder,plan,30),30)

    def test_session_header(self):
        import terminal as t,sys
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal();w.timer.stop()
            w.period=(w.started,[dict(active=False,net=t.C.D('1.2'))],[])
            w.cfg['hide']=False;w.draw_session()
            self.assertEqual(w.amounts[-1].text(),'+1.2000')
            w.cfg['hide']=True;w.draw_session()
            self.assertEqual(w.amounts[-1].text(),'••••')
            w.period=(w.started-125000,[],[]);w.draw_session()
            self.assertIsNone(w.snapshot)
            w.installed=True;w.close()
            self.assertTrue(w.isMinimized())
            w.installed=False;w.close()

    def test_alert_queue(self):
        import terminal as t, queue
        app=t.QApplication.instance() or t.QApplication([])
        owner=t.QWidget()
        owner.cfg={}
        bus=queue.Queue()
        send=t.TradeBus(bus).put
        def order(i,side,status,kind):
            return dict(orderId=i,side=side,symbol='ABCUSDT',status=status,type=kind,executedQty='123.456',cummulativeQuoteQty='7.01')
        orders=[order(1,'BUY','FILLED','LIMIT'),order(2,'SELL','PARTIALLY_FILLED','LIMIT_MAKER'),order(3,'SELL','NEW','STOP_LOSS')]
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'seen.txt'
            alerts=t.FillAlerts(owner,path)
            with patch.object(t.C,'signed',side_effect=orders):
                self.assertEqual(t.C.status(None,('ABCUSDT',[1,2,3]),send),'Açık')
            self.assertEqual(bus.qsize(),1)
            kind,buy,_=bus.get()
            self.assertEqual(kind,'fill')
            alerts.receive(buy)
            alerts.receive(buy)
            self.assertTrue(alerts.popup.isVisible())
            self.assertFalse(alerts.pending)
            alerts.receive(order(2,'SELL','FILLED','LIMIT_MAKER'))
            self.assertEqual(len(alerts.pending),1)
            owner.cfg['hide']=True
            alerts.advance()
            text=' '.join(x.text() for x in alerts.popup.findChildren(t.QLabel))
            self.assertIn('Satış gerçekleşti',text)
            self.assertNotIn('123.456',text)
            alerts.clear()
            restored=t.FillAlerts(owner,path)
            restored.receive(buy)
            self.assertIsNone(restored.popup)
            owner.cfg['alerts']=False
            restored.receive(order(4,'BUY','FILLED','LIMIT'))
            self.assertIsNone(restored.popup)

    def test_spot_report(self):
        import core as c
        with patch.object(c,'check',return_value=(c.D('0'),c.D('2'))),patch.object(c,'signed') as api:
            api.return_value=dict(total=1,rows=[dict(asset='USDT',totalAmount='60',autoSubscribe=True)])
            msg=c.balance_report(None,'7')
            self.assertIn('Eksik 7.02',msg)
            self.assertIn('Otomatik abonelik açık',msg)
            api.assert_called_once_with(None,'earnUSDT',asset='USDT')
            api.side_effect=ValueError()
            self.assertIn('Earn bakiyesi doğrulanamadı',c.balance_report(None,'7'))

    def test_progress(self):
        for done,percent,left in [('0',0,'1.2'),('0.30',25,'0.9'),('1.2',100,'0')]:
            p,total,filled,remaining=progress(dict(origQty='1.20',executedQty=done))
            self.assertEqual((p,total,remaining),(percent,'1.2',left))
        self.assertIsNone(progress(dict(origQty='0',executedQty='3'))[0])

    def test_update(self):
        name='CODEGA-RADAR-BOT-2.10.0.exe'
        key=Ed25519PrivateKey.generate()
        data=b'test'
        sig=key.sign(u.payload(name,data))
        info=b'{"tag_name":"v2.10.0"}'
        with TemporaryDirectory() as temp, patch.object(u,'PUBLIC',key.public_key().public_bytes_raw().hex()):
            directory=Path(temp)
            with patch.object(u,'fetch',side_effect=[info,sig,data+b'!']):
                with self.assertRaises(InvalidSignature):
                    u.check(directory,'2.9.0')
                self.assertFalse(list(directory.iterdir()))
            with patch.object(u,'fetch',side_effect=[info,sig,data]):
                path,_=u.check(directory,'2.9.0')
                self.assertEqual(path.read_bytes(),data)
                self.assertEqual(u.cached(directory,'2.9.0'),(path,sig))
                path.write_bytes(b'changed')
                self.assertIsNone(u.cached(directory,'2.9.0'))
                with self.assertRaises(InvalidSignature):
                    u.launch((path,sig),'unused')
            for tag in [info,b'{"tag_name":"v3.0.0","prerelease":true}',b'{"tag_name":"v1.1.0"}']:
                with patch.object(u,'fetch',side_effect=[tag]):
                    self.assertIsNone(u.check(directory,'2.10.0'))
            with self.assertRaises(InvalidSignature):
                u.verify('another.exe',data,sig)

    def test_speed(self):
        import core as c
        with patch.object(c,'motion',(0,{})):
            pool=[(100-i,str(i)) for i in range(60)]
            c.measure_speed([('49','USDT','Up',1,1,80,4,.01,60),
                             ('50','USDT','Down',1,-5,1,5,.01,60)])
            self.assertEqual(c.shortlist(pool,40),pool[:40]+[pool[49]])
            with patch.object(c.time,'monotonic',return_value=c.motion[0]+91):
                self.assertEqual(c.shortlist(pool,40),pool[:40])

    def test_tabs(self):
        import terminal as t
        import sys
        app=t.QApplication.instance() or t.QApplication([])
        with patch.object(sys,'argv',['radar','--test']),patch.object(t.C,'legacy',return_value=False),patch.object(t.Terminal,'orderread',lambda self:None):
            w=t.Terminal()
            w.timer.stop()
            def fake(kind,fn):
                if kind in ('orders','history'):
                    w.bus.put((kind,fn(),0))
            w.launch=fake
            w.tab(0)
            w.step();w.step()
            self.assertIn('2 açık emir',w.openbtn.text())
            w.tab(3);w.ordermode.setCurrentIndex(1)
            w.step();w.step()
            self.assertIn('Son 50',w.orderStatus.text())
            self.assertIn('2 açık emir',w.windowTitle())
            w.tab(1);w.nextopen=0;w.step()
            self.assertEqual(w.bus.get()[0],'orders')
            w.openstamp=t.time.monotonic()-45;w.step()
            self.assertIn('eski',w.openbtn.text())
            w.showopen();w.step();w.step()
            self.assertEqual(len(w.ordersData),2)
            w.mode.setCurrentIndex(4)
            w.mov=[('TEST','USDT','Up',1,3,90,4,.01,55,123,10)]
            w.paintstrategy()
            self.assertEqual(w.candidates.rowCount(),1)
            w.order=dict(symbol='TESTUSDT',workingPrice='10',pendingAbovePrice='11',pendingBelowStopPrice='9')
            w.choose('TESTUSDT')
            self.assertEqual(w.chart.levels,(9,10,11))
            w.choose('OTHERUSDT')
            self.assertIsNone(w.chart.levels)
            self.assertFalse(w.pick.isHidden())
            w.pick.click()
            self.assertEqual(w.selected,'TESTUSDT')
            w.frames['1h'].click()
            self.assertEqual(w.inter.currentText(),'1h')
            w.order={}
            w.orderdisplay()
            self.assertIsNone(w.chart.levels)
            self.assertTrue(w.rangebar.isHidden())
            w.close()

    def test_report(self):
        from pnl import calculate,D,DAY
        buy=dict(id=1,time=100,isBuyer=True,qty='11',price='2',quoteQty='22',commission='1',commissionAsset='ABC')
        sell=dict(id=2,time=110,isBuyer=False,qty='5',price='3',quoteQty='15',commission='0.1',commissionAsset='USDT')
        item=calculate('ABCUSDT',[sell,buy],DAY+100,D('2'),True)
        self.assertEqual(item['fees'],D('0.1'))
        self.assertEqual(item['net'],D('3.9'))
        self.assertEqual(item['qty'],5)
        self.assertEqual(item['mark'],-1)
        self.assertEqual(item['spent'],0)
        self.assertIsNone(calculate('ABCUSDT',[sell,buy],DAY+110,None,False))
        last=dict(sell,id=3,time=120,price='1',quoteQty='5')
        closed=calculate('ABCUSDT',[buy,sell,last],DAY,None,False)
        self.assertEqual(closed['net'],D('-2.2'))
        self.assertEqual(closed['fees'],D('2.2'))
        self.assertEqual(closed['qty'],0)
        self.assertIsNone(closed['mark'])
        with self.assertRaises(ValueError):
            calculate('ABCUSDT',[sell],DAY,None,False)
        with self.assertRaises(ValueError):
            calculate('ABCUSDT',[dict(buy,commissionAsset='BNB')],DAY,None,True)

    def test_balance_threshold(self):
        import core as c
        rights=dict(enableWithdrawals=False,ipRestrict=True,enableReading=True,enableSpotAndMarginTrading=True)
        account=dict(canTrade=True,balances=[dict(asset='USDT',free='7.29')])
        with patch.object(c,'signed',side_effect=lambda keys,path: rights if path=='permissions' else account):
            self.assertEqual(c.check(None),c.D('7.29'))
            self.assertEqual(c.check(None,'7.00'),c.D('7.29'))
            with self.assertRaises(ValueError):c.check(None,'7.49')
            for amount in ('6.00','6.50','7.00','7.49'):
                required=c.D(amount)+c.D('0.02')
                account['balances'][0]['free']=str(required)
                self.assertEqual(c.check(None,amount),required)
                account['balances'][0]['free']=str(required-c.D('0.00000001'))
                with self.assertRaises(ValueError):c.check(None,amount)
                self.assertEqual(c.check(None),required-c.D('0.00000001'))
            rights['enableWithdrawals']=True
            with self.assertRaises(ValueError):c.check(None,'6.00')

    def test_pause_is_explicit_and_does_not_skip_log_failure(self):
        import core as c
        with patch.object(c,'stop_window',return_value=(2,2000000000)):
            for value in [None,True,0,'false']:
                with self.assertRaises(ValueError):c.require_entry(pause_enabled=value)
            c.require_entry(pause_enabled=False)
        with patch.object(c,'stop_window',side_effect=OSError()):
            with self.assertRaises(ValueError):c.require_entry(pause_enabled=False)

    def test_pause_option_reaches_submission_guard(self):
        import core as c,threading
        row=('ABCUSDT',1,0,1,.01,'İzle',[[0]*6+[int(c.time.time()*1000)-500]])
        with TemporaryDirectory() as tmp,patch.object(c,'lock',Path(tmp)/'plan'),patch.object(c,'stop_window',return_value=(2,2000000000)),patch.object(c,'log'),patch.object(c,'market_gate',return_value=(True,'')),patch.object(c,'make_order',return_value=dict(symbol='ABCUSDT')),patch.object(c,'check') as check,patch.object(c,'signed',side_effect=[[],[],dict(orders=[dict(orderId=i) for i in range(3)])]) as req:
            with self.assertRaises(ValueError):c.execute(None,row,threading.Event(),universe=[row])
            self.assertFalse(c.lock.exists())
            self.assertEqual(c.execute(None,row,threading.Event(),universe=[row],pause_enabled=False),('ABCUSDT',[0,1,2]))
            self.assertEqual(check.call_count,2)
            self.assertEqual(req.call_count,3)

    def test_menu_navigation_during_session(self):
        import terminal as t,sys
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'vault',Path(tmp)/'dummy'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']),patch.object(t.C,'stop_window',return_value=(2,2000000000)),patch.object(t.C,'trade') as trade,patch.object(t.C,'signed') as request:
            t.C.vault.touch()
            w=t.Terminal();w.timer.stop();w.tab(0)
            w.setAttribute(t.Qt.WA_DontShowOnScreen)
            w.resize(1280,720);w.show()
            w.loopmode.setChecked(True);w.trading=True;w.guard()
            self.assertTrue(w.locknote.isVisible())
            self.assertTrue(w.budgetbtn.isEnabled())
            w.budgetbtn.click();app.processEvents()
            self.assertTrue(w.budgetpanel.isVisible())
            self.assertFalse(w.orders.isVisible())
            for field in (w.pausebox,w.loopmode,w.netexit,w.amount,w.orders):
                self.assertFalse(field.isEnabled())
            w.pausebox.click()
            self.assertTrue(w.pause_enabled)
            bar=w.stack.currentWidget().verticalScrollBar()
            self.assertTrue(w.morebtn.isVisible())
            w.morebtn.click()
            self.assertGreater(bar.value(),0)
            bar.setValue(bar.maximum());w.morebtn.click()
            self.assertEqual(bar.value(),0)
            w.budgetbtn.click()
            self.assertTrue(w.budgetpanel.isHidden())
            w.trading=False;w.guard();w.loopmode.setChecked(False)
            w.budgetbtn.click()
            self.assertTrue(w.orders.isVisible())
            self.assertTrue(w.locknote.isHidden())
            trade.assert_not_called();request.assert_not_called()
            w.hide();w.deleteLater()

    def test_pause_ui_confirm_cancel_reset(self):
        import terminal as t,sys
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'vault',Path(tmp)/'dummy'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']),patch.object(t.C,'stop_window',return_value=(2,2000000000)),patch.object(t.C,'trade') as trade,patch.object(t.C,'signed') as request:
            t.C.vault.touch()
            w=t.Terminal();w.timer.stop();w.tab(0)
            self.assertTrue(w.pausebox.isChecked())
            self.assertTrue(w.accept.isHidden())
            with patch.object(t.QMessageBox,'question',side_effect=[t.QMessageBox.No,t.QMessageBox.Yes]):
                w.pausebox.click()
                self.assertTrue(w.pause_enabled)
                w.pausebox.click()
            self.assertFalse(w.pause_enabled)
            self.assertFalse(w.accept.isHidden())
            self.assertIn('Mola kapalı',w.accept.text())
            self.assertFalse(w.trading)
            w.trading=True;w.guard()
            self.assertFalse(w.pausebox.isEnabled())
            w.bus.put(('done','',0))
            with patch.object(w,'launch'):w.step()
            self.assertTrue(w.pausebox.isChecked())
            self.assertTrue(w.accept.isHidden())
            trade.assert_not_called()
            request.assert_not_called()
            w.deleteLater()

    def test_pause_session_passed_to_worker(self):
        import core as c,threading,queue
        row=('ABCUSDT',1,0,1,.01,'İzle',[[0]*6+[899999]])
        with TemporaryDirectory() as tmp,patch.object(c,'lock',Path(tmp)/'x'),patch.object(c,'stop_window',return_value=(2,2000000000)),patch.object(c,'check',return_value=10),patch.object(c,'market_gate',return_value=(True,'')),patch.object(c,'scan',return_value=(30,[row])),patch.object(c,'ranked_signals',return_value=[row]),patch.object(c,'execute',side_effect=ValueError('exit')) as execute:
            c.trade(None,threading.Event(),queue.Queue(),continuous=True)
            execute.assert_not_called()
            c.trade(None,threading.Event(),queue.Queue(),continuous=True,pause_enabled=False)
            self.assertIs(execute.call_args.kwargs['pause_enabled'],False)

    def test_stop_window(self):
        import core as c
        with TemporaryDirectory() as folder,patch.object(c,'folder',Path(folder)):
            self.assertEqual(c.stop_window(),(0,0))
            journal=Path(folder)/'islemler.txt'
            journal.write_text('2025-01-01 10:00:00 ONEUSDT Stop\n2025-01-01 11:00:00 TWOUSDT Stop (ok)\n2025-01-01 12:00:00 XYZUSDT Hedef',encoding='utf8')
            until=c.time.mktime(c.time.strptime('2025-01-02 10:00:00','%Y-%m-%d %H:%M:%S'))
            self.assertEqual(c.stop_window(until-1),(2,until))
            self.assertEqual(c.stop_window(until),(1,0))
            with patch.object(c.time,'time',return_value=until-1),patch.object(c,'signed') as request:
                with self.assertRaises(ValueError):c.require_entry()
                request.assert_not_called()

    def test_shared_exit_quantity(self):
        import pnl
        legs=[dict(side='SELL',origQty='9',executedQty='0')]*2
        item=dict(qty=pnl.D(10),mark=pnl.D('-1'))
        self.assertTrue(pnl.match_exit(item,legs,pnl.D('9')))
        self.assertEqual(item['mark'],pnl.D('-0.9'))
        self.assertFalse(pnl.match_exit(item,legs,pnl.D('8')))
        self.assertIsNone(item['mark'])

    def test_simple_view_and_no_key(self):
        import sys
        import terminal as t
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as folder,patch.object(t.C,'folder',Path(folder)),patch.object(t.C,'vault',Path(folder)/'missing'),patch.object(t.C,'lock',Path(folder)/'none'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal()
            w.timer.stop()
            self.assertFalse(w.orbit.isHidden())
            w.simple.click()
            self.assertTrue(w.orbit.isHidden())
            w.testmode=False
            w.tab(0)
            self.assertTrue(w.accept.isHidden())
            w.openbtn.click()
            self.assertEqual(w.stack.currentIndex(),2)
            w.close()

    def test_orderbook(self):
        import insights as m
        D=m.D
        asks=[(D('2'),D('2')),(D('3'),D('2'))]
        self.assertEqual(m.impact(asks,'7'),(D(7)/3,(D(7)/3/2-1)*100))
        self.assertEqual(m.impact(asks,'2'),(D(2),D(0)))
        self.assertIsNone(m.impact(asks,'11'))
        self.assertTrue(m.percent(D('.00003')).startswith('<'))
        for raw in [dict(bids=[],asks=[]),dict(bids=[['3','1']],asks=[['2','1']])]:
            with patch.object(m.C,'get',return_value=raw):
                with self.assertRaises(ValueError):m.depth('TESTUSDT')

    def test_insight_thresholds(self):
        import insights as m
        def metrics(move,rsi,vol,spread):
            return [r[2] for r in m.checks(('TEST',0,3,('',move,rsi,vol,2,1)),spread)]
        self.assertEqual(metrics(3,50,1.5,m.D('.15')),[True]*5)
        self.assertEqual(metrics(0,70,1.4,m.D('.151')),[True,False,False,False,False])
        self.assertIsNone(metrics(1,60,2,None)[-1])

    def test_resume_never_submits(self):
        import terminal as t, queue, threading, json
        plan={'symbol':'TESTUSDT','listClientOrderId':'ARtest'}
        group=dict(plan,orders=[dict(symbol='TESTUSDT',orderId=i) for i in range(3)])
        with TemporaryDirectory() as tmp,patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'signed',return_value=group) as req,patch.object(t.C,'log') as log,patch.object(t.C,'status',side_effect=['Açık','Hedef']):
            t.C.lock.write_text(json.dumps(plan))
            stop=threading.Event()
            with patch.object(stop,'wait',return_value=False):
                t.resume(None,queue.Queue(),stop)
            self.assertFalse(t.C.lock.exists())
            self.assertEqual(req.call_count,1)
            req.assert_called_with(None,'orderList',origClientOrderId='ARtest')
            log.assert_called_once()
            t.C.lock.write_text(json.dumps(plan))
            group['listClientOrderId']='wrong'
            with self.assertRaises(ValueError):t.resume(None,queue.Queue(),stop)
            self.assertTrue(t.C.lock.exists())

    def test_handoff_while_tracking(self):
        import terminal as t,sys
        from unittest.mock import MagicMock
        app=t.QApplication.instance() or t.QApplication([])
        with TemporaryDirectory() as tmp,patch.object(t.C,'folder',Path(tmp)),patch.object(t.C,'lock',Path(tmp)/'plan'),patch.object(t.C,'legacy',return_value=False),patch.object(sys,'argv',['app','--test']):
            w=t.Terminal();w.timer.stop();w.testmode=False
            w.trading=True;w.pending=('file','sig');t.C.lock.write_text('{}')
            with patch.object(sys,'frozen',True,create=True),patch.object(t.updater,'launch') as launch:
                with t.C.transition:
                    w.updates(1)
                    launch.assert_not_called()
                w.updates(2)
                launch.assert_called_once()
                self.assertTrue(t.C.transition.locked())
                launch.return_value.poll.return_value=2
                w.updates(3)
                self.assertFalse(t.C.transition.locked())
                self.assertTrue(w.trading)
                self.assertFalse(w.stop.is_set())
                self.assertTrue(t.C.lock.exists())
            w.trading=False;w.close()

if __name__=='__main__':
    unittest.main()
