"""End-to-end feedback behavior with isolated storage, no model and no network."""
from pathlib import Path
import tempfile
from contextlib import ExitStack
from unittest.mock import patch
from xembra_language import Conversation


def say(c, text):
    return c.reply(text, {}, "calm", None)


def response(mood=50, curiosity=50, warmth=.5, energy=90):
    c=Conversation(":memory:")
    try:
        for t in ("Pip is a pigeon","Pigeons are birds","Birds can fly"):
            say(c,t)
        c.mind.e.update(mood=mood,curiosity=curiosity)
        c.mind.identity.state["traits"]["warmth"]=warmth
        c.mind.dynamics.energy=energy
        answer=say(c,"I saw Pip today")
        return answer, say(c,"/flow")
    finally:
        c.concepts.db.close()


def check():
    assert "Pip is a pigeon" in response()[0]
    assert "Pip can fly" in response(curiosity=85)[0]
    assert "gentle" in response(mood=30)[1]
    assert "connection" in response(warmth=.85)[1]
    assert "brief" in response(energy=20)[1]
    with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
        path=Path(d)/"state.db"
        c=Conversation(path)
        stack.callback(c.concepts.db.close)
        say(c,"Pip is a pigeon")
        say(c,"Pigeons are birds")
        before=c.mind.e["curiosity"]
        assert "don't know" in say(c,"Can Pip fly?")
        assert c.mind.e["curiosity"]>before
        assert "Pip can fly" in say(c,"/focus")
        assert "Pip can fly" in say(c,"Birds can fly")
        assert "gap resolved" in say(c,"/flow")
        assert "pigeon" in say(c,"why")
        say(c,"Pip cannot fly")
        assert "No," in say(c,"Can Pip fly?")
        say(c,"Pip makes me happy")
        assert c.mind.e["mood"]==50
        say(c,"Rae is Xembra's momma")
        assert "Rae" in say(c,"who is your momma?")
        c.concepts.db.close()
        c=Conversation(path)
        stack.callback(c.concepts.db.close)
        before=c.mind.turns
        assert "happy" in say(c,"how does Pip make me feel?")
        first=say(c,"I saw Pip today")
        assert "happy" in first
        assert c.mind.e["mood"]==53
        second=say(c,"I saw Pip today")
        assert c.mind.e["mood"]==53
        third=say(c,"tell me more")
        answers=first+" "+second+" "+third
        for fact in ("Pip cannot fly","Pip is a pigeon","Pip is a bird"):
            assert answers.count(fact)==1,answers
        assert "Pip can fly" not in answers
        assert c.mind.turns==before+4
        assert "96" in say(c,"12 * 8")
        assert c.mind.turns==before+4
        say(c,"Pip makes me sad")
        assert "sad" in say(c,"I saw Pip today")
        assert c.mind.e["mood"]==50
        say(c,"/forget Pip")
        assert "pip" not in say(c,"/feelings").lower()
        assert "pip" not in say(c,"/focus").lower()
        c.concepts.db.close()
    print("Feedback checks passed.")


if __name__=="__main__":
    with patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("unexpected network request")):
        check()
