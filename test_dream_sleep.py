from tempfile import TemporaryDirectory
from pathlib import Path
from xembra_language import Conversation


def check():
    with TemporaryDirectory() as td:
        path=Path(td)/"dream.db"
        def say(text):
            return c.reply(text,{},'calm',None)
        c=Conversation(path)
        try:
            assert c.mind.dynamics.auto
            assert "Sleeping" in say("/sleep")
            assert "dream" in say("/dream")
            for _ in range(20):
                c.mind.dynamics.clock.step()
            assert len(c.mind.dynamics.dreams)==12
            assert len(c.mind.dream.state["residue"])<=40
            assert c.mind.turns==0
            saved=say("/dreams")
        finally:
            c.concepts.db.close()
        c=Conversation(path)
        try:
            assert c.mind.dynamics.auto and saved==say("/dreams")
            assert "awake" in say("/dream")
            say("/sleep")
            say("Hello")
            assert not c.mind.dynamics.sleeping
            say("/sleep")
            assert "awake" in say("/wake")
            say("/auto off")
        finally:
            c.concepts.db.close()
        c=Conversation(path)
        try:
            assert not c.mind.dynamics.auto
            assert "off" in say("/sleep")
        finally:
            c.concepts.db.close()
    print("Dream sleep and restart checks passed")

if __name__ == "__main__":
    check()
