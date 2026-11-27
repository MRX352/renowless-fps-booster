import tempfile
import unittest
from pathlib import Path
import psutil
from engine import Engine, HIGH_PERFORMANCE
from benchmark import analyze_csv

class Proc:
    def __init__(self,pid): self.pid=pid; self.created=1; self.value=32
    def create_time(self): return self.created
    def name(self): return 'game.exe'
    def is_running(self): return True
class Backend:
    def __init__(self): self.procs={10:Proc(10),11:Proc(11)}; self.plan='balanced'; self.mode=None; self.fail=False
    def process(self,pid):
        if pid not in self.procs: raise psutil.NoSuchProcess(pid)
        return self.procs[pid]
    def eligible(self,p): return True
    def priority(self,p): return p.value
    def set_priority(self,p,v): p.value=v
    def above(self): return 32768
    def high(self): return 128
    def below(self): return 16384
    def power(self): return self.plan
    def plans(self): return {HIGH_PERFORMANCE,'balanced'}
    def set_power(self,v):
        if self.fail and v=='balanced': raise PermissionError('blocked')
        self.plan=v
    def game_mode(self): return self.mode
    def set_game_mode(self,v): self.mode=v
class Core(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'session.json'; self.b=Backend(); self.e=Engine(self.path,self.b)
    def tearDown(self): self.tmp.cleanup()
    def test_extreme_restore(self):
        self.e.start(10,'Extreme',[11]); self.assertEqual(self.b.procs[10].value,128); self.assertEqual(self.b.procs[11].value,16384); self.assertEqual(self.b.plan,HIGH_PERFORMANCE); self.assertEqual(self.b.mode,1)
        self.e.restore(); self.assertEqual(self.b.procs[10].value,32); self.assertEqual(self.b.procs[11].value,32); self.assertEqual(self.b.plan,'balanced'); self.assertIsNone(self.b.mode); self.assertFalse(self.e.active)
    def test_restart_and_pid_reuse(self):
        self.e.start(10,'Gaming'); self.b.procs[10].created=2; self.b.procs[10].value=128
        e=Engine(self.path,self.b); self.assertFalse(e.target_alive()); e.restore(); self.assertEqual(self.b.procs[10].value,128); self.assertEqual(self.b.plan,'balanced')
    def test_failed_restore_keeps_backup(self):
        self.e.start(10,'Gaming'); self.b.fail=True; self.e.restore(); self.assertTrue(self.e.active); self.b.fail=False; Engine(self.path,self.b).restore(); self.assertEqual(self.b.plan,'balanced')
    def test_external_change(self):
        self.e.start(10,'Gaming'); self.b.plan='user-custom'; self.e.restore(); self.assertEqual(self.b.plan,'user-custom')
    def test_priority_not_decreased(self):
        self.b.procs[10].value=128; self.e.start(10,'Safe'); self.assertEqual(self.b.procs[10].value,128); self.e.restore()
    def test_exit(self):
        self.e.start(10,'Gaming'); del self.b.procs[10]; self.assertFalse(self.e.target_alive()); self.e.restore(); self.assertFalse(self.e.active)
    def test_fps(self):
        p=Path(self.tmp.name)/'capture.csv'; p.write_text('ProcessID,SwapChainAddress,MsBetweenPresents\n'+'10,a,10\n'*99+'10,a,20\n'+'10,b,100\n'*10)
        r=analyze_csv(p); self.assertAlmostEqual(r['fps'],100000/1010); self.assertEqual(r['low'],50); self.assertEqual(r['frames'],100)
    def test_empty_fps(self):
        p=Path(self.tmp.name)/'capture.csv'; p.write_text('MsBetweenPresents\n'); self.assertRaises(ValueError,analyze_csv,p)
if __name__=='__main__': unittest.main()
