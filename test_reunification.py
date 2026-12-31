"""Verify shared sleep state with isolated storage, no external requests."""
from xembra_language import Conversation
from xembra_salience import salient
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from copy import deepcopy


def check():
    for text in ("I saw a beautiful little bird today.", "Today I saw a beautiful little bird.",
                 "The bird I saw today was beautiful."):
        assert salient(text)=="bird", (text,salient(text))
    with TemporaryDirectory() as tmp, patch("socket.socket.connect", side_effect=AssertionError):
        db=Path(tmp)/"test.db"
        c=Conversation(db)
        def say(q):
            return c.reply(q,{},"calm",None)
        try:
            m=c.mind
            d=m.dynamics
            m.attach(personality={"kindness":.7})
            say("A bird has wings")
            say("Sunshine makes me happy")
            say("I saw a beautiful little bird today.")
            assert say("/salience").endswith("bird")
            before=say("/memory")
            old=m.e["curiosity"]
            say("/sleep")
            event=deepcopy(d.event_record)
            assert d.sleeping and event["mode"]==m.identity.state["sleep_state"]==m.dream.state["mode"]
            assert event["growth"] and abs(m.e["curiosity"]-old-3)<.001
            assert event["token"] in say("/veridis") and event["strength"]>0
            assert d.dream_points==2
            snap=deepcopy(d.snapshot())
            for _ in range(3):
                assert event["description"] in say("/dream")
                assert event["description"] in say("/story")
                assert event["description"] in say("/dreamstory")
                assert event["token"] in say("/dreamwhy")
                assert event["token"] in say("/dreamphysics")
            assert snap==d.snapshot()
            for _ in range(12):
                d.clock.step()
                assert not d.event_record["growth"]
                motifs=d.event_record["motifs"]
                assert m.dream.state["residue"][-len(motifs):]==["Dream motif: "+w for w in motifs]
            assert before==say("/memory") and d.dream_points==2
            last=say("/story")
            say("/wake")
            assert not d.sleeping and m.identity.state["sleep_state"]==m.dream.state["mode"]=="awake"
            d.set_mode("dreaming")
            assert say("/dream")==say("/story")
            say("/wake")
        finally:
            c.concepts.db.close()
        c=Conversation(db)
        try:
            assert say("/dreamstory")==last and not c.mind.dynamics.sleeping
        finally:
            c.concepts.db.close()
    print("Reunification checks passed")

if __name__=="__main__":
    check()
