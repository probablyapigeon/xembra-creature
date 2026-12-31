from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch, Mock
from xembra_language import Conversation
from xembra_idle import read_turn


def check():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"profile.db"
        c = Conversation(path)
        d = c.mind.dynamics
        clock = d.clock
        say = lambda q: c.reply(q, {}, "calm", None)
        try:
            assert d.auto
            say("/auto off")
            assert clock.step()=="Auto off."
            say("/auto on")
            say("Sunshine makes me happy")
            say("How are you feeling?")
            say("why?")
            assert "skipped reflection (question)" in say("/thought")
            m = c.mind
            m.e.update(mood=100, curiosity=70)
            m.personality.traits["stability"]=100
            d.energy=60
            turns=m.turns
            clock.step()
            assert m.e["mood"]==95 and m.e["vector"][0]==.95
            assert d.energy==64 and m.personality.traits["stability"]<100
            assert "sunshine" in say("/idle")
            assert "Last thought" in say("/thought")
            assert "idle recovery" in m.reflection.mood()
            assert "question" in say("/review").lower() or "matching" in say("/review")
            d.energy=10
            clock.step()
            assert "Low energy" in clock.status
            journal=Mock()
            clock.interval=clock.dream_interval=.01
            clock.quiet=0
            entered=Event()
            def line(prompt):
                assert entered.wait(3)
                return "my unsent line"
            def record(text):
                if journal.save.call_count == clock.limit:
                    entered.set()
            journal.save.side_effect=record
            with patch("sys.stdin.isatty",return_value=True), patch("builtins.input",line):
                assert read_turn(d,">",journal)=="my unsent line"
            assert journal.save.call_count>=10 and d.sleeping and clock.count>=12
            assert m.turns==turns and len(clock.events)==10
            mood=m.e["mood"]
            assert 50<mood<95
            say("/auto off")
            clock.step()
            assert m.e["mood"]==mood
            say("/auto on")
        finally:
            c.concepts.db.close()
        c=Conversation(path)
        try:
            assert c.mind.e["mood"]==mood
            assert c.mind.dynamics.auto and c.mind.turns==turns
            assert "soft dream" in say("/dreams")
            assert c.mind.feedback.associations()["sunshine"]=="happy"
        finally:
            c.concepts.db.close()
    print("Idle checks passed")


if __name__=="__main__":
    check()
