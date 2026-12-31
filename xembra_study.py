"""Extract small, source-linked reading notes from the current article only."""
from dataclasses import dataclass
import re
from xembra_concepts import cap, sentence, singular


@dataclass(frozen=True)
class Claim:
    relation: str
    value: str
    part: int


def extract(title, parts):
    # Match complete constructions only. Never treat an unrecognized clause as true.
    subject = re.escape(title)
    for number, paragraph in enumerate(parts[:6]):
        lead = re.sub(r" \([^()]{1,100}\)", "", paragraph)
        lead = re.sub(r", also (?:known|referred to) as [^,]+,", "", lead)
        match = re.match(subject + r" (?:is|are|was|were) (.+?)(?:[.] |[.]$)", lead, re.I)
        if match:
            body = match[1]
            kind = re.split(r" (?:developed|created|written|designed|published|directed|produced|founded|consisting|based|located|in which|by which|wherein|that|which) ", body)[0]
            if kind not in ("the phenomenon","a phenomenon","a process","the process") and 2 <= len(kind.split()) <= 12 and not re.search(r"\b(?:not|never|possibly|sometimes|often)\b|[,;:]", kind):
                yield Claim("category", kind, number)
            agent = re.search(r"\b(developed(?: and published)?|created|written|designed|directed|produced|founded) by ([^,;.]+?)(?: and owned by | in \d{4}\b|$)", body)
            if agent and not re.search(r"\b(?:not|never|possibly|allegedly)\b", body) and agent[2][0].isupper():
                yield Claim(agent[1], agent[2], number)
            members = re.search(r" consisting of ([^.;]+)$", body)
            if members and len(members[1]) < 90:
                yield Claim("members", members[1], number)
            focus = re.search(r"wherein researchers examine (.{5,120}?), through the use of (.+)$", body)
            if focus:
                yield Claim("research", focus[1], number)
            process = re.search(r"by which .+? convert ([\w -]+?) (?:— [^—]+ — )?into (?:the )?([\w -]+?)(?: necessary |$)", body)
            if process:
                yield Claim("conversion", process[1] + " into " + process[2], number)
            limit = re.search(r"in which (.{4,100}?) cannot be (.{3,130}?)(?:, even if|, even when|$)", body)
            if limit:
                yield Claim("constraint", limit[1] + " cannot be " + limit[2], number)
        character = re.search(r"\b(?:story|series|plot|narrative) (?:centers|focuses) on (?:the main character|the protagonist), ([^,.]+),", lead, re.I)
        if character:
            yield Claim("protagonist", character[1], number)


def render(title, claim):
    role, value = claim.relation, claim.value
    if role == "category":
        return f"The article describes {title} as {value}."
    if role == "members":
        return f"{title} includes {value}."
    if role == "research":
        return f"Researchers in this field study {value}."
    if role == "conversion":
        return f"The key transformation in {title.lower()} is the conversion of {value}."
    if role == "constraint":
        return f"The key point is that {value}."
    if role == "protagonist":
        return f"The story follows {value}."
    return f"{value} {role} {title}."


def connections(concepts, parts, title):
    if concepts is None:
        return []
    # Read current facts again so edits and /forget take effect immediately.
    concepts.refresh({})
    words = set()
    for text in [title, *parts[:3]]:
        tokens = re.findall(r"[\w'-]+", text.lower())
        for end, token in enumerate(tokens):
            for start in range(max(0,end-3),end+1):
                words.add(" ".join(tokens[start:end+1]))
                words.add(" ".join(tokens[start:end]+[singular(token)]))
    matches = []
    for subject, facts in concepts.graph.items():
        for fact in facts:
            _, verb, obj, positive = fact
            key = subject if subject in words else obj if verb=="kind" and obj in words else ""
            if len(key) < 3 or key in {"the","one","you","she","they","its","this","that","are","has","can","his"}:
                continue
            line = cap(sentence(fact, subject in concepts.classes, concepts.mass))
            matches.append((key==title.lower(), len(key), key, line))
    return [f"The article mentions “{key}”. A related lesson you taught me is “{line}.”"
            for _,_,key,line in sorted(matches,reverse=True)[:2]]


class Study:
    def __init__(self, title, parts):
        self.title = title
        self.parts = parts
        self.claims = list(extract(title, parts))
        self.used = set()
        self.evidence = []

    def reply(self, mode, concepts):
        if mode == "evidence":
            return "\n".join(f"[{i+1}] {self.parts[i]}" for i in self.evidence) or "Ask me what I learned first."
        if mode == "links":
            return " ".join(connections(concepts,self.parts,self.title)) or "I found no matching taught facts in the opening paragraphs."
        if mode == "more":
            pool = [c for c in self.claims if c not in self.used]
            if not pool:
                return "I've used the relationships I could extract. Try /wiki more for the original text."
        else:
            pool = self.claims
        self.evidence = []
        result = []
        for claim in pool:
            if claim.relation == "category" and result:
                continue
            result.append(render(self.title,claim))
            self.used.add(claim)
            if claim.part not in self.evidence:
                self.evidence.append(claim.part)
            if len(result)==3:
                break
        if not result:
            self.evidence = [0]
            return "I couldn't reliably extract a relationship. Here's the opening excerpt. " + self.parts[0]
        if mode != "more":
            result.extend(connections(concepts,self.parts,self.title)[:1])
        return " ".join(result)
