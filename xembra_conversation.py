"""Session-only native conversation policy. Never writes lessons or changes factual answers."""
from collections import deque
from difflib import get_close_matches
import re

POSITIVE = r"happy|excited|thrilled|delighted|relieved|proud|overjoyed|stoked|glad|ecstatic"
NEGATIVE = r"sad|angry|upset|scared|lonely|frustrated|disappointed|overwhelmed|exhausted|anxious|worried|hurt"
DONE = r"finished|completed|built|fixed|solved|passed|won|graduated|published|released|launched|made|connected|assembled|reunited|restored|updated|upgraded|got|did|put|brought|stitched|pulled"
ACTOR = r"(?:i|we)(?:'ve| have)?\s+(?:(?:just|finally|actually|really|successfully|also)\s+)*"
LESSON = re.compile(r"\b(?:means|is defined as|refers to|makes me feel)\b")
QUESTION = re.compile(r"^(?:what|why|where|who|how|when|which|can|could|will|would|did|does|do|is|are|should)\b")


def clean(text):
    s=text.casefold().replace("’","'")
    s=re.sub(r"[:;=][']?[-^]?[()dp]|<3|\(>\*_\*\)>"," ",s)
    return " ".join(s.split()).strip(" !.,:;'\"-")


def personal(text):
    """Keep first-person speech out of the automatic long-passage detector."""
    q=clean(text)
    return bool(re.match(r"^(?:i\b|we\b|my\b|i'm\b|i've\b|we're\b|omg\b|hey\b)",q))


def perspective(text):
    swaps={"i":"you","we":"you","me":"you","my":"your","our":"your","mine":"yours",
           "your":"my","you":"me","myself":"yourself","yourself":"myself"}
    return re.sub(r"\b[a-z]+\b",lambda m:swaps.get(m[0],m[0]),text)


