from xembra_language import Conversation
from unittest.mock import patch
c=Conversation(":memory:")
examples=[
("what is 7 plus 5","12"),("12 * 8","96"),("2+3*4","14"),("show steps","3*4 = 12"),
("what is two plus two","4"),("20 percent of 150","30"),("1/3 + 1/6","1/2"),
("solve 2x + 3 = 11","x = 4"),("/steps","Isolate x"),("solve x^2-9=0","x = -3 or x = 3"),
("area of a circle with radius 5 cm","25*pi"),("sin 30 degrees","1/2"),
("median of 1,3,7,9","5"),("probability of rolling a 6","1/6"),
("integrate x^2 from 0 to 3","9"),("differentiate x^3","3*x^2"),
("If I have 8 apples and eat 3, how many are left?","5"),
("1/0","undefined"),("/math 2^99999999","couldn't"),("/math open('no')","couldn't"),
("how ya feelin","calm"),("Pip is a bird","remember"),("birds can fly","remember"),("can Pip fly","Yes")]
with patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("network access")):
    for prompt,expected in examples:
        reply=c.reply(prompt,{},'calm',None)
        assert expected in reply,(prompt,reply)
        print(prompt,reply)
c.concepts.db.close()

