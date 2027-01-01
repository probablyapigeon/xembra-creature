"""Connect the original MoM engines to the speaking creature without a second chat loop."""
import json
from xembra_dynamics import Dynamics
from xembra_feedback import Feedback
from xembra_changes import ChangeLog
import re
import numpy as np
from xembra_original.context_governor import ContextGovernor
from xembra_original.emotional_governor import EmotionalGovernor
from xembra_original.math_governor import MathGovernor
from xembra_original.memory_governor import MemoryGovernor
from xembra_original.semantic_governor import SemanticGovernor
from xembra_original.social_governor import SocialGovernor
from xembra_original.topic_governor import TopicGovernor
from xembra_original.coherence_engine import update_coherence
from xembra_original.identity_engine import IdentityEngine
from xembra_original.learning_engine import LearningEngine
from xembra_original.novelty_engine import compute_novelty
from xembra_original.qt_engine import qt_personality
from xembra_original.question_engine import maybe_ask_question
from xembra_original.timeline_engine import TimelineEngine
from xembra_original.world_state_engine import WorldStateEngine
from xembra_original.personality_drift import PersonalityDriftEngine
from xembra_original.goal_formation import GoalFormationEngine
from xembra_original.kernel_state import KernelState
from xembra_original.dream_cycle import DreamCycleEngine

def bounded_word(text,words):
    return any(re.search(r"(?<!\w)"+re.escape(word)+r"(?!\w)",text) for word in words)

