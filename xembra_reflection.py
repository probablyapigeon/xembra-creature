"""Native explanations. Keep recent evidence in RAM, separate from chat logs."""
import re
from collections import deque


def normalize(text):
    q = text.lower().replace("’", "'").strip()
    if q.startswith("xembra:"):
        q = re.split(r"[.!?]\s+", q)[-1].lstrip("- ")
    q = re.sub(r"[^\w' -]+", " ", q)
    q = " ".join(q.split())
    q = re.sub(r"^(?:hey |so |okay |ok |and |xembra |girl |please )+", "", q)
    q = re.sub(r"^(?:(?:can|could|would) you )?(?:tell me |remind me |explain to me )", "", q)
    return re.sub(r" (?:please|girly|girl|friend|right now)$", "", q)


class Reflection:
    def __init__(self, mind):
        self.m = mind
        self.reset()

    def reset(self):
        self.previous = None
        self.events = deque(maxlen=6)
        self.last = None

    def record(self, cues, before):
        m = self.m
        turn = m.feedback.turn
        old = m.feedback.old_mood
        after = m.e["mood"]
        if before != old and turn.recalled:
            self.events.append((m.turns+1, f"remembering {turn.subject} ({turn.recalled})", old, before))
        if cues:
            self.events.append((m.turns+1, f"detecting '{cues}'", before, after))

    def mood(self):
        n = self.m.e["mood"]
        rule = "75 or higher" if n >= 75 else "60 to below 75" if n >= 60 else "40 or lower" if n <= 40 else "above 40 and below 60"
        intro = f"My simulated mood is {n:g}/100. I call scores of {rule} {self.m.mood}."
        change = next((event for event in reversed(self.events) if event[2] != event[3]), None)
        if change:
            t, cue, a, b = change
            when = "After" if cue.startswith("idle recovery") else "On"
            intro += f" {when} turn {t}, {cue} moved it from {a:g} to {b:g}."
        else:
            intro += " I have no recent recorded change to explain it."
        if self.events and self.events[-1] != change:
            t, cue, a, b = self.events[-1]
            intro += f" On turn {t}, {cue} left it at {b:g}."
        return intro

    def metrics(self):
        state = self.m.identity.state
        score = self.m.creature.get("identity", {}).get("self_coherence")
        extra = "" if score is None else f" My separate identity stability signal, self_coherence, is {score:.2f}."
        return (f"My /mind coherence is {state['coherence']:.2f}. It compares drift ({state['drift']:.2f}) "
                f"with scaled curiosity and subtracts a penalty for learning entropy ({self.m.learning.entropy:.2f}). "
                "A low value alone doesn't diagnose a malfunction." + extra)

    def answer(self, text):
        q = normalize(text)
        match = lambda pattern: re.fullmatch(pattern, q)
        if self.last and match(r"why|how come|why (?:did|do) you say (?:that|this)|what (?:did|do) you mean(?: by (?:that|steady))?|explain (?:that|your last (?:answer|reply))|how do you know|tell me more"):
            return self.last
        if match(r"what did you (?:just )?say|repeat that") and self.previous:
            return "repeat", self.previous
        reverse = match(r"(?:what|which things|what things) (?:makes?|made|gets?|got) me (?:feel )?(\w+)|what (?:cheers me up|brings me joy)")
        if reverse:
            feeling = reverse[1] or "happy"
            known = self.m.feedback.associations()
            if feeling not in self.m.emotion.positive_words + self.m.emotion.emotion_words:
                return
            names = [k for k,v in known.items() if v == feeling]
            if not names:
                return "reverse recall", f"I don't have a saved association for {feeling} yet. What makes you feel {feeling}?"
            return "reverse recall", f"You taught me that {', '.join(names)} {'makes' if len(names)==1 else 'make'} you feel {feeling}."
        check = match(r"does (.+) make me (?:feel )?(\w+)")
        if check and check[2] in self.m.emotion.positive_words + self.m.emotion.emotion_words:
            name, feeling = check.groups()
            value = self.m.feedback.associations().get(name)
            if not value:
                return "feeling recall", f"I don't have a saved feeling for {name}."
            return "feeling recall", ("Yes. " if value == feeling else "I have a different entry. ") + f"You said {name} makes you feel {value}."
        forward = match(r"(?:how (?:do i feel (?:about|around|when i see)|does (.+?) make me feel)|what feeling do i associate with)(?: (.+))?")
        if forward:
            name = forward[1] or forward[2]
            if name:
                self.m.feedback.turn.subject = name
                value = self.m.feedback.associations().get(name)
                return "feeling recall", (f"You said {name} makes you feel {value}." if value else f"I don't have a saved feeling for {name}.")
        if match(r"(?:what|which) (?:words?|cues?|inputs?) (?:changed|affected|influenced) your mood|why (?:do you feel|are you feeling) (?:this|that) way|what made you feel (?:this|that) way|how come you(?: are|\x27re) (?:excited|sad|happy|calm)|(?:why (?:are you|do you feel|you are)|what (?:made|makes|got) you)(?: feeling| feel)? (?:so |this )?(?:excited|sad|happy|calm|that way|like that)|what (?:changed|affected|influenced) your mood|why (?:is your mood|are you feeling) (?:so )?(?:high|low|like this)|(?:explain|what is|what's) your mood"):
            return "mood evidence", self.mood()
        if match(r"(?:why (?:is|isn't) your|what(?:'s| is| does) your|explain your|how (?:is|do you calculate) your) (?:self[- ]?)?coherence(?: (?:mean|work|so low|low|high|so high|score))?|why (?:are you|do you feel|did you say you feel) (?:so )?steady(?: inside)?"):
            return "measurements", self.metrics()
        if match(r"(?:what(?:'s| is)|how (?:high )?is|explain) your (?:internal state|curiosity|drift|measurements|current state)|how curious are you"):
            return "measurements", (f"My mood is {self.m.e['mood']:g}/100 and curiosity is {self.m.e['curiosity']:.1f}/100. "
                "At 60 or higher, curiosity can make me pick a longer explanation when recalling a subject. " + self.metrics())
        if match(r"what (?:do|can) you (?:understand|know|tell me|say) about yourself|do you (?:understand|know) yourself|what does (?:it mean to understand yourself|understanding yourself mean)|how (?:do|can) you understand yourself"):
            note = self.last[1] if self.last and self.last[0]=="identity evidence" else self.metrics()
            return "self explanation", "I can inspect some of my own programmed signals. " + note + " That doesn't establish self-awareness."
        if match(r"who are you|what are you|describe yourself|tell me about yourself|what (?:can't you do|can you not do|are your (?:limits|limitations))|what can you do (?:without qwen|on your own|by yourself)|how do you work"):
            return "self description", ("I'm Xembra, a local Python program. With Qwen off I can remember taught facts, "
                "follow links between them, calculate and summarize passages. I use language patterns, so I can miss a rephrased question. "
                "My mood is simulated and I can't see your room.")

    def observe(self, answer, source):
        self.previous = answer
        if source == "repeat":
            return
        self.last = None
        if source == "fallback" and "I feel steady inside" in answer:
            score = self.m.creature.get("identity", {}).get("self_coherence")
            if score is not None and score > .8:
                self.last = "identity evidence", (f"I said 'steady' because my self_coherence was {score:.3f}, above 0.8. "
                    "That made a prewritten line eligible. It's separate from /mind coherence.")
        elif source == "social" and "I'm feeling" in answer:
            self.last = "mood evidence", self.mood()
        elif source == "self description":
            self.last = "capability evidence", "You can check my saved facts with /memory, my associations with /feelings and the route behind a reply with /flow."
        elif source == "self explanation":
            self.last = "measurement evidence", "I read numbers from my simulation and use rules to turn them into words. For example, " + self.mood()
        elif source in ("measurements","mood evidence","identity evidence"):
            self.last = source, answer
        elif source in ("reverse recall","feeling recall") or self.m.feedback.turn.route == "feeling recall":
            self.last = "memory evidence", "I checked the feeling links you taught me in /feelings. " + answer
