import tempfile
from pathlib import Path
from unittest.mock import patch
from xembra_language import Conversation

with tempfile.TemporaryDirectory() as folder, patch("urllib.request.OpenerDirector.open",side_effect=AssertionError):
    path=Path(folder)/"test.db"
    c=Conversation(path)
    def ask(q):
        return c.reply(q,{},"calm",None)
    question="How have you changed since we first met?"
    assert "another conversation turn" in ask(question)
    ask("I feel happy")
    first=ask(question)
    assert "50 to 60" in first and c.mind.turns==1
    ask("/chat on")
    assert first==ask(question) and c.mind.turns==1
    for _ in range(22):
        c.mind.advance("hello")
    c.concepts.db.close()
    c=Conversation(path)
    assert "turns 0 and 23" in ask(question)
    assert "another conversation turn" in ask("/changes session")
    with c.concepts.db:
        c.concepts.db.execute("DROP TABLE change_baselines")
    c.concepts.db.close()
    c=Conversation(path)
    assert "start at turn 4" in ask(question)
    c.concepts.db.close()
print("Both modes, restart, timeline rollover and legacy profile passed.")
