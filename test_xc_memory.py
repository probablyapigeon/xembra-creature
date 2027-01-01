from pathlib import Path
from tempfile import TemporaryDirectory
from xembra_language import Conversation


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder)/"trial.db"
        c = Conversation(path)
        def say(q):
            return c.reply(q, {}, "calm", None)
        say("Mochi is a bird")
        say("plim means soft rain")
        say("I saw a beautiful little bird today.")
        say("/sample crystal gardens glow")
        say("/xc off")
        say("I saw a gecko today.")
        c.concepts.db.close()
        c = Conversation(path)
        assert not c.language.bank.enabled
        assert "No retained" in say("/origin gecko")
        assert "sample" in say("/origin crystal")
        assert "definition" in say("/origin plim")
        assert "conversation, fact" in say("/origin bird")
        assert "Wordplay" in say("/xc")
        say("/xc on")
        c.language.bank.capture = False
        say("I saw a blue whale today.")
        assert "No retained" in say("/origin whale")
        c.language.bank.capture = True
        before = list(c.language.bank.rows())
        say("/sleep")
        assert "Dream wordplay" in say("/xc dream")
        assert "dream output" in say("/xc stats")
        assert "Wordplay" in say("/compose")
        assert "Wordplay" in say("/xc reflect")
        assert before == list(c.language.bank.rows())
        say("/wake")
        say("/forget plim")
        say("/forget crystal")
        c.concepts.db.close()
        c = Conversation(path)
        assert "No retained" in say("/origin plim")
        assert "No retained" in say("/origin crystal")
        assert "conversation" in say("/origin bird")
        say("/xc clear confirm")
        assert "conversation" not in say("/origin bird")
        assert "fact" in say("/origin bird")
        assert "Wordplay" in say("/xc")
        c.concepts.db.close()
    print("XC persistence checks passed")


if __name__ == "__main__":
    check()
