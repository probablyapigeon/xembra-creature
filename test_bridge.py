from xembra_bridge import Bridge
from xembra_language import Conversation
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

def check():
    with TemporaryDirectory() as tmp, patch('socket.socket.connect',side_effect=AssertionError('network')):
        logs=[]
        def create(name):
            root=Path(tmp)/name
            root.mkdir()
            b=Bridge(root,Conversation(root/'concepts.sqlite3'),None,None)
            b.show=logs.append
            return b
        a,b=create('Dawn'),create('Dusk')
        def pump(target):
            target.next_poll=0
            with target.db:
                target.db.execute('UPDATE exchange SET due=strftime("%s","now")')
            target.poll()
        def say(c,q):
            return c.reply(q,{},'calm',None)
        try:
            say(b.c,'Mochi is a bird')
            assert 'bird' not in say(a.c,'/memory')
            for side in (a,b):
                say(side.c,'/sleep')
                side.c.mind.dynamics.clock.quiet = 10
                assert side.c.mind.dynamics.sleeping
            assert '6 replies' in a.command('/bridge demo')
            assert not a.c.mind.dynamics.sleeping
            for side in [b,a,b,a,b,a,b]:
                pump(side)
            for side in (a,b):
                assert not side.c.mind.dynamics.sleeping
                assert side.c.mind.dynamics.clock.quiet == 0
            print(*logs,sep='\n')
            assert len(logs)==7 and 'complete' in logs[-1]
            a.command('/send Who is Mochi?')
            pump(b)
            print(logs[-1])
            assert 'bird' in logs[-1]
            pump(a)
            a.command('/send Mochi cannot fly')
            pump(b)
            pump(a)
            assert 'cannot' not in say(b.c,'/memory')
            assert 'plain text' in a.command('/send /forget Mochi')
            a.command('/talk 3 Hello')
            b.command('/stop')
            assert not a.db.execute('select * from exchange').fetchall()
            assert '12' in a.command('/talk 13 test')
            assert 'connected' in a.command('/bridge')
            b.close()
            assert 'Waiting' in a.command('/send Hi')
        finally:
            for side in (a,b):
                side.close()
                side.c.concepts.db.close()

if __name__=='__main__':
    check()
