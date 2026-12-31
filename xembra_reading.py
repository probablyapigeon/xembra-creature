"""Session-only extractive reading. Index statements from the user, never generated answers."""
import math
import re
from collections import Counter

STOP = set("""a an the and or but of to on in as for at by that this there these those it its
they them their about what which why when how where who whom was were is are be been being
can could would should do did does has have had more most you your we our us i me my tell
explain say says said some with from into out other so than then true really just know
please now also if any something anything happen happens only here all still""".split())

def terms(line):
    result=set()
    for word in re.findall(r"[a-z0-9]+",line.lower()):
        if word in STOP or len(word)<2:
            continue
        if word.endswith("s") and len(word)>4 and not word.endswith("ss"):
            word=word[:-1]
        if len(word)>6:
            word=re.sub(r"(?:ing|ed|ion|ment)$","",word).rstrip("e")
        result.add(word)
    return result

def clean(line):
    line=re.sub(r"\[\d+\]\s*|\(?https?://[^\s]+","",line)
    return " ".join(line.strip(" \t•*").split())

def ignored(text):
    return not clean(text) or text.lower().strip().startswith("loading ai-generated content")

def unprefixed(line):
    return re.sub(r"^(?:(?:so|okay|ok|well|then|and|but|wait|now)[, ]+)+", "", line, flags=re.I)

def question(line):
    line=unprefixed(line)
    return line.endswith("?") or bool(re.match(
        r"(?i)^(?:how|why|who|what|when|where|which|can|could|do|does|did|would|should|is|are|explain|describe|tell me|summari[sz]e)\b",line))

from xembra_conversation import personal

def chat_line(line):
    """Unwrap single list questions only. Explicit /paste bypasses this."""
    item = re.fullmatch(r"\s*(?:[-*•–—]|\d+[.)])\s+(.+?)\s*", line)
    if item:
        body = item[1]
        if not body.startswith("/") and (body.endswith("?") or
                (not body.endswith((".", "!")) and question(body))):
            return body
    return line


def passage(line):
    if line.startswith("/"):
        return False
    return ("\n" in line or line.startswith(("•","- ","* ")) or
            (len(line)>105 and not personal(line) and not question(line) and " means " not in line.lower()))

def heading(line):
    return 2<len(line.split())<12 and not line.endswith((".","?","!")) and (
        line.istitle() or sum(w.istitle() for w in line.split())>=3)

