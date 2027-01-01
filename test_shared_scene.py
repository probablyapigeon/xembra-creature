import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xembra_bridge import Bridge
from xembra_language import Conversation
from xembra_shared_scene import MAP

def check():
    with TemporaryDirectory() as tmp, patch("socket.socket.connect",side_effect=AssertionError("network")):
        def make(name):
            root=Path(tmp)/name
            root.mkdir()
            b=Bridge(root,Conversation(root/"test.db"),None,None)
            b.show=lambda line: None
            b.duet.rng.seed(31 if name=="Dawn" else 5)
            return b
        a,b=make("Dawn"),make("Dusk")
        try:
            for side,lessons in [(a,["A bird can fly","A flooflet is a bird","Mochi is a flooflet"]),
                                 (b,["A creature can swim","A floran is a creature","Bubbles is a floran"])]:
                for lesson in lessons:
                    side.c.reply(lesson,{},"calm",None)
            for topic in ["/talk","/talk Tell me about Mochi","/talk Explore the garden"]:
                a.command(topic)
                last=None
                seen=set()
                for i in range(80):
                    dest=(b,a)[i%2]
                    with dest.db:
                        dest.db.execute("UPDATE exchange SET due=strftime('%s','now')")
                    dest.next_poll=0
                    dest.poll()
                    state=json.loads(a.db.execute("SELECT data FROM duet_state").fetchone()[0])
                    assert state["turns"]==i+1
                    assert "the lately" not in state["events"][-1].lower()
                    assert len(state["events"])<=10 and len(state["lines"])<=16
                    if last and last["choice"]:
                        assert state["place"] in last["choice"]
                    if last and last["place"] and state["place"]!=last["place"]:
                        assert state["place"] in MAP[last["place"]][0]
                    assert not set(state["inventory"]).intersection(state["left"])
                    seen.add(state["mode"])
                    last=state
                assert {"fork","choose","resting","collect"}<=seen, seen
                assert state["place"] in a.command("/duet") and state["place"] in b.command("/duet")
                print(topic, sorted(seen))
                b.command("/stop")
                assert not a.db.execute("SELECT * FROM duet_state").fetchall()
            for d in (a,b):
                assert d.c.concepts.db.execute("SELECT count(*) FROM facts").fetchone()[0]==3
        finally:
            for d in (a,b):
                d.close()
                d.c.concepts.db.close()
    print("Shared scene checks passed")

if __name__=="__main__":
    check()
