from xembra_language import Conversation
from pathlib import Path
from tempfile import TemporaryDirectory

def check():
    with TemporaryDirectory() as folder:
        db=Path(folder)/"memory.sqlite"
        c=Conversation(db)
        def say(text):
            return c.reply(text,{},'calm',None)
        try:
            say("Zorby is an adjective meaning extremely fluffy.")
            say("Mochi is zorby.")
            say("A floran is zorby.")
            say("Zippy is a floran.")
            say("Zippy is not fluffy.")
            say("Bubbles is a floran.")
            say("Pip is not zorby.")
        finally:
            c.concepts.db.close()
        c=Conversation(db)
        try:
            assert "extremely fluffy" in say("What is Mochi")
            assert say("Is Mochi fluffy").startswith("Yes")
            assert "extremely fluffy" in say("Why?")
            assert say("Is Bubbles fluffy?").startswith("Yes")
            assert say("Is Zippy fluffy?").startswith("No")
            assert "don't know" in say("Is Pip fluffy?")
            say("Zorby is an adjective meaning almost fluffy.")
            assert "don't know" in say("Is Mochi fluffy?")
            say("Zorby is an adjective meaning very soft.")
            assert say("Is Mochi soft?").startswith("Yes")
            assert "don't know" in say("Is Mochi fluffy?")
            say("/forget zorby")
            assert "don't know" in say("Is Mochi soft?")
        finally:
            c.concepts.db.close()
    print("Adjective checks passed")

