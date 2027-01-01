from pathlib import Path
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xembra_bridge import Bridge
from xembra_language import Conversation

def check(live=False):
    with TemporaryDirectory() as tmp:
        def make(n):
            root=Path(tmp)/n
            root.mkdir(exist_ok=True)
            b=Bridge(root,Conversation(root/'test.db'),None,None)
            b.show=lambda s:None
            return b
        def pump(d):
            with d.db:
                d.db.execute('UPDATE exchange SET due=?',(time.time()-.1,))
            for _ in range(3000):
                d.next_poll=0
                d.poll()
                row=d.db.execute('SELECT target,line FROM exchange').fetchone()
                if not row or row[0]!=d.name:
                    return row[1] if row else ''
                time.sleep(.02)
            raise AssertionError('Timed out')
        def close(*pair):
            for d in pair:
                d.close()
                d.c.concepts.db.close()
        a,b=make('Dawn'),make('Dusk')
        try:
            for cmd in ['/peer /forget Dawn','/peer /logs','/peer /chat on','/peer /stop','/peer /wiki clear','/peer /wiki Dog; calc','/peer /memory']:
                a.command(cmd)
                assert not a.db.execute('SELECT * FROM exchange').fetchall(),cmd
            b.c.reply('Mochi is a bird.',{},'calm',None)
            a.command('/peer /lesson Mochi')
            assert 'bird' in pump(b)
            pump(a)
            assert 'bird' in a.command('/known Mochi')
            assert 'Mochi' not in a.c.reply('/memory',{},'calm',None)
            b.command('/access off')
            a.command('/peer /identity')
            assert 'declined' in pump(b)
            pump(a)
            b.command('/access on')
            close(a,b)
            a,b=make('Dawn'),make('Dusk')
            assert 'bird' in a.command('/known Mochi')
            a.command('/peer /mind')
            assert 'curiosity' in pump(b)
            pump(a)
            assert 'curiosity' in a.c.reply('What do you know about Dusk?',{},'calm',None)
            a.command('/explore')
            assert 'mochi' in pump(b).lower()
            assert 'mochi' in pump(a).lower()
            assert 'bird' in pump(b).lower()
            a.command('/stop')
            if live:
                a.command('/peer /define pigeon')
                print(pump(b),flush=True)
                pump(a)
            def fake(q):
                return 'Wikipedia','Pigeons are birds.'
            import xembra_explore
            with patch('xembra_explore.lookup',xembra_explore.lookup if live else fake):
                print(a.command('/explore Pigeon'),flush=True)
                for i in range(10):
                    d=(b,a)[i%2]
                    result=pump(d)
                    print(i,result,flush=True)
                    assert result
                print(a.command('/duet')[:150])
                assert 'Research' in a.command('/duet')
                assert 'Pigeon' in a.command('/known pigeon')
                assert not a.c.mind.wiki.parts and not b.c.mind.wiki.parts
                a.command('/stop')
                assert not a.db.execute('SELECT * FROM exchange').fetchall()
        finally:
            close(a,b)
    print('Peer tools passed')

if __name__=='__main__':
    check()
