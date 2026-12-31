"""Offline integration using the configured archive and a disposable profile."""
from unittest.mock import patch
from xembra_language import Conversation


def check():
    c = Conversation(":memory:")
    def say(q):
        return c.reply(q, {}, "calm", None)
    try:
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            say("Zippy is a floran")
            before = say("/memory")
            t = c.mind.turns
            lead = say("/wiki kingdom hearts")
            next_part = say("what do you know about kingdom hearts")
            assert "Kingdom Hearts" in next_part and next_part != lead
            assert "Kingdom Hearts" in say("Tell me more.")
            assert c.mind.wiki.command("What do you know about Zippy?") is None
            assert c.mind.wiki.command("Tell me more.") is None
            assert "Kingdom Hearts" in say("What can you tell me about Kingdom Hearts?")
            say("/wiki clear")
            assert c.mind.wiki.command("What do you know about Kingdom Hearts?") is None
            assert "Quantum entanglement" in say("/wiki quantum entanglement")
            assert "whole library" in say("GIRL you got the wiki :D")
            assert "offline Wikipedia" in say("Can you access Wikipedia now?")
            assert c.mind.wiki.command("You got the wiki article wrong") is None
            with patch.dict("os.environ", {"XEMBRA_WIKI": "missing-wiki-test.zim"}):
                assert "can't find" in say("Do you have Wikipedia?")
            assert "Offline titles" in say("/wiki find pigeon")
            assert "cannot be used for faster-than-light" in say("/wiki ask Can we send a message faster than light?")
            assert "Quantum_entanglement" in say("/wiki source")
            assert "Offline Wikipedia" in say("/wiki more")
            assert "Columbidae" in say("What does Wikipedia say about pigeons?")
            assert "Columbidae" in say("Tell me about pigeons.")
            say("/wiki clear")
            assert "Open an article" in say("/wiki more")
            assert "No matching" in say("/wiki zzzxyzzzxxyzz")
            assert c.mind.turns == t
            assert before == say("/memory")
            assert not c.enabled
    finally:
        c.concepts.db.close()
    print("Offline Wikipedia integration passed")


if __name__ == "__main__":
    check()
