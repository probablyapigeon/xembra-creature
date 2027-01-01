from xembra_language import Conversation
from unittest.mock import patch


def check():
    c = Conversation(":memory:")
    def say(q):
        return c.reply(q, {}, "calm", None)
    with patch("socket.socket.connect", side_effect=AssertionError("unexpected networking")):
        try:
            assert "Teach" in say("/xc")
            say("flooflet means a tiny purple bird")
            assert "tiny purple bird" in say("What does the word flooflet mean to you?")
            assert "tiny purple bird" in say("/usage flooflet")
            before = say("/memory")
            for cmd in ("/compose", "/xc", "/xc reflect"):
                assert say(cmd).startswith("Wordplay:")
            assert before == say("/memory")
            assert "curiosity" in say("How are you feeling lately?")
            assert "role" in say("What is your main purpose?")
            assert "compare" in say("How would you describe your mood in a metaphor?")
            q = "what do you think about how you feel"
            assert "curiosity" in say(q)
            assert "applied" in say("/correct metaphor")
            assert "compare" in say(q)
            assert "understand" in say("How do you feel about eating cheese?")
            say("/sample lanterns shine at dusk")
            say("/forget flooflet")
            assert "No retained" in say("/origin flooflet")
            assert "sample" in say("/origin lanterns")
            assert "Wordplay" in say("/xc")
            assert "curiosity" in say(q)
        finally:
            c.concepts.db.close()
    print("Reunion passed")


if __name__ == "__main__":
    check()
