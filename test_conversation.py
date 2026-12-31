"""Native conversation regression checks. All session data is temporary."""
from unittest.mock import patch
from xembra_language import Conversation
from xembra_reading import passage

def check():
    c=Conversation(":memory:")
    def say(text):
        result=c.reply(text,{},'calm','Ooh! Something new!')
        assert "Which part matters most" not in result
        return result
    try:
        for line in ("how you feeling girl", "How ya feelin', girl?", "girllll how you feeling rn", "hey girly, how are you doing?"):
            reply=say(line)
            assert reply == f"I'm feeling {c.mind.mood} right now.", (line, reply)
        assert "simulated mood" in say("why?").lower()
        assert c.social("how do you feel about a girl", {}, "happy", .5) is None
        assert "I'm feeling" not in say("fluffbean, how are you?")
        say("fluffbean is a term of endearment")
        for q in ("fluffbean, how are you?", "how ya feelin fluffbean", "girl, how are you?"):
            assert "I'm feeling" in say(q)
        say("/forget fluffbean")
        assert "I'm feeling" not in say("fluffbean, how are you?")
        say("hug is love")
        say("hi hi (>*_*)>")
        message=":) I'm so excited I finally put all of your pieces togehter :')"
        result=say(message)
        assert "my pieces together" in result and "hug" in result and "?" not in result,result
        assert "celebration" in say("/flow")
        assert "pieces together" in say("yeah")
        long="I finally finished my painting after working on it every weekend since the beginning of last summer with my friends!"
        assert not passage(long) and "painting" in say(long)
        results=[say("I passed my driving test!") for _ in range(4)]
        assert len(set(results))==4 and all("?" not in a for a in results),results
        for t in ["I didn't finish my project","I almost won","I wish I had finished","I made a mistake","I finished but I feel sad"]:
            say(t)
            assert "celebration" not in say("/flow"),t
        assert "listening" in say("I feel sad") or "support" in say("/flow")
        assert "feeling" in say("how you feel matters to me")
        assert "love" in say("what does love mean?").lower()
        assert "learned" in say("plim means a happy bird")
        assert "remember" in say("Pip is a plim")
        for _ in range(3):
            assert "Yes" in say("Is Pip happy?")
        assert sum("?" in say("fizzbuzz") for _ in range(4))<=1
        assert say("12 * 8")=="96"
        say("/forget plim")
        assert not c.policy.recent
    finally:
        c.concepts.db.close()
    print("Conversation checks passed.")

if __name__=="__main__":
    with patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("network")):
        check()

