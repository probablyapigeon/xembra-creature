"""Turn feedback for the local conversation. Only explicit lessons enter long-term memory."""
from dataclasses import dataclass
import re

from xembra_concepts import cap, join, phrase, sentence


@dataclass
class Evidence:
    route: str = "conversation"
    subject: str = ""
    fact: tuple = ()
    depth: int = 0
    recalled: str = ""
    policy: str = ""


class Feedback:
    """One per Mind. Transient focus and question state stay out of saved diagnostics."""
    def __init__(self, mind):
        self.m = mind
        self.db = mind.db
        self.db.execute("CREATE TABLE IF NOT EXISTS associations(subject TEXT PRIMARY KEY, feeling TEXT)")
        self.turn = Evidence()
        self.pending = None
        self.focus = ""
        self.used = []
        self.last = "No completed conversation turn yet."
        self.cooldown = {}

    def forgotten(self, key):
        with self.db:
            self.db.execute("DELETE FROM associations WHERE subject=?", (key,))
        self.focus = ""
        self.pending = None
        self.used.clear()
        self.cooldown.clear()
        self.last = "Conversation focus cleared."
        self.turn = Evidence()

    def associations(self):
        return dict(self.db.execute("SELECT subject, feeling FROM associations ORDER BY subject"))

    def inspect(self, q):
        if q == "/flow":
            return self.last
        if q == "/feelings":
            return "\n".join(f"{cap(s)}: {f}" for s,f in self.associations().items()) or "No taught associations."
        if q == "/focus":
            if self.pending:
                s,v,o = self.pending
                return "Open question: whether "+cap(s)+" "+phrase(s,v,o,True)+"."
            return "Current topic: "+(self.focus or "none")+"."

    def begin(self, text):
        self.turn = Evidence()
        t = self.turn
        q = text.lower().strip().rstrip(".!?").replace("’","'")
        self.before = self.m.e["curiosity"]
        self.old_mood = self.m.e["mood"]
        self.cooldown = {k:v-1 for k,v in self.cooldown.items() if v>1}
        teaching = re.fullmatch(r"([\w'-]+(?: [\w'-]+){0,3}) makes me (?:feel )?([\w'-]+)", q)
        if teaching and not text.rstrip().endswith("?") and teaching[1].split()[0] not in (
                "what","who","why","when","if","nothing","it","that","this","how"):
            t.route = "association"
            t.subject, self.feeling = teaching.groups()
            return
        recall = re.fullmatch(r"how does (.+?) make me feel",q)
        if recall:
            t.route,t.subject = "feeling recall",recall[1]
            return
        # Only first-person encounters and short callbacks trigger affective recall.
        encounter = re.fullmatch(
            r"(?:i (?:saw|met|visited|found|miss|remember|was thinking about|dreamed about)|"
            r"i'm thinking about|remember|let's talk about) (.+?)(?: today| again| yesterday)?",q)
        if encounter:
            t.subject = encounter[1]
            if t.subject in ("it","him","her","them","that"):
                t.subject = self.focus
            if not t.subject or " means " in q:
                return
            t.route="encounter"
            feeling = self.associations().get(t.subject)
            if feeling:
                t.recalled=feeling
                if t.subject not in self.cooldown and not text.rstrip().endswith("?"):
                    direction=1 if feeling in self.m.emotion.positive_words else -1
                    self.m.e["mood"]=max(0,min(100,self.old_mood+direction*3))
                    self.cooldown[t.subject]=5
                    self.m.flags.append("affective recall")

    def answer(self, text, concepts):
        t=self.turn
        q=text.strip().lower().rstrip("?.!").replace("’","'")
        if t.route=="association":
            allowed=self.m.emotion.positive_words+self.m.emotion.emotion_words
            if self.feeling not in allowed:
                return "I can remember these feelings: "+", ".join(allowed)+"."
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO associations VALUES(?,?)",(t.subject,self.feeling))
            self.cooldown.pop(t.subject,None)
            return f"I'll remember that {cap(t.subject)} makes you feel {self.feeling}."
        # An explicitly named current feeling can recall a previous positive event.
        feeling=re.fullmatch(r"i (?:feel|am feeling) ([a-z]+)",q)
        if feeling and feeling[1] in self.m.emotion.positive_words:
            related=[s for s,v in self.associations().items() if v==feeling[1]]
            if related:
                t.route="emotion to memory"
                t.subject=self.focus if self.focus in related else related[0]
                return f"Is that connected to {cap(t.subject)}, or did something else make you feel {feeling[1]}?"
        if t.route=="feeling recall":
            value=self.associations().get(t.subject)
            return (f"You said {cap(t.subject)} makes you feel {value}." if value
                    else f"You haven't told me how {cap(t.subject)} makes you feel.")
        family=re.fullmatch(r"who(?: is|'s) (?:your|xembra's) ([\w'-]+)",q)
        if family:
            people=[s for s in concepts.graph if any(
                pos and obj=="xembra's "+family[1] for _,_,obj,pos in concepts.graph[s])]
            if people:
                t.route="relationship"
                t.subject=people[0]
                return "You told me my "+family[1]+" is "+join([cap(s) for s in people])+"."
        if q in ("what are you curious about","what do you want to learn") and self.pending:
            s,v,o=self.pending
            t.route="open question"
            return f"I'm wondering whether {cap(s)} {phrase(s,v,o,True)}."
        if q in ("tell me more","what else","what else do you remember","go on") and self.focus:
            t.subject=self.focus
            t.route="continuation"
        if t.route not in ("encounter","continuation"):
            return
        subject=t.subject
        if subject!=self.focus:
            self.used.clear()
        candidates=concepts.infer(subject)
        choices=[(key,pos,path) for key,(pos,path) in candidates.items() if key not in self.used]
        if not choices and t.route=="continuation" and candidates:
            return f"That's all I can infer about {cap(subject)} so far."
        if not choices and not t.recalled:
            if candidates:
                return f"That's all I can infer about {cap(subject)} so far."
            return
        lines=[]
        if t.recalled and t.route=="encounter":
            lines.append(f"You told me {cap(subject)} makes you feel {t.recalled}.")
        if choices:
            # High curiosity favors a longer inference. Otherwise prefer direct evidence.
            explore=self.m.e["curiosity"]>=60 or "Explore new environments" in self.m.goals.state["active_goals"]
            key,pos,path=sorted(choices,key=lambda item:len(item[2]),reverse=explore)[0]
            self.used.append(key)
            t.depth=len(path)
            concepts.topic=subject
            concepts.proof=path
            lines.append(cap(sentence((subject,*key,pos),subject in concepts.classes,concepts.mass))+".")
        if t.route=="encounter" and not text.rstrip().endswith("?"):
            i=self.m.identity.state
            if self.m.e["mood"]<=40 or "Restore emotional balance" in self.m.goals.state["active_goals"]:
                t.policy="gentle"
                lines.append("Do you want to talk about it?")
            elif self.m.dynamics.energy<20:
                t.policy="brief"
            elif i["traits"]["warmth"]>.55 or self.m.creature.get("relationship",{}).get("bond",0)>.6:
                t.policy="connection"
                lines.append("How did that feel for you?")
            else:
                t.policy="explore"
                lines.append(f"What stands out to you about {cap(subject)}?")
        return " ".join(lines)

    def finish(self, concepts, source, answer):
        t=self.turn
        if t.route=="conversation":
            t.route=source
        if source=="reader":
            self.focus=""
            self.used.clear()
        # Check a pending question against the current graph, including inherited facts.
        resolved=False
        if self.pending and t.route in ("lesson","definition"):
            s,v,o=self.pending
            concepts.refresh({})
            evidence=concepts.infer(s).get((v,o))
            resolved=evidence is not None
            if resolved:
                self.pending=None
                truth,proof=evidence
                t.subject=s
                t.depth=len(proof)
                concepts.topic=s
                concepts.proof=proof
                if len(proof)>1:
                    claim=sentence((s,v,o,truth),s in concepts.classes,concepts.mass)
                    answer+=" That answers our earlier question. "+cap(claim)+"."
        if t.route=="unknown" and t.fact:
            repeat=self.pending==t.fact
            self.pending=t.fact
            change=0 if repeat else 6
        elif resolved:
            change=-4
        elif t.route in ("lesson","definition"):
            change=2
        elif t.depth>1:
            change=1
        else:
            change=0
        m=self.m
        c=m.e["curiosity"]
        # Small return toward baseline prevents a stream of lessons pinning curiosity.
        c=max(0.,min(100.,c+change+.03*(50-c)))
        m.e["curiosity"]=m.identity.state["curiosity"]=c
        m.e["vector"][1]=c/100.
        if resolved:
            t.route="gap resolved"
        if t.subject and self.focus!=t.subject:
            self.used.clear()
            self.focus=t.subject
        if t.route in ("lesson","definition","gap resolved"):
            self.used.clear()
        if t.route=="proof" and t.fact:
            self.used.append(t.fact[1:])
            self.used=self.used[-32:]
        m.flags.append(t.route)
        if m.timeline.timeline:
            m.timeline.timeline[-1]+=f" | {t.route} | curiosity {c:.1f}"
        self.last=(f"Turn {m.turns} | {t.route} | focus {t.subject or '-'} | "
                   f"proof steps {t.depth} | recalled feeling {t.recalled or '-'} | "
                   f"mood {self.old_mood:g} -> {m.e['mood']:g} | curiosity {self.before:.1f} -> {c:.1f} | "
                   f"response {t.policy or source}")
        m.save()
        return answer