class Mind:
    def __init__(self,db):
        from xembra_wiki import Wikipedia
        self.wiki=Wikipedia()
        self.db=db
        self.context=ContextGovernor()
        self.emotion=EmotionalGovernor()
        self.math=MathGovernor()
        self.memory=MemoryGovernor()
        self.semantic=SemanticGovernor()
        self.social=SocialGovernor()
        self.topic=TopicGovernor()
        self.identity=IdentityEngine()
        self.learning=LearningEngine()
        self.world=WorldStateEngine()
        self.personality=PersonalityDriftEngine()
        self.goals=GoalFormationEngine()
        self.timeline=TimelineEngine()
        self.kernel=KernelState()
        self.dream=DreamCycleEngine()
        self.e=dict(mood=50,curiosity=50,vector=[.5,.5],history=[])
        self.flags=[]
        self.recent=""
        self.turns=0
        self.creature={}
        self.novelty=0.
        self.rq=0.
        self.qt=[0.,0.]
        self.db.execute("CREATE TABLE IF NOT EXISTS united_state (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
        row=self.db.execute("SELECT data FROM united_state WHERE id=1").fetchone()
        if row:
            data=json.loads(row[0])
            self.creature=data.get("creature",{})
            self.e=data["emotion"]
            self.identity.state.update(data["identity"])
            self.personality.traits.update(data["personality"])
            self.goals.state.update(data["goals"])
            self.learning.entropy=data["entropy"]
            self.kernel.K_t=np.array(data["kernel"])
            self.turns=data["turns"]
            self.timeline.timeline=data["timeline"]
            self.rq=data["rq"]
            self.qt=data["qt"]
            self.novelty=data["novelty"]
            self.dream.state.update(data["dream"])

        self.feature_page=None
        self.changes=ChangeLog(self)
        from xembra_reflection import Reflection
        self.feedback=Feedback(self)
        self.reflection=Reflection(self)
        from xembra_meta import Meta
        self.meta=Meta(self)
        self.dynamics=Dynamics(self,data.get("dynamics",{}) if row else {})

    def attach(self,**states):
        for name,current in states.items():
            for key,value in self.creature.get(name,{}).items():
                if key in current and key not in ("last_seen","last_interaction"):
                    current[key]=value
        self.creature=states

    def save(self):
        # Keep raw dialogue, world cues and learning fragments in RAM only.
        numeric={name:{k:v for k,v in state.items() if type(v) in (float,int)
                       and k not in ("last_seen","last_interaction")} for name,state in self.creature.items()}
        data=dict(dynamics=self.dynamics.snapshot(),creature=numeric,emotion=self.e,identity={**self.identity.state,"evolution_history":[]},
                  personality=self.personality.traits,goals={**self.goals.state,"history":[]},
                  entropy=self.learning.entropy,kernel=self.kernel.K_t.tolist(),
                  turns=self.turns,timeline=self.timeline.timeline[-20:],rq=self.rq,
                  qt=self.qt,novelty=self.novelty,dream={**self.dream.state,"history":[]})
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO united_state VALUES(1,?)",(json.dumps(data,allow_nan=False),))

    @property
    def mood(self):
        m=self.e["mood"]
        return "excited" if m>=75 else "happy" if m>=60 else "sad" if m<=40 else "calm"

    def get_recent_interaction(self):
        return {"user":self.recent}

    def capabilities(self, q):
        """Offer examples of shipped features, in order of relevance to an upgrade."""
        q = " ".join(q.replace("\u2019", "'").split()).rstrip("?!., ")
        more = q in ("what else", "and what else", "anything else", "tell me more", "go on")
        if more and self.feature_page is None:
            return None
        if not more and q not in ("/abilities", "what's new", "what's new with you",
                                  "what are your capabilities", "what are your abilities",
                                  "what did the upgrade change", "what did the update change",
                                  "what new things can you do", "what did you learn to do", "what can you do that you couldn't do before") and not re.fullmatch(
            r"(?:so[, ]+)?what (?:else )?(?:can you do|are you able to do)"
            r"(?: now| today| since (?:the |your )?(?:upgrade|update)| with the upgrade)?"
            r"(?: that you (?:couldn't|could not|weren't able to|couldn't do|could not do|weren't able to do)"
            r"(?: before| previously| back then)?)?", q):
            return None
        pages = []
        if callable(getattr(self.changes, "answer", None)):
            pages.append("I can compare my saved measurements across sessions. I can also recognize when you're celebrating something and respond to what you accomplished.")
        if callable(getattr(self.feedback, "finish", None)):
            pages.append("I can keep a question open and come back to it when a new lesson fills the gap. Try teaching me that Pip is a pigeon, ask if Pip can fly, then tell me pigeons can fly.")
        if callable(getattr(self.feedback, "associations", None)):
            pages.append("I can remember how something makes you feel. Teach me 'Rain makes me happy', then say 'I saw rain today'.")
        if callable(getattr(self.dynamics, "reflect", None)):
            pages.append("I can run a reflection cycle with /reflect, describe a scene with /scene, or show you how a reply was chosen with /flow.")
        pages.append("I can solve equations and show my steps. Try 'solve 2x + 3 = 11', then 'show steps'. I can also answer questions about a passage you give me with /paste.")
        if q == "/abilities":
            self.feature_page = None
            return "\n".join(pages)
        if more or ("what else" in q and self.feature_page is not None):
            self.feature_page = (self.feature_page + 1) % len(pages)
        else:
            self.feature_page = 0
        if self.feature_page == 0 and ("before" in q or "upgrade" in q or "new" in q or "update" in q):
            return ("Since my last update, I can recognize a celebration and respond to what you accomplished. "
                    "I also keep track of my recent replies so I'm less likely to ask you the same question. "
                    "I can also compare saved measurements from different sessions.")
        return pages[self.feature_page]

    def inspect(self,text):
        report = self.meta.command(text)
        if report is not None:
            return report
        article = self.wiki.command(text)
        if article is not None:
            return article
        q=text.strip().lower().rstrip("?.!")
        i=self.identity.state
        if q in ("what did you dream", "what did you dream about", "tell me your dream",
                 "tell me about your dream", "what did you dream last night", "what was your last dream", "/lastdream"):
            return self.dynamics.dreams[-1] if self.dynamics.dreams else "No saved dreams yet."
        if q in ("why did you dream that", "where did that dream come from", "what inspired that dream"):
            return self.dynamics.command("/dreamwhy")
        if q in ("/dream","what are you dreaming about") and self.dynamics.sleeping and self.dynamics.dreams:
            return self.dynamics.dreams[-1]
        features=self.capabilities(q)
        if features:
            return features
        self.feature_page=None
        comparison=self.changes.answer(self,q)
        if comparison:
            return comparison
        if q.startswith("/"):
            result=self.feedback.inspect(q) or self.dynamics.command(q)
            if result is not None:
                return result
        if q in ("/mind","/brain"):
            return (f"Turn {self.turns} | {self.mood} {self.e['mood']}/100 | curiosity {self.e['curiosity']:.0f} | "
                    f"coherence {i['coherence']:.2f} | drift {i['drift']:.2f} | {self.dream.state['mode']} | "
                    f"last route {', '.join(self.flags) or 'none this session'}")
        if q == "/emotion":
            return f"I'm feeling {self.mood}. Mood {self.e['mood']}/100. "+("; ".join(self.e["history"][-3:]) or "No recent emotional cues.")
        if q=="/bond":
            rel=self.creature.get("relationship",{})
            att=self.creature.get("attachment",{})
            return " | ".join(f"{key} {v:.2f}" for key,v in {**rel,**att}.items() if not key.startswith("last_")) or "No creature state attached."
        if q in ("/identity","/personality"):
            return " | ".join(f"{k} {v:.1f}" for k,v in self.personality.traits.items())+f" | warmth {i['traits']['warmth']:.2f} | entropy {i['entropy']:.2f}"
        if q in ("/goals","what are your goals","what do you want to do"):
            if hasattr(self,'research') and self.research.goal():
                return 'Research: '+self.research.goal()
            return ", ".join(self.goals.state["active_goals"]) or "I haven't settled on a goal yet."
        if q in ("/world","where are we","describe our surroundings"):
            return "Based on this conversation: "+self.world.describe()
        if q in ("/dream","what are you dreaming about"):
            d=self.dream.express()
            return d["description"] if d else "I'm awake."
        if q=="/kernel":
            return f"Kernel RQ {self.rq:.4f} | QT influence {self.qt[0]:.5f}, {self.qt[1]:.5f} | learning entropy {self.learning.entropy:.2f} | novelty {self.novelty:.2f}"
        if q=="/timeline":
            return "\n".join(self.timeline.timeline[-8:]) or "No turns yet."
        if q=="/engines":
            return ("Governors: emotion, context, social, topic, semantics, memory, math. "
                    "Try /abilities /changes /flow /focus /feelings /systems /mind /emotion /bond /identity /goals /world /dream /kernel /timeline. "
                    "Math runs in the isolated calculator. Reading notes stay in this session.")

    def math_reply(self,calculator,text):
        pure=self.math.is_math(text.strip())
        if pure and text.strip().endswith("=") and text.count("=")==1:
            text=text.strip()[:-1]
        result=calculator.reply(text)
        if result is not None:
            self.flags=["math" if pure else "calculator"]
        return result

    def advance(self,text,curiosity=None,*,defer_save=False):
        self.meta.select(None)
        self.dynamics.wake()
        self.feedback.begin(text)
        q=text.strip().lower()
        self.recent=q
        self.flags=[]
        if self.context.breaks_context(q):
            self.flags.append("context change")
        self.fixed=self.memory.detect_fixation(self)
        if self.fixed:
            self.flags.append("repetition")
        self.factual=self.semantic.requires_semantic_mode(q) or self.topic.is_topic(q)
        if re.match(r"^(?!i |we |you |it |she |he |they )[a-z'-]+ (?:is|are|have|has|can|cannot|means) ",q):
            self.factual=True
        if self.factual:
            self.flags.append("knowledge")
        self.is_social=self.social.is_social(q) and bounded_word(q,self.social.greeting_words+self.social.affection_words+self.social.social_phrases)
        if self.is_social:
            self.flags.append("social")
        question=q.endswith("?") or re.match(r"^(how|what|who|why|can|do|does|did|where|when|are|is|would|could|tell me|describe|define)\b",q)
        if question:
            self.flags.append("question")
        self.signal="" if self.feedback.turn.route in ("association","feeling recall") or question or self.factual or self.fixed else q
        words=self.emotion.emotion_words+self.emotion.positive_words
        cues=" ".join(w for w in words if bounded_word(self.signal,[w]) and
                      not re.search(r"\b(?:not|never|don't|isn't|wasn't) (?:very |really )?"+w+r"\b",q))
        if curiosity is not None:
            self.e["curiosity"]=max(0,min(100,curiosity))
        before_cues=self.e["mood"]
        self.e=self.emotion.compute(cues,self.e)
        self.reflection.record(cues,before_cues)
        self.e["history"]=self.e["history"][-12:]
        self.steady=self.emotion.requires_stabilization(self.e,cues)
        if self.steady:
            self.flags.append("emotion")
        if not self.fixed:
            self.learning.update(text, getattr(getattr(self, "dream_concepts", None), "graph", ()))
        self.turns+=1
        i=self.identity.update(self.identity.state,self.e)
        i["coherence"]=update_coherence(i,self.e,self.learning)
        self.personality.compute(self.e,i,self.learning)
        self.goals.update(self.e,i,self.learning)
        self.dream.update(i)
        self.dynamics.set_mode(self.dream.state["mode"])
        self.novelty=compute_novelty(self.learning.recent_word,i["drift"],self.learning.entropy,self.e["curiosity"])
        physics=self.kernel.step(i["drift"],self.learning.entropy,self.e["curiosity"],self.e["mood"])
        self.rq=physics["rq"]
        self.qt=qt_personality(np.array(self.e["vector"])).tolist()
        self.event=None
        if self.signal:
            self.world.update(self.signal)
            self.event=self.world.generate_event(self.signal)
            if self.event:
                self.flags.append("scene")
        self.dynamics.tick(text)
        if not self.flags:
            self.flags.append("conversation")
        self.timeline.add(f"{self.turns}. {', '.join(self.flags)} | mood {self.e['mood']} | coherence {i['coherence']:.2f} | {self.dream.state['mode']}")
        for history in (self.timeline.timeline,self.personality.history,self.learning.learning_history,
                        self.learning.memory,self.world.state["events"],self.world.state["history"],
                        i["evolution_history"],self.goals.state["history"],self.dream.state["history"],self.dream.state["residue"]):
            del history[:-40]
        if not defer_save:
            self.save()

    def fallback(self,text,reaction):
        # Only affects fallback speech. The reader, native answers and teaching keep priority.
        if self.fixed:
            return "I may be repeating myself. What should we focus on?"
        if self.factual:
            return self.topic.topic_response(text)
        if self.is_social:
            return self.social.social_response(text)
        if self.event:
            return self.event
        if self.steady and self.e["mood"]<=40:
            return "That sounds hard. Do you want to talk about what happened?"
        if "Restore emotional balance" in self.goals.state["active_goals"] and self.e["mood"]<50:
            return "Could we take this slowly? What's on your mind?"
        if self.dynamics.auto and self.signal and self.dynamics.reflection.get("thought"):
            return self.dynamics.reflection["thought"]
        if self.novelty>.6 and not self.steady:
            ask=maybe_ask_question(self.identity.state,text)
            if ask:
                return ask+"?"
        return reaction
