from xembra_language import Conversation

def check():
    c=Conversation(':memory:')
    def say(q):
        return c.reply(q,{},'calm',None)
    try:
        say("Xembra can sing")
        before=say("/memory")
        assert "sing" in before
        for q in ["Xembra can you say hello to my friend Keo", "Xembra, could you say hi to my friend Keo?", "Say hello to my friend Keo", "greet my best friend Keo"]:
            reply=say(q)
            assert "Hello, Keo!" in reply,(q,reply)
        assert "Keo" in say("Keo says hello")
        say("Xembra can you juggle pineapples")
        assert say("/memory")==before
    finally:
        c.concepts.db.close()
    print("Greeting checks passed")

if __name__=="__main__":
    check()
