from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import time
from xembra_bridge import Bridge
from xembra_language import Conversation
from xembra_research import compare

def check():
    def lookup(q):
        if q.startswith('/wiki'):
            return 'Offline Wikipedia | Pilot','A pigeon is a bird with wings.'
        return 'Webster','A bird with feathers.'
    with TemporaryDirectory() as folder,patch('xembra_explore.lookup',lookup),patch('socket.socket.connect',side_effect=AssertionError('network')):
        def make(name):
            p=Path(folder)/name
            p.mkdir(exist_ok=True)
            side=Bridge(p,Conversation(p/'test.db'),None,None)
            side.show=lambda t:None
            return side
        def close(*sides):
            for side in sides:
                side.close()
                side.c.concepts.db.close()
        def say(side,msg):
            return side.c.reply(msg,{},'calm',None)
        def pump(side):
            with side.db:
                side.db.execute("UPDATE exchange SET due=?",(time.time()-.1,))
            for _ in range(300):
                side.next_poll=0
                side.poll()
                r=side.db.execute('SELECT target,line FROM exchange').fetchone()
                assert r, 'Unexpected stop'
                if r[0]!=side.name:
                    return r[1]
                time.sleep(.01)
            raise AssertionError('No response')
        a,b=make('Dawn'),make('Dusk')
        try:
            say(b,'A floran is a creature')
            a.command('/explore Pigeon')
            assert 'Pigeon' in say(a,'/goals')
            pump(b)
            assert 'creature' in say(b,'/goals')
            pump(a)
            assert a.explore.book.next_request()=='/define Pigeon'
            say(a,'/sleep')
            assert 'paused' in b.command('/duet'),b.command('/duet')
            with b.db:
                b.db.execute("UPDATE exchange SET due=0")
            b.next_poll=0
            b.poll()
            assert a.c.mind.dynamics.sleeping
            assert b.db.execute("SELECT target FROM exchange").fetchone()==('Dusk',)
            say(a,'/wake')
            assert 'Webster' in pump(b)
            pump(a)
            assert a.explore.book.next_request()=='/lesson Pigeon'
            before=a.command('/research')
            close(a,b)
            a,b=make('Dawn'),make('Dusk')
            assert a.command('/research')==before
            print(a.command('/research resume'))
            assert 'pigeon' in pump(b).lower()
            pump(a)
            report=a.command('/research Pigeon')
            print(report)
            assert 'Shared terms: bird' in report and 'Follow-up' in report
            assert 'missing' in report and 'Pigeon' in a.command('/research history')
            assert 'Pigeon' not in say(a,'/memory')
            a.command('/stop')
            assert '/lesson Pigeon' in a.command('/research retry Pigeon')
            assert len(a.explore.book.get()['items'])==2
            from types import SimpleNamespace
            a.journal=SimpleNamespace(enabled=False)
            a.explore.book.focus('private','check')
            assert not a.explore.book.get('private')
            a.journal=None
            say(a,'/forget Pigeon')
            assert 'No saved' in a.command('/research Pigeon')
            assert 'Conflict' in compare('mochi',[dict(source='local',text='Mochi can fly.'),dict(source='peer',text='Mochi cannot fly.')])
            assert 'Unresolved' in compare('bird',[dict(source='missing',text='')])
        finally:
            close(a,b)
    print('Sleep and restart checks passed')
if __name__=='__main__':
    check()
