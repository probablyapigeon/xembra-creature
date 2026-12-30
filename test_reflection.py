from xembra_language import Conversation

def check():
    c = Conversation(':memory:')
    c.mind.attach(identity={"self_coherence":.92})
    def ask(q, fragment, reaction=None):
        a=c.reply(q, {}, 'calm', reaction)
        assert fragment.lower() in a.lower(), (q,a)
    try:
        assert not c.enabled
        for question in ("What can you do with Qwen?", "What does Qwen add?",
                         "What can you do when Qwen is on?", "What is Qwen?"):
            ask(question, "Qwen")
            assert not c.enabled
        ask("What can you do without Qwen?", "taught facts")
        assert not c.enabled
        ask("Why are you excited?", "no recent")
        c.mind.e["mood"]=90
        ask("I'm glad you're here","")
        ask("Why are you excited?", "90 to 100")
        ask("I'm happy today","")
        ask("What changed your mood?", "left it at 100")
        ask("Sunshine makes me happy", "remember")
        ask("Rain makes me happy", "remember")
        ask("what makes me happy?", "sunshine")
        ask("Could you tell me what makes me feel happy?", "rain")
        ask("how do I feel about sunshine?", "happy")
        ask("does sunshine make me happy?", "yes")
        ask("what makes me sad?", "don't have")
        ask("Rain makes me sad", "remember")
        ask("what makes me sad?", "rain")
        ask("I saw rain today","sad")
        ask("Why are you feeling that way?", "100 to 97")
        ask("why is your coherence so low?", "entropy")
        ask("what are your limitations?", "patterns")
        line="I feel steady inside… like I understand myself."
        c.mind.reflection.observe(line, "fallback")
        ask("/mind", "coherence")
        ask("Why did you say that?", "0.920")
        ask("Xembra: "+line+" -What do you understand about yourself?", "prewritten")
        ask("What do you understand about yourself?", "signals")
        ask("A creature can swim","")
        ask("A floran is a creature","")
        ask("Bubbles is a floran","")
        ask("Can Bubbles swim?", "yes")
        ask("Why?", "creature")
        print("Reflection checks passed")
    finally:
        c.concepts.db.close()

if __name__ == '__main__':
    check()
