"""Run with python test_xembra_native.py. Uses only temporary memory."""
import tempfile
from unittest.mock import patch
from pathlib import Path
from xembra_language import Conversation

def check():
    with tempfile.TemporaryDirectory() as temp, patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("network use")):
        path=Path(temp)/"memory.db"
        c=Conversation(path)
        def expect(question,part):
            result=c.reply(question,{},'calm',None)
            assert part.lower() in result.lower(),(question,result)
        expect("Birds have wings","has wings")
        expect("Wings help animals fly","remember")
        expect("Penguins are birds","bird")
        expect("Penguins cannot fly","what does it use")
        expect("Penguins swim using their wings","ways of moving")
        expect("Mira carries a lantern","carries")
        expect("Nora paints a mural","paints")
        expect("plim means a sleepy pigeon","learned")
        expect("Pip is a plim","remember")
        c.concepts.db.close()
        c=Conversation(path)
        expect("What does Nora paint?","a mural")
        expect("Who carries a lantern?","Mira")
        expect("What do penguins use wings for?","swim")
        expect("Can penguins fly?","No,")
        expect("Is Pip sleepy?","Yes,")
        expect("/similar Mira transports a lamp","lantern")
        expect("opposite of hot","cold")
        expect("what is a pencil used for","writing")
        expect("how ya feelin","calm")
        c.reader.read("The automobile needs gasoline to operate. A squirrel hides acorns in the forest.")
        expect("Which vehicle requires fuel?","gasoline")
        expect("/clear notes","cleared")
        c.reader.read("On its own, each measurement looks random, so you can't use entanglement to send a message faster than light. You still need a conventional channel to compare notes.")
        expect("so how could we send a message faster than light","can't use")
        expect("sending a message faster than light","random")
        expect("/forget Mira","cleared")
        assert not c.native.objects("mira","carry")
        c.concepts.db.close()
    print("Native checks passed.")

if __name__=="__main__":
    check()

