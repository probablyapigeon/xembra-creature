from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xembra_language import Conversation


def check():
    with TemporaryDirectory() as tmp, patch('socket.socket.connect',side_effect=AssertionError("network")):
        db=Path(tmp)/"dreams.db"
        c=Conversation(db)
        def say(q):
            return c.reply(q, {}, "calm", None)
        def facts():
            return [c.concepts.db.execute("SELECT * FROM "+t+" ORDER BY rowid").fetchall()
                    for t in ("definitions","facts","associations","links")]
        try:
            c.mind.dynamics.dreams.append("Earlier symbolic dream")
            for line in ("A bird has wings","Mochi is a bird","Mochi cannot fly",
                         "Sunshine makes me happy","I saw Mochi today."):
                say(line)
            previous=facts()
            turn=c.mind.turns
            first=say("/sleep")
            notes=say("/dreamwhy")
            assert "saw Mochi" in first and "sunshine" in first and "happy" in first
            assert "Rehearsed:" in notes and "Encounter on turn" in notes
            d=c.mind.dynamics
            scene=d.book.scene.copy()
            d.clock.step()
            assert "Earlier symbolic dream" in say("/dreams")
            second=say("/dream")
            assert scene["place"] in second and scene["anchor"] in second
            assert first!=second and d.book.reviews[0]!=d.book.reviews[1]
            assert "Mochi cannot fly" in first+second and "Mochi has wings" in first+second
            assert facts()==previous and c.mind.turns==turn
            say("/wake")
            assert say("What did you dream about?")==second
            assert "Carried forward" in say("Why did you dream that?")
        finally:
            c.concepts.db.close()
        c=Conversation(db)
        try:
            assert say("/lastdream")==second
            assert scene["place"] in say("/sleep")
            assert "saw Mochi" in say("/dreamwhy")
            say("/wake")
            say("Mochi can fly")
            for _ in range(6):
                assert "Mochi cannot fly" not in say("/sleep")
                say("/wake")
            say("/forget Mochi")
            say("/forget sunshine")
            before=facts()
            for i in range(35):
                c.mind.dynamics.clock.step()
                if c.mind.dynamics.sleeping:
                    assert "mochi" not in say("/dream").lower()
                    assert "sunshine" not in say("/dreamwhy").lower()
            assert facts()==before and len(c.mind.dynamics.dreams)==12
            assert len(c.mind.dynamics.book.reviews)<=24
        finally:
            c.concepts.db.close()
    print("Dream memory checks passed")


if __name__=="__main__":
    check()
