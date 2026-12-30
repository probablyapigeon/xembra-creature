from xembra_language import Conversation
from unittest.mock import patch
with patch("urllib.request.OpenerDirector.open",side_effect=AssertionError):
 c=Conversation(':memory:')
 def say(q):
  a=c.reply(q,{},'calm',None)
  print(a)
  return a
 for mode in ('/chat off','/chat on'):
  say(mode)
  assert "celebration" in say("What else can you do now that you couldn't do before?")
  assert "question open" in say("what else?")
  assert "remember" in say("anything else?")
 say('/chat off')
 say('Pip is a bird')
 assert 'Pip' in say('tell me more')
 assert 'solve' in say('/abilities')
 c.concepts.db.close()