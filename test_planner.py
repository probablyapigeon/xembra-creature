"""Native planner tests with network disabled and isolated lessons."""
from unittest.mock import patch
from xembra_language import Conversation


def check():
    c = Conversation(":memory:")
    def ask(text, expected):
        result = c.reply(text, {}, "calm", None)
        assert expected.lower() in result.lower(), (text, result)
        assert not c.enabled
        return result

    try:
        with patch.object(c.client, "open", side_effect=AssertionError("network")):
            answers = [
                ask("What does Qwen add?", "flexible wording"),
                ask("What is Qwen?", "local language model"),
                ask("What can you do when Qwen is on?", "poem"),
                ask("How does Qwen help you?", "recent messages"),
            ]
            assert len(set(answers)) == 4
            ask("Give me an example", "retell")
            ask("Tell me more", "mistakes")
            ask("Do you need Qwen?", "No.")
            ask("Are you still Xembra without Qwen?", "Yes.")
            ask("What is your calculator?", "math tool")
            ask("How does it work?", "/math")
            ask("What is your reader?", "session-only")
            ask("What can it do?", "summarize")
            for lesson in ("A creature can swim", "A floran is a creature",
                           "Bubbles is a floran", "Zippy is a floran", "Zippy cannot swim"):
                ask(lesson, "remember")
            ask("Who is Bubbles?", "floran")
            ask("What can it do?", "can swim")
            ask("Why?", "a creature can swim")
            ask("What can Zippy do?", "cannot swim")
            ask("How do you know?", "cannot swim")
            ask("What is Qwen?", "language model")
            assert "Zippy" not in ask("Why?", "configured")
            ask("A bird has wings", "remember")
            ask("A flooflet is a bird", "remember")
            ask("A flooflet is purple", "remember")
            ask("Mochi is a flooflet", "remember")
            ask("Mochi cannot fly", "remember")
            assert "wings" in ask("Who is Mochi?", "cannot fly")
            ask("/forget Zippy", "cleared")
            assert c.planner.topic is None and not c.planner.recent
    finally:
        c.concepts.db.close()


if __name__ == "__main__":
    check()
    print("Native planner checks passed")
