import unittest
import replay
import paper_filter as pf
import opportunity as op


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.sim = op.Opportunities()

    def tick(self,t,prices,signals=()):
        rows = [(s,'USDT','Yukarı',prices[s],.5,60,4,.1,50) for s in signals]
        quotes = {s:(t,p*.9995,p*1.0005) for s,p in prices.items()}
        self.sim.pulse(rows,quotes,t)

    def opened(self):
        self.tick(100000,{'A':10},'A')
        self.tick(115000,{'A':10,'B':20},'B')

    def test_momentum_fill_waits_for_next_open(self):
        self.opened()
        book=self.sim.books[3]
        pos=book['pos']['A']
        pos.update(peak=10.2,bid=10.19,down=1)
        self.sim.exit(3,book,'A',200000,10.18,10.17,10.19,10.19,open_time=120000)
        self.assertTrue(pos['exit_next'])
        self.assertEqual(book['closed'],0)
        self.sim.exit(3,book,'A',300000,10.4,9.9,10.5,10.0,open_time=200001)
        self.assertEqual(book['closed'],1)
        self.assertAlmostEqual(self.sim.events[0][5],10.0*(1-op.SLIP))

    def test_missing_quote_freezes_second_entry(self):
        self.opened()
        self.tick(130000,{'B':20})
        self.assertEqual(set(self.sim.books[1]['pos']),{'A'})
        self.assertIn(1,self.sim.paused)
        self.tick(145000,{'A':9})
        self.assertFalse(self.sim.books[1]['pos'])
        self.assertNotIn(1,self.sim.paused)

    def test_missing_quotes_expire_pending(self):
        self.tick(100000,{'A':10},'A')
        self.sim.pulse([],{},110000)
        self.tick(120000,{'A':10})
        self.assertFalse(self.sim.events)

    def test_bad_ledger_preserved(self):
        import tempfile, json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'paper.json'
            self.sim=op.Opportunities(path)
            self.opened()
            clean=json.loads(path.read_text('utf8'))
            for key in ('net','fees'):
                data=json.loads(json.dumps(clean))
                data['books'][0][key]+=1
                bad=json.dumps(data)
                path.write_text(bad,'utf8')
                recovered=op.Opportunities(path)
                recovered.save()
                self.assertTrue(recovered.error)
                self.assertEqual(path.read_text('utf8'),bad)
            clean['events'][0][-1]='bad'
            with self.assertRaises(TypeError):
                op.assert_valid(clean)

    def test_rotation_threshold_and_next_symbol(self):
        self.opened()
        t=115000+op.HOLD
        a=self.sim.books[op.ROTATE]
        self.tick(t-1,{'A':10.06})
        self.assertIn('A',a['pos'])
        self.tick(t,{'A':10.04})
        self.assertIn('A',a['pos'])
        self.tick(t+15000,{'A':10.06,'B':20},'AB')
        self.assertEqual(a['timed'],1)
        self.assertGreaterEqual(a['timed_net'],7.007*.001)
        self.assertFalse(a['pos'])
        self.assertIn('A',self.sim.books[0]['pos'])
        self.tick(t+30000,{'A':10.06,'B':20})
        self.assertEqual(list(a['pos']),['B'])

    def test_rotation_stop_preserved(self):
        self.opened()
        self.tick(115000+op.HOLD,{'A':9})
        a=self.sim.books[op.ROTATE]
        self.assertEqual((a['closed'],a['timed']),(1,0))
        self.assertLess(a['net'],0)

    def test_rotation_uses_open_not_later_close(self):
        self.opened()
        t=115000+op.HOLD
        a=self.sim.books[op.ROTATE]
        self.sim.exit(op.ROTATE,a,'A',t+899999,10.06,10,10.06,10,open_time=t)
        self.assertIn('A',a['pos'])
        self.sim.exit(op.ROTATE,a,'A',t+1799999,9,9,10.06,10.06,open_time=t+900000)
        self.assertEqual(a['timed'],1)

    def test_rotation_restart_and_migration(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'paper.json'
            self.sim=op.Opportunities(p)
            self.opened()
            self.sim=op.Opportunities(p)
            self.assertEqual(self.sim.books[op.ROTATE]['pos']['A']['opened'],115000)
            old=json.loads(p.read_text('utf8'))
            old['version']=2
            old['books'].pop()
            for a in old['books']:
                for k in ('timed','timed_net','rest'):del a[k]
                for pos in a['pos'].values():del pos['opened']
            p.write_text(json.dumps(old),'utf8')
            migrated=op.Opportunities(p)
            self.assertFalse(migrated.error)
            self.assertIn('A',migrated.books[0]['pos'])
            self.assertFalse(migrated.books[op.ROTATE]['pos'])

    def test_no_slot_reuse_in_same_batch(self):
        self.opened()
        self.tick(130000,{'A':11,'B':20})
        self.assertFalse(self.sim.books[0]['pos'])
        self.assertTrue(self.sim.books[1]['pos']['B']['blocked'])
        self.tick(145000,{'B':18})
        a = self.sim.books[1]
        self.assertEqual(a['matched'],1)
        self.assertAlmostEqual(a['avoided'],self.sim.books[0]['net']-a['net'])
        self.assertEqual(a['missed'],0)

    def test_matched_winner(self):
        self.opened()
        self.tick(130000,{'A':10,'B':20})
        self.tick(145000,{'B':21})
        a = self.sim.books[1]
        self.assertGreater(a['missed'],0)
        self.assertAlmostEqual(a['missed'],a['net'])
        self.assertGreater(a['fees'],a['closed_fees'])

    def test_stop_lock_not_a_missed_slot(self):
        self.opened()
        self.sim.books[0]['stops'] = [90000,95000]
        self.tick(130000,{'A':10,'B':20})
        self.assertFalse(self.sim.books[1]['pos']['B']['blocked'])

    def test_gap_costs_without_signals(self):
        self.opened()
        self.tick(130000,{'A':9})
        a = self.sim.books[0]
        qty = 7/(10*1.0005*1.0005)
        self.assertAlmostEqual(a['gross'],-qty)
        self.assertAlmostEqual(a['net'],9*.9995*.9995*.999*qty-7.007)
        self.assertAlmostEqual(a['net'],a['gross']-a['spread_cost']-a['slippage']-a['closed_fees'])

    def test_gap_breaks_down_sequence(self):
        self.opened()
        self.tick(130000,{'A':10.2})
        self.tick(145000,{'A':10.19})
        self.tick(300000,{'A':10.18})
        self.assertEqual(self.sim.books[3]['pos']['A']['down'],0)
        self.tick(315000,{'A':10.1})
        self.assertGreater(self.sim.books[3]['giveback'],0)

    def test_collision_stop_first(self):
        self.opened()
        a = self.sim.books[0]
        self.sim.exit(0,a,'A',140000,10,9,12,10)
        self.assertLess(a['net'],0)
        self.assertEqual(a['giveback'],0)

    def test_open_precedes_low(self):
        self.opened()
        a = self.sim.books[0]
        self.sim.exit(0,a,'A',140000,10,9,12,11)
        self.assertGreater(a['net'],0)

    def test_no_expired_signal(self):
        self.tick(100000,{'A':10},'A')
        self.sim.pulse([],{'A':(185000,10,10)},200000)
        self.assertFalse(self.sim.events)

    def test_bad_quote(self):
        for q in [(),(1,0,1),(1,1,float('nan')),(1,2,1),(1,1,'2')]:
            self.assertFalse(op.valid(q,1))


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.bars = [[j*replay.BAR,10,11,9,10,1,(j+1)*replay.BAR-1,1,20]
                     for j in range(3000)]
        self.data = {'AUSDT':self.bars}

    def test_bad_data(self):
        replay.validate(self.data)
        for i,v in [(0,0),(1,float('nan')),(2,8),(6,0),(8,-1)]:
            old = self.bars[30][i]
            self.bars[30][i] = v
            with self.assertRaises(ValueError):
                replay.validate(self.data)
            self.bars[30][i] = old

    def test_prefix_invariance_and_stress(self):
        self.bars[119][4] = self.bars[120][1] = 10.1
        self.bars[119][8] = 60
        signals = replay.candidates(self.data,120)
        self.assertEqual(len(signals),1)
        rows = replay.replay(self.data,(120,121))
        self.assertEqual(rows[0]['closed'],1)
        self.assertGreater(rows[0]['total'],replay.replay(self.data,(120,121),.001)[0]['total'])
        self.bars[121][4] = 11
        self.assertEqual(replay.replay(self.data,(120,121)),rows)
        self.bars[120][4] = 9
        self.assertEqual(replay.candidates(self.data,120),signals)

    def test_delayed_entry(self):
        self.bars[119][4] = self.bars[121][1] = 10.1
        self.bars[119][8] = 60
        self.assertEqual(replay.replay(self.data,(120,121),delay=1)[0]['closed'],0)
        self.assertEqual(replay.replay(self.data,(120,122),delay=1)[0]['closed'],1)
        self.bars[121][1] = 11
        self.assertEqual(replay.replay(self.data,(120,122),delay=1)[0]['closed'],0)

    def test_cash_baseline(self):
        rows = [dict(total=x,model=str(x)) for x in (-1,0)]
        self.assertEqual(replay.select(rows),'Nakit')
        self.assertEqual(replay.select(rows+[dict(total=1,model='A')]),'A')


    def test_hurdle_includes_all_costs(self):
        buy = 1.0005*1.0005*1.001
        sale = (1+replay.hurdle(.0005)/100)*.9995*.9995*.999
        self.assertAlmostEqual(sale/buy,1.001)

    def test_cost_and_fade(self):
        b = self.bars[119]
        b[4] = 10.5
        signal = ('AUSDT',b[6],10.5,.4,4)
        self.assertEqual(replay.screen(signal,b,.0005),'cost')
        signal = (*signal[:3],1,4)
        self.assertEqual(replay.screen(signal,b,.0005),'keep')
        b[2] = 12
        self.assertEqual(replay.screen(signal,b,.0005),'fade')
        with self.assertRaises(ValueError):
            replay.screen(signal,self.bars[120],.0005)

    def test_delayed_filter_uses_old_bar(self):
        self.bars[119][4] = self.bars[121][1] = 10.5
        self.bars[119][8] = 60
        row = replay.replay(self.data,(120,122),delay=1,filtered=True)[3]
        self.assertEqual((row['keep'],row['closed']),(1,1))
        self.bars[120][2] = 150
        self.assertEqual(replay.replay(self.data,(120,122),delay=1,filtered=True)[3],row)

    def test_forward_rejects_prior_history(self):
        import tempfile, gzip, json
        with tempfile.TemporaryDirectory() as folder:
            path = folder+'/archive.gz'
            with gzip.open(path,'wt') as f:
                json.dump(self.data,f)
            with self.assertRaises(ValueError):
                list(pf.experiment([path],forward=True))

    def test_paired_report_and_drag(self):
        self.bars[119][4] = self.bars[120][1] = 10.5
        self.bars[119][8] = 60
        rows = [('day',*x) for x in pf.compare(self.data,(120,122))]
        self.assertIn('Kaymanın tek başına',pf.report(rows,False))
        a = rows[0][3]
        self.assertEqual(a['closed'],1)
        qty = 7/(10.5*1.0005**2)
        bid = 10.5*1.0005**2*.98
        stressed = qty*(bid*.999*.999-10.5*1.0005*1.001*1.001)
        self.assertAlmostEqual(a['net']-pf.fixed_drag(a),stressed)


    def test_cache_equals_independent_runs(self):
        self.bars[119][4] = self.bars[120][1] = 10.5
        self.bars[119][8] = 60
        for (title,slip,delay),(name,b,t) in zip(pf.SCENARIOS,pf.compare(self.data,(120,150))):
            self.assertEqual(title,name)
            for filtered,actual in [(False,b),(True,t)]:
                self.assertEqual(replay.replay(self.data,(120,150),slip,delay=delay,filtered=filtered)[3],actual)


class BreadthTests(unittest.TestCase):
    def fixture(self):
        data = {}
        for i in range(30):
            bars = []
            for j in range(124):
                t = (j+100)*replay.BAR
                price = 101 if j==119 and i<18 else 100
                bars.append([t,100,101,99,price,0,t+replay.BAR-1,0,
                             100 if j==119 and i==0 else 30])
            data[str(i)+'USDT'] = bars
        return data

    def test_boundary_and_causality(self):
        data = self.fixture()
        raw, gated = replay.breadth_frames(data,120)
        self.assertTrue(raw)
        self.assertEqual(raw,gated)
        data['0USDT'][120][4] = 99
        self.assertEqual((raw,gated),replay.breadth_frames(data,120))
        data['17USDT'][119][4] = 100
        self.assertEqual((raw,[]),replay.breadth_frames(data,120))

    def test_reject_missing_and_misaligned(self):
        data = self.fixture()
        data['0USDT'][121][0] += 1
        with self.assertRaises(ValueError):list(replay.breadth_audit(data))
        del data['0USDT']
        with self.assertRaises(ValueError):list(replay.breadth_audit(data))

    def test_exit_comparison_same_budget(self):
        rows=list(replay.breadth_audit(self.fixture(),exits=True))
        self.assertEqual(len(rows),12)
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual((a['model'],b['model']),(op.MODES[1][0],op.MODES[3][0]))
            self.assertEqual(op.MODES[1][1:3],op.MODES[3][1:3])
            self.assertEqual(a['gated'],b['gated'])
            self.assertEqual(a['scenario'],b['scenario'])

    def test_paired_when_no_signal_is_excluded(self):
        rows = list(replay.breadth_audit(self.fixture()))
        self.assertEqual(len(rows),6)
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a['signals'],1)
            self.assertEqual(a['total'],b['total'])
