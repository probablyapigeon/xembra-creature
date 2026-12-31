"""Exercise the integrated terminal twice using a disposable database, without network or TTS."""
import tempfile,sys,subprocess,pathlib
with tempfile.TemporaryDirectory() as td:
 code="""import runpy,xembra_language,sys
from unittest.mock import patch
cls=xembra_language.Conversation
xembra_language.Conversation=lambda:cls(sys.argv[1])
with patch("urllib.request.OpenerDirector.open",side_effect=AssertionError("network access")):
 runpy.run_path('xembra_creature.py',run_name='__main__')"""
 def run(t):
  p=subprocess.run([sys.executable,'-X','utf8','-c',code,str(pathlib.Path(td)/'mock.db')],input=t+'\nbye\n',capture_output=True,encoding='utf8',timeout=100,cwd=pathlib.Path(__file__).resolve().parent)
  assert p.returncode==0,p.stderr
  return p.stdout
 a=run('/mind\nI feel happy\ni love you\nhow ya feelin\nsad means a small bird\nPip is a bird\nbirds can fly\ncan Pip fly\n3*7=\n/paste\nA squirrel hides acorns in the forest.\n/end\n/mind\n/bond\n/timeline')
 b=run('/mind\n/bond\ncan Pip fly\nhow ya feelin\n/identity\n/goals\nI open the door by the lamp\n/world\n/kernel\n/dream\nmusic music music\n/mind')
 for s in ['Xembra: 21','happy 70/100','Turn 7','knowledge','squirrel','bond 0.53']:
  assert s in a,(s,a)
 for s in ['Turn 7','bond 0.53','Yes, Pip can fly','happy 70/100','door opens','room','Kernel RQ','repetition']:
  assert s in b,(s,b)
 questions=run("- What does Qwen add?\n- What is Qwen?\n• What can you do without Qwen?\n1. What does Qwen add?\n- Snow is white.")
 assert "optional local language model" in questions and questions.count("flexible wording")==2,questions
 assert "taught facts" in questions and questions.count("From what you shared:")==1,questions
 sequence=run("What is Qwen?\nWhat can it do?\nGive me an example.\nGive me another example.\nTell me more.\nDo you need Qwen?\nAre you still Xembra without Qwen?\nOne more example please.")
 replies=[line.split("You: Xembra: ",1)[1] for line in sequence.splitlines() if "You: Xembra: " in line]
 expected=["local language model","flexible wording","poem","retell","recent messages","No.","saved lessons","all my current examples"]
 assert len(replies)==len(expected) and all(word in reply for word,reply in zip(expected,replies)),sequence
 print(sequence)
 quiet=run("I saw a beautiful little bird today.\n/sleep\ndream\n/dream\n/story\n/salience\n/wake\n/dreamstory")
 lines=[x.split("You: Xembra: ",1)[1] for x in quiet.splitlines() if "You: Xembra: " in x]
 assert lines[2]==lines[3] and "dream" in lines[2] and " | " in lines[2],quiet
 assert lines[4]==lines[7] and lines[2].split(" | ",1)[1] in lines[4],quiet
 assert "focus word: bird" in lines[5] and "awake" in lines[6],quiet
 print("Quiet dream replay passed")
 print("Two-process integration passed.")
from xembra_language import Conversation
c=Conversation(':memory:')
m=c.mind
for turn in range(110):
 m.advance("I am sad" if turn<5 else "just checking in",60)
assert len(m.timeline.timeline)==40 and len(m.learning.memory)==40
assert m.dream.state["mode"]=="deepdream"
assert m.identity.state["sleep_state"]=="deepdream"
assert 0<=m.e['mood']<=100
print("Bounded history and July deepdream checks passed.")

