# SPDX-License-Identifier: GPL-3.0-or-later
import sys
import threading
import time
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from studio.engine import ProgramRunner, validate

CATALOG=[{'id':'balance','label':'stand'}, {'id':'stop','label':'stop'},
         {'id':'missing','label':'missing','disabled':'No model'}]

class FakeBridge:
    catalog=CATALOG
    error=None
    def __init__(self):
        self.seq=0
        self.calls=[]
        self.start=time.monotonic()
    def ready(self):return True
    def request(self,a):self.calls.append(a);self.seq+=1;return self.seq
    def snapshot(self):return {'elapsed':(time.monotonic()-self.start)*10,'ack':self.seq,
        'phase':'running','sensors':{'height':.18,'upright':1}}

class StudioTests(unittest.TestCase):
    def program(self,steps):return {'version':1,'steps':steps}
    def test_unavailable_rejected_before_side_effects(self):
        b=FakeBridge();r=ProgramRunner(b)
        with self.assertRaises(ValueError):r.start(self.program([
            {'op':'action','action':'balance','seconds':1},
            {'op':'action','action':'missing','seconds':1}]))
        self.assertEqual(b.calls,[])
    def test_limits(self):
        bad=[{'op':'wait','seconds':float('nan')},{'op':'wait','seconds':-1},
             {'op':'repeat','count':1.5,'body':[]},{'op':'hardware'},
             {'op':'if','sensor':'camera','compare':'gt','value':0,'body':[]},
             {'op':'repeat','count':30,'body':[{'op':'wait','seconds':90}]}]
        for step in bad:
            with self.subTest(step=step),self.assertRaises(ValueError):validate(self.program([step]),CATALOG)
    def test_nested_limit(self):
        body=[{'op':'log','text':'x'}]
        for _ in range(6):body=[{'op':'repeat','count':1,'body':body}]
        with self.assertRaises(ValueError):validate(self.program(body),CATALOG)
    def test_repeat_and_live_branch(self):
        b=FakeBridge();r=ProgramRunner(b)
        r.start(self.program([{'op':'repeat','count':2,'body':[
            {'op':'if','sensor':'height','compare':'gt','value':.1,'body':[
                {'op':'action','action':'balance','seconds':.1}],
             'else':[{'op':'log','text':'WRONG BRANCH'}]}]}]))
        r.thread.join(2)
        self.assertEqual(r.snapshot()['status'],'done')
        self.assertEqual(b.calls.count('balance'),2)
        self.assertFalse(any(x['text']=='WRONG BRANCH' for x in r.snapshot()['logs']))
    def test_stop_cancels_remaining_actions(self):
        b=FakeBridge();r=ProgramRunner(b)
        r.start(self.program([{'op':'wait','seconds':60},{'op':'action','action':'balance','seconds':1}]))
        r.stop();r.thread.join(2)
        self.assertEqual(r.snapshot()['status'],'stopped')
        self.assertNotIn('balance',b.calls)
    def test_double_start_rejected(self):
        r=ProgramRunner(FakeBridge());p=self.program([{'op':'wait','seconds':60}])
        r.start(p)
        with self.assertRaises(ValueError):r.start(p)
        r.stop();r.thread.join(2)

if __name__=='__main__':unittest.main()