class Reader:
    def __init__(self):
        self.notes=[]
        self.focus=""
        self.section=""
        self.last=""

    def read(self,text):
        added=[]
        for raw in text.splitlines():
            if ignored(raw):
                continue
            line=clean(raw).removeprefix("- ")
            if heading(line) and not raw.startswith("•"):
                self.section=line
                continue
            label,sep,body=line.partition(": ")
            if not sep or len(label)>65:
                label,body="",line
            lead=re.match(r"^([\w -]{3,54}?) (?:is|refers to|describes|occurs when) ",body)
            if lead and not label and not raw.startswith("•"):
                self.focus=lead[1]
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])",body):
                if not sent or len(sent)<8:
                    continue
                row=(sent,label,self.section,self.focus)
                if row not in self.notes:
                    self.notes.append(row)
                    added.append(row)
        self.notes=self.notes[-240:]
        if not added:
            return "I've got that section. What comes next?"
        self.last=added[0][0]
        return self.summary(added)

    def summary(self,rows):
        def priority(row):
            return bool(re.search(r"\b(?:but|without|can't|cannot|instead|however|rather|unlike|so that|yet)\b",row[0],re.I))
        first=rows[0]
        second=max(rows[1:],key=priority,default=None)
        pieces=[first]
        if second and (len(first[0])<160 or len(rows)>2):
            pieces.append(second)
        if len(rows)<=2:
            split=re.split(r",? (?:so that|so|which means) ",first[0],maxsplit=1)
            if len(split)==2 and len(split[1])>15:
                effect=split[1].rstrip(".")
                return "So "+effect+". Is that because "+split[0][0].lower()+split[0][1:]+"?"
            if first[1] and first[3]:
                return "I'm connecting "+first[1]+" with "+first[3]+". "+first[0]
        return "From what you shared: "+" ".join(r[0] for r in pieces)

    def reply(self,text):
        line=text.strip()
        q=unprefixed(line.lower().rstrip("?.!"))
        if q=="/clear notes":
            self.__init__()
            return "I cleared this session's reading notes."
        if q in ("/summary","summarize","summarize that","what did you learn","what was that about"):
            return self.summary(self.notes) if self.notes else "Give me a passage first."
        if passage(line):
            return self.read(line)
        if re.match(r"^(?:how (?:are you|do (?:you|i) feel|ya|you|u)\b|do you (?:love|care|like)|what does .+ mean$)",q):
            return None
        if not self.notes or line.startswith("/"):
            return None
        if heading(line) and not question(line) and not line.lower().startswith(("what ","who ","when ","can ")):
            self.section=clean(line)
            return "I'm ready for the next section."
        keys=terms(q)
        fragment=not question(line) and q not in ("why","how","go on","what else","tell me more")
        if fragment:
            if len(keys)<2 or re.search(r"\b(?:means|is|are|has|have|can|cannot|like|love|feel)\b",q):
                return None
            if not any(len(keys & terms(sent+" "+label)) >= max(2,math.ceil(.65*len(keys)))
                       for sent,label,_,_ in self.notes):
                return None
        if q.startswith(("what is ","tell me about ","describe ")) and keys:
            if not any(keys <= terms(sent+" "+label) for sent,label,_,_ in self.notes):
                return None
        freq=Counter(w for sent,label,_,_ in self.notes for w in terms(sent+" "+label))
        candidates=[]
        follow=q in ("why","how","go on","what else","tell me more")
        if follow:
            keys=terms(self.last)
        for i,(sent,label,section,topic) in enumerate(self.notes):
            if follow and sent==self.last and not (q=="why" and ", so " in sent):
                continue
            direct=terms(sent+" "+label)
            matches=keys & direct
            score=sum(1+math.log((1+len(self.notes))/(1+freq[k])) for k in matches)
            if not matches and not (keys & terms(section)):
                continue
            score+=0.4*len(keys & terms(section))
            if q.startswith(("when","who")) and re.search(r"\b\d{4}\b",sent):
                score+=1
            if q.startswith("why") and re.search(r"\b(because|so|since|therefore)\b",sent):
                score+=1
            candidates.append((score,-i,sent))
        # A paraphrase can share no content words. Treat similarity as a lead, never a new fact.
        if not follow and len(keys)>=2 and not q.startswith(("can ","does ","is ","are ","do ")):
            from xembra_native import nearest
            score,match=nearest(q,[row[0] for row in self.notes[-80:]])
            if score>.53 and (not candidates or score>.69):
                self.last=match
                return "The closest passage I found says: "+match
        if not candidates:
            if keys & terms(self.focus) or re.search(r"\b(that|those|they|it|the passage)\b",q):
                return "I couldn't find that in the passage. Which part should I look at?"
            return None
        _,neg_index,sent=max(candidates)
        repeated=self.last==sent
        self.last=sent
        cause=re.fullmatch(r"(.+?), so (you (?:can't|cannot) .+)",sent,re.I)
        if cause and (len(keys & terms(cause[2]))>=2 or q=="why"):
            reason,limit=cause.groups()
            answer=limit[:1].upper()+limit[1:]+" "+reason+"."
            i=1-neg_index
            if i<len(self.notes) and self.notes[i][1:]==self.notes[i-1][1:]:
                extra=self.notes[i][0]
                if extra.lower().startswith(("you still","you need","instead","to do","you would")):
                    answer+=" "+extra
            if q=="why":
                return reason+"."
            if repeated and fragment:
                return "The obstacle is this: "+answer[len(limit)+1:]
            return answer
        return "The passage says: "+sent

