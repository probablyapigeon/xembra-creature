"""Offline study checks with an in-memory profile."""
from unittest.mock import patch
from xembra_language import Conversation
from xembra_study import Study


def check():
    c = Conversation(":memory:")
    def say(q):
        return c.reply(q, {}, "calm", None)
    try:
        with patch("socket.socket.connect",side_effect=AssertionError("network")):
            say("Mochi is a bird")
            before = say("/memory")
            say("/wiki kingdom hearts")
            result = say("what did you learn about kingdom hearts")
            assert all(word in result for word in ("Square Enix", "Sora", "role-playing")), result
            assert "Sora" in say("/wiki evidence")
            assert "Square Enix" in say("Explain it in your own words.")
            assert c.mind.wiki.command("What did you learn about rain?") is None
            say("/wiki photosynthesis")
            assert "light energy into chemical energy" in say("/wiki learn")
            assert "Sora" not in say("/wiki evidence")
            say("/wiki pigeon")
            result = say("What have you learned about pigeON?")
            assert "doves" in result and "Mochi" in result, result
            print(result)
            assert before == say("/memory")
            say("/forget Mochi")
            assert "Mochi" not in say("/wiki links")
            say("/wiki clear")
            assert c.mind.wiki.study is None and "Open an article" in say("/wiki learn")
            assert "opening excerpt" in Study("Test",["No recognizable facts."]).reply("learn",None)
            assert not c.enabled
    finally:
        c.concepts.db.close()
    print("Study checks passed")


if __name__=="__main__":
    check()