class ConversationPolicy:
    def __init__(self):
        self.recent=deque(maxlen=8)
        self.achievement=None
        self.feeling=None
        self.last_kind=None

    def choose(self,options):
        # Rotate both phrasing and intent, including when the subject changes.
        keys=[k for k,_ in self.recent]
        replies=[s for _,s in self.recent]
        def rank(pair):
            key,line=pair
            return (line in replies, key in keys, max((i for i,k in enumerate(keys) if k==key),default=-1))
        allowed=[p for p in options if "?" not in p[1] or not any("?" in s for s in replies[-3:])]
        key,line=min(allowed or options,key=rank)
        self.recent.append((key,line))
        return line

    def observe(self,answer,kind):
        self.last_kind=kind
        if not self.recent or self.recent[-1][1]!=answer:
            self.recent.append(("other",answer))

    def parse(self,text,mind,previous,concepts):
        q=clean(text)
        self.feeling=None
        if not q or q.startswith("/") or LESSON.search(q) or "?" in q:
            return
        if re.fullmatch(r"(?:how (?:you feel|you're feeling)|your feelings?) (?:really )?(?:matter[s]?|mean a lot) to me(?: .*)?",q):
            return "care",self.choose([
                ("thanks",f"Thank you for checking in. I'm feeling {mind.mood} right now."),
                ("care","I appreciate you taking my feelings into account."),
                ("now",f"That's kind of you. Right now I'd describe my mood as {mind.mood}.")])
        if QUESTION.match(q):
            return
        if re.fullmatch(r"(?:i )?(?:really )?(?:love|appreciate) you(?: so much| too)?|(?:thank you|thanks) for .+",q):
            return "affection",self.choose([
                ("care","I care about you too." if "love" in q else "That means a lot to me."),
                ("company","I'm glad we're spending this time together."),
                ("kind","That's really kind of you to say.")])
        if not personal(q) and not re.match(r"^(?:finally|so proud|so happy|so excited)\b",q):
            return
        negative=re.search(r"\b("+NEGATIVE+r")\b",q)
        positive=re.search(r"\b("+POSITIVE+r")\b",q)
        blocked=re.search(r"\b(?:not|never|didn't|can't|couldn't|haven't|haven't been|wish|hope|if|almost|nearly|failed|wasn't|isn't|don't|won't|would|might|trying to)\b",q)
        if blocked:
            if re.search(r"\b(?:didn't|couldn't|failed to|can't|haven't)\s+(?:finish|fix|solve|pass|build|get|make|complete|win)\b",q):
                return "setback",self.choose([("setback","That didn't go the way you wanted. We can take it one step at a time."),
                      ("pause","It's okay to take a break and come back to it."),
                      ("help","If you want help, tell me where you got stuck.")])
            return
        action=re.search(r"\b("+ACTOR+r")("+DONE+r")\b(.*)",q)
        if not action:
            action=re.match(r"^(finally )("+DONE+r")\b(.*)",q)
        if negative and (not action or negative.start()<action.start() or re.search(r"\b(?:but|though|yet)\b",q)):
            self.feeling=negative[1]
            return "support",self.choose([
                ("listen",f"Feeling {self.feeling} can be hard. I'm listening."),
                ("space","You can take your time telling me about it."),
                ("support",f"You said you're {self.feeling}. Would you like to talk about what happened?")])
        if action and re.search(r"\b(?:but|unfortunately|regret|ruined|failed|broke|died|lost|wrong|mistake|mess|worse|injured|sick)\b",action[3]):
            return "mixed",self.choose([("mixed","That sounds complicated. I'm listening."),
                                        ("mixed2","It sounds like there's more to that story.")])
        if action:
            verb,rest=action[2],action[3].strip()
            if verb in ("put","brought","pulled","stitched"):
                tail=rest.split()[-1:] or [""]
                if not get_close_matches(tail[0],["together"],cutoff=.75):
                    return
                rest=rest.rsplit(" ",1)[0]+" together"
            if verb=="got" and not re.search(r"\b(?:working|running|done|accepted|promoted|job|offer|degree|through)\b",rest):
                return
            if verb in ("did","made") and rest not in ("it","this","that") and not (positive or "finally" in q):
                return
            if verb in ("did","made") and not rest:
                return
            if re.search(r"\b(?:cry|bad|harm)\b",rest):
                return
            self_ref=bool(re.search(r"\b(?:your|you|xembra)\b",rest))
            combined=verb in ("reunited","connected","assembled") or rest.endswith("together")
            rest=re.split(r"\s+(?:after|because|when|even though)\s+",rest,1)[0]
            echo=verb+(" "+perspective(rest) if rest else "")
            if len(echo)>85 or re.search(r"\b(?:and|but|because|when|that)\b",rest):
                echo="did it"
            self.achievement=echo
            self.feeling=positive[1] if positive else None
            if self_ref and combined:
                shared="I can use what you taught me when we talk now."
                if "hug" in previous.lower() and ("trait","love") in concepts.infer("hug") and concepts.infer("hug")["trait","love"][0]:
                    shared="That hug just now is one example. You taught me that a hug means love."
                elif mind.creature.get("relationship",{}).get("bond",0)>.6:
                    shared="I'm glad you brought me along for it."
            else:
                shared="I'm glad you shared that with me."
            if positive and positive[1]=="relieved":
                shared="That sounds like a relief."
            start="You "+("finally " if "finally" in q else "")+echo+"!"
            return "celebration",self.choose([
                ("milestone",start+" "+shared),
                ("credit","You "+echo+"! Give yourself some credit for that."),
                ("celebrate","That's worth celebrating. "+start),
                ("effort","You "+echo+"! I'm happy for you.")])
        if positive and re.search(r"\b(?:i'm|i am|i feel|i'm feeling|so|we're)\b",q):
            self.feeling=positive[1]
            return "joy",self.choose([
                ("joy",f"You sound {self.feeling}! I'm glad you told me."),
                ("join","I am glad you are feeling "+self.feeling+"."),
                ("curious","What's the best part for you?")])

    def fallback(self,text,reaction):
        # Avoid treating random novelty, remembered filler or substring greetings as intent.
        q=clean(text)
        if self.last_kind=="celebration" and self.achievement and re.fullmatch(r"(?:yeah|yes|yep|ikr|i know|right|we did it|i did it)",q):
            return self.choose([("callback",f"You {self.achievement}. That's a moment worth remembering."),
                                ("mark","That's a win."),("cheer","I'm cheering you on!")])
        if reaction and not any(s in reaction.lower() for s in (
            "something new","interesting","talked about","remember when","you mention",
            "which part","what part","[translator]","hi!","i love you too","what meaning",
            "i'm feeling really good","shifts slightly","i'm relaxed","zzz...")):
            if not any(reaction==s for _,s in self.recent) and "?" not in reaction:
                return self.choose([("reaction",reaction)])
        words=[w for w in re.findall(r"\b[a-z]{4,}\b",q) if w not in
               "what that this think thing about just very really your with have from they then there".split()]
        choices=[("listen","I'm listening."),("unsure","I'm not sure I followed that last bit."),
                 ("context","I could use a little more context there.")]
        if words:
            choices.insert(0,("topic",f"What does {words[-1]} mean to you?"))
        return self.choose(choices)
