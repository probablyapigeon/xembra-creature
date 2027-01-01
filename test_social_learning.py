from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xembra_bridge import Bridge
from xembra_language import Conversation

def check():
    with TemporaryDirectory() as tmp, patch('socket.socket.connect', side_effect=AssertionError('network')):
        def make(name):
            root=Path(tmp)/name
            root.mkdir(exist_ok=True)
            b=Bridge(root,Conversation(root/'concepts.sqlite3'),None,None)
            b.show=print
            return b
        def say(b,t):
            return b.c.reply(t,{},'calm',None)
        def deliver(*pair):
            for dest in pair:
                dest.next_poll=0
                with dest.db:
                    dest.db.execute("UPDATE exchange SET due=strftime('%s','now')")
                dest.poll()
        def close(*pair):
            for b in pair:
                b.close()
                b.c.concepts.db.close()
        a,b=make('Dawn'),make('Dusk')
        try:
            for t in ['A flooflet is a bird.', 'A bird can fly.', 'Mochi is a flooflet.']:
                say(a,t)
            for t in ['A floran is a creature.', 'A creature can swim.', 'Bubbles is a floran.']:
                say(b,t)
            print(say(a,'Can bubbles swim?'))
            deliver(b,a)
            assert 'Dusk reported' in say(a,'Can Bubbles swim?')
            print(say(a,'Why?'))
            print(say(b,'Can Mochi fly?'))
            deliver(a,b)
            assert 'Dawn reported' in say(b,'Can Mochi fly?')
            assert 'flooflet' in say(b,'How do you know?')
            assert 'Mochi' not in say(b,'/memory')
            assert 'Local inference' in say(a,'/sources mochi')
            assert 'Dawn reported' in say(b,'/sources mochi')
            a.c.mind.dynamics.dreams.append('A dream with Mochi.')
            assert 'Dream imagery' in say(a,'/sources mochi')
            say(a,'plim means soft rain')
            print(a.command('/share plim'))
            deliver(b,a)
            assert 'peer Dawn' in say(b,'/origin plim')
            assert 'plim' not in say(b,'/words')
            close(a,b)
            a,b=make('Dawn'),make('Dusk')
            print(say(b,'Can Mochi fly?'))
            print(say(b,'How do you know?'))
            assert 'bird' in say(b,'How do you know?')
            assert 'soft rain' in say(b,'What does plim mean?')
            assert 'Dawn' in say(b,'/peers history')
            say(b,'Mochi cannot fly.')
            print(say(b,'Can Mochi fly?'))
            assert 'cannot fly' in say(b,'/peers conflicts')
            b.command('/send Can Mochi fly?')
            deliver(a,b)
            print(say(b,'/trust'))
            assert '1 disagree' in say(b,'/trust')
            say(a,'Mochi cannot fly.')
            b.command('/send Can Mochi fly?')
            deliver(a,b)
            assert '1 agree' in say(b,'/trust')
            assert 'Earlier' in say(b,'Can Mochi fly?')
            say(b,'/forget Mochi')
            assert 'Mochi' not in say(b,'/peers reports')
            say(b,'/inquiry off')
            say(b,'Can Mochi fly?')
            assert not b.db.execute('SELECT * FROM exchange').fetchall()
        finally:
            close(a,b)
    print('Social checks passed')

if __name__=='__main__':
    check()
