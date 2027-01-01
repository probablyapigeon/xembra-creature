from pathlib import Path
from tempfile import TemporaryDirectory
import time
from xembra_bridge import Bridge
from xembra_language import Conversation
from xembra_explore import best_gloss

def check():
    with TemporaryDirectory() as d:
        def make(name):
            path=Path(d)/name
            path.mkdir(exist_ok=True)
            b=Bridge(path,Conversation(path/'test.db'),None,None)
            b.show=lambda line: None
            return b
        a,b=make('Dawn'),make('Dusk')
        n=a.explore.book
        def feed(topic,wiki,definition):
            for tool,source,text in [('/wiki','Wikipedia',wiki),('/define','Webster',definition),('/lesson','missing','No lesson')]:
                n.receive(dict(q=tool+' '+topic,source=source,text=text))
        n.focus('bubble','Opening research topic')
        feed('bubble','A bubble is a film of liquid.','A thin film of liquid inflated with air.')
        n.focus('film','Follow-up from bubble')
        feed('film','A movie or motion picture.','A thin skin or covering.')
        assert n.get()['status']=='unresolved'
        assert not n.get()['followup']
        assert 'bubble -> film' in n.report('trail')
        assert 'couldn' in n.report('bubble')
        n.seed()
        assert n.get()['topic']=='liquid',n.get()
        assert 'bubble' in n.report('interests') and 'bubble' not in b.explore.book.report('interests')
        feed('liquid','Water can form a film.','A fluid like water.')
        assert 'through film' in n.report('bubble')
        assert best_gloss(['A game counter.','An aquatic animal.'],{'animal'})=='An aquatic animal.'
        for x in (a,b):
            x.close()
            x.c.concepts.db.close()
        a,b=make('Dawn'),make('Dusk')
        assert 'bubble -> liquid' in a.command('/research trail')
        def speak(text,mood):
            assert b.db.execute('SELECT due FROM exchange').fetchone()[0]>time.time()+60
            calls.append(text)
        calls=[]
        b.speak=speak
        b.voice=True
        a.command('/explore')
        with b.db:
            b.db.execute('UPDATE exchange SET due=?',(time.time()-.1,))
        for _ in range(200):
            b.next_poll=0
            b.poll()
            if calls:
                break
            time.sleep(.02)
        assert calls and b.db.execute('SELECT due FROM exchange').fetchone()[0]<time.time()+30
        for x in (a,b):
            x.close()
            x.c.concepts.db.close()

if __name__=='__main__':
    check()
