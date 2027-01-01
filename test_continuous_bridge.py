from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from threading import Event
import time
from xembra_bridge import Bridge
from xembra_language import Conversation

def check(live=False):
    with TemporaryDirectory() as tmp:
        def make(n):
            root=Path(tmp)/n
            root.mkdir()
            b=Bridge(root,Conversation(root/'test.db'),None,None)
            b.show=lambda s:None
            return b
        a,b=make('Dawn'),make('Dusk')
        def pump(d):
            with d.db:
                d.db.execute('UPDATE exchange SET due=?',(time.time()-.1,))
            d.next_poll=0
            d.poll()
        def current():
            return a.db.execute('SELECT target,line,left_count FROM exchange').fetchone()
        try:
            for d,t in [(a,'Mochi is a flooflet'),(a,'A flooflet is a bird'),(a,'A bird can fly'),(b,'Bubbles is a floran'),(b,'A floran can swim')]:
                d.c.reply(t,{},'calm',None)
            assert 'continuous' in a.command('/talk Tell me about Mochi')
            lines=[]
            for i in range(36):
                dest=[b,a][i%2]
                pump(dest)
                name,line,count=current()
                assert name==dest.other and count==-1
                lines.append(line)
            print(len(set(lines)), 'distinct lines in 36 turns:',lines[:8])
            assert len(set(lines))>12
            assert len(a.duet.history)==12
            assert 'continuous' in b.command('/bridge')
            b.command('/stop')
            assert not current()
            b.command('/bridge on')
            pump(a)
            b.command('/bridge off')
            assert not current()
            gate=Event()
            b.c.enabled=True
            with patch('xembra_duet.complete',side_effect=lambda m:gate.wait(3) and 'stale reply'):
                a.command('/talk hello')
                pump(b)
                assert b.duet.job
                a.command('/stop')
                gate.set()
                pump(b)
                assert not current()
            if live:
                a.c.enabled=True
                a.command('/talk What would a flying bird teach a swimmer?')
                for dest in (b,a):
                    start=time.time()
                    while current()[0]==dest.name and time.time()-start<65:
                        pump(dest)
                        time.sleep(.1)
                    print(dest.name,current()[1])
                    assert current()[0]==dest.other
                a.command('/stop')
        finally:
            for side in (a,b):
                side.close()
                side.c.concepts.db.close()
    print('Continuous bridge passed')

if __name__=='__main__':
    check()
