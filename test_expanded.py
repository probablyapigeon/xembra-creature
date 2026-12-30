"""Exercise recovered paths with no model, network, TTS, or real user profile."""
import json
import random
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from xembra_language import Conversation


def check():
    random.seed(18)
    np.random.seed(18)
    with tempfile.TemporaryDirectory() as tmp, patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("network")):
        db = Path(tmp)/"memory.db"
        c = Conversation(db)
        def say(t):
            reply = c.reply(t, {}, 'calm', None)
            assert reply and "None" not in reply and "'strength':" not in reply, (t,reply)
            return reply
        m=c.mind
        say("/story")
        say("/self")
        say("/scene")
        m.creature["relationship"]={"bond":.8}
        say("/story")
        m.creature.clear()
        for prompt in ("Xembra!", "hug me", "grandma"):
            say(prompt)
        assert "grandma" in say("/interests")
        say("/reflect")
        say("I open the door by the lamp")
        assert "room" in say("/scene")
        say("plim means a sleepy pigeon")
        assert "plim" in say("/vocabulary")
        say("Pip is a plim")
        say("/auto on")
        say("I found a violet feather")
        assert "violet feather" in say("/recall")
        assert m.dynamics.reflection["fragment"]
        assert "Yes" in say("Is Pip sleepy?")
        assert "21" in say("3*7")
        for mode in ("awake","dreaming","deepdream"):
            m.identity.state["sleep_state"]=mode
            m.dream.state["mode"]=mode
            for drift in (.1,1.4):
                m.identity.state["drift"]=drift
                for style in "soft warm curious surreal alien dreamlike neutral".split():
                    say("/style "+style)
                    say("/story")
                for name in "scene dream self veridis simulate thought journal growth".split():
                    say("/"+name)
        assert 0 < m.dynamics.energy < 100 and m.dynamics.level>1
        saved=m.dynamics.snapshot()
        c.concepts.db.close()
        c=Conversation(db)
        assert c.mind.dynamics.snapshot()==saved
        assert not c.mind.dynamics.buffer and not c.mind.dynamics.auto
        state=json.loads(c.concepts.db.execute("select data from united_state").fetchone()[0])
        assert "violet feather" not in json.dumps(state)
        del state["dynamics"]
        with c.concepts.db:
            c.concepts.db.execute("update united_state set data=?",(json.dumps(state),))
        c.concepts.db.close()
        c=Conversation(db)
        assert c.mind.dynamics.energy==100 and "Yes" in say("Is Pip sleepy?")
        for n in range(220):
            c.mind.advance("A line about orchids")
        assert len(c.mind.dynamics.buffer)<=5 and len(c.mind.learning.memory)<=40
        assert np.max(abs(c.mind.dynamics.x))<=1
        c.concepts.db.close()
    print("Expansion, restart, legacy state, bounded history and isolation checks passed.")


if __name__=="__main__":
    check()
