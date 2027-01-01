"""Experimental symbolic language: no network, model inference, or random sampling.
Two-component complex spinors control graph attention and grammar selection.
This is a small explicit grammar, not general natural-language understanding.
"""
import cmath
import hashlib
import json
import math
import os
from pathlib import Path
import re

VERSION = 1
RELATIONS = {"am": "is", "is": "is", "are": "is", "means": "means", "likes": "likes",
             "like": "likes", "wants": "wants", "want": "wants",
             "has": "has", "have": "has", "can": "can"}
GRAMMAR = {
    "learn": ["I learned that {clause}.", "I am connecting this: {clause}."],
    "recall": ["You taught me that {clause}.", "I remember this connection: {clause}."],
    "peer": ["{teacher} taught me that {clause}."],
    "unknown": ["What does {topic} mean?", "Could you teach me something about {topic}?"],
    "feeling": ["I feel {mood} and {energy}.", "My mood is {mood}; I feel {energy}."],
}

GRAMMAR.update({
    "attention": ["I'm here. I feel {mood} and {energy}.",
                  "You have my attention. I'm feeling {energy}."],
    "acknowledge": ["Okay, I'm following you.", "All right. I'm still here with you."],
    "reaction": ["I'm listening. Was that surprise or frustration?",
                 "That sounds like a reaction to something. What happened?"],
    "repeat": ['You keep returning to "{topic}". I recognize it now, even without a definition.',
               'You have brought up "{topic}" {count} times recently. It is becoming familiar.'],
    "association": ['I connect "{topic}" with "{neighbor}" from your words, but I do not know whether their meanings are related.',
                    '"{topic}" brings "{neighbor}" back to mind from our conversation.'],
    "context": ['We went from "{previous}" to "{topic}". I am keeping track.',
                'I have added "{topic}" to the words in our conversation.'],
})

STOP = set("what who why how do does did is are a an the tell me about please remember".split())


def tokens(text):
    return re.findall(r"[\w]+(?:'\w+)?", text.lower(), flags=re.UNICODE)


def phase(text):
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big") / 2**64 * math.tau


def normalize(z):
    norm = math.sqrt(sum(abs(v)**2 for v in z))
    if not math.isfinite(norm) or norm < 1e-15:
        raise ValueError("Invalid spinor norm")
    return [v / norm for v in z]


def rx(z, angle):
    c, s = math.cos(angle / 2), math.sin(angle / 2)
    return normalize([c*z[0] - 1j*s*z[1], -1j*s*z[0] + c*z[1]])


def rz(z, angle):
    return normalize([cmath.exp(-0.5j*angle)*z[0], cmath.exp(0.5j*angle)*z[1]])


def bloch(z):
    cross = z[0].conjugate() * z[1]
    return [2*cross.real, 2*cross.imag, abs(z[0])**2 - abs(z[1])**2]


def clean(text):
    return " ".join(tokens(text))


def subject(text, speaker, listener):
    text = clean(text)
    return speaker if text == "i" else listener if text == "you" else text



def expand_contractions(text):
    text = text.lower().replace("\u2019", "'")
    for form, expanded in {"i'm": "i am", "im": "i am", "you're": "you are",
                           "we're": "we are", "they're": "they are"}.items():
        text = re.sub(r"(?<!\w)" + re.escape(form) + r"(?!\w)", expanded, text)
    return text


def parse(text, speaker, listener):
    """A deliberately limited clause parser; questions are never assertions."""
    normalized = " ".join(expand_contractions(text).strip().split()).rstrip(".!")
    if "?" in normalized or re.match(r"^(what|who|why|how|when|where|do|does|can)\b", normalized):
        return None
    match = re.fullmatch(
        r"(.+?)\s+(am|is|are|means|likes|like|wants|want|has|have|can)\s+(not\s+)?(.+)",
        normalized)
    if not match:
        return None
    s, relation, negative, obj = match.groups()
    # Reject clauses whose syntax this grammar cannot represent faithfully.
    if any(w in tokens(s) for w in ("not", "don't", "doesn't", "never")):
        return None
    return (subject(s, speaker, listener), RELATIONS[relation],
            clean(obj), bool(negative))


def edge_key(triple):
    return json.dumps(list(triple), ensure_ascii=False, separators=(",", ":"))


class LanguageEngine:
    def __init__(self, name):
        self.name = name
        angle = phase(name)
        self.spinor = [complex(math.cos(angle/2)), complex(math.sin(angle/2))]
        self.lexicon = {}
        self.graph = {}
        self.turn = 0
        self.last = ""
        self.history = []
        self.trace = {}

    def absorb(self, text):
        words = tokens(text)
        novel = sum(w not in self.lexicon for w in words) / max(1, len(words))
        for word in words:
            entry = self.lexicon.setdefault(word, {"count": 0, "next": {}})
            entry["count"] += 1
        for a, b in zip(words, words[1:]):
            counts = self.lexicon[a]["next"]
            counts[b] = counts.get(b, 0) + 1
        return novel

    def add(self, triple, source, origin=None):
        key = edge_key(triple)
        edge = self.graph.setdefault(key, {"triple": list(triple), "evidence": {},
                                           "teachers": [], "uses": 0})
        # Evidence remains attributed to its original speaker when peers relay it.
        origin = origin or source
        edge["evidence"][origin] = edge["evidence"].get(origin, 0) + 1
        if source != origin and source not in edge["teachers"]:
            edge["teachers"].append(source)
        return key

    def rotate(self, text, state):
        psi, theta, arousal, valence, perturb = state
        operations = []
        # Sequential token operators preserve word order instead of bagging words.
        for word in tokens(text):
            self.spinor = rz(self.spinor, phase(word) * (0.2 + psi))
            self.spinor = rx(self.spinor, 0.1 + 0.4*arousal)
        reflex = 0.15 + arousal + perturb
        volition = 0.15 + theta + valence
        order = ("F", "V") if theta >= perturb else ("V", "F")
        for op in order:
            self.spinor = rx(self.spinor, reflex) if op == "F" else rz(self.spinor, volition)
            operations.append(op)
        self.trace = {"operators": operations, "bloch": bloch(self.spinor)}

    def rank(self, text, state, keys=None):
        query = set(tokens(text)) - STOP
        x, y, z = bloch(self.spinor)
        psi, theta, arousal, valence, perturb = state
        def score(key):
            edge = self.graph[key]
            s, relation, obj, negative = edge["triple"]
            overlap = len(query & set(tokens(s + " " + obj)))
            p = phase(key)
            alignment = x*math.cos(p) + y*math.sin(p) + z*math.cos(p/2)
            evidence = sum(edge["evidence"].values())
            return (4*overlap + (0.2 + psi)*math.log1p(evidence)
                    + (0.2 + theta + arousal)*alignment
                    + (valence - perturb)*(-1 if negative else 1)
                    - 0.15*edge["uses"])
        candidates = list(self.graph if keys is None else keys)
        return sorted(candidates, key=lambda k: (-score(k), k))

    def clause(self, edge):
        s, relation, obj, negative = edge["triple"]
        s = "you" if s == "user" else "I" if s == self.name else s
        plural = s == "you" or (s != "I" and edge.get("plural", False))
        if relation == "is":
            verb = "am" if s == "I" else "are" if plural else "is"
            verb += " not" if negative else ""
        elif relation in {"likes", "wants", "has"}:
            base = {"likes": "like", "wants": "want", "has": "have"}[relation]
            plural = s == "I" or plural
            verb = (("do not " if plural else "does not ") + base) if negative else (base if plural else relation)
        else:
            verb = relation + (" not" if negative else "")
        return f"{s} {verb} {obj}"

    def render(self, kind, state, **slots):
        x, y, z = bloch(self.spinor)
        options = GRAMMAR[kind]
        # No sampling: state projection selects a grammatical production.
        index = int(abs(x + 2*y + 3*z + sum(state)) * 1000) % len(options)
        sentence = options[index].format(**slots)
        if sentence == self.last and len(options) > 1:
            sentence = options[(index+1) % len(options)].format(**slots)
        self.last = sentence
        # Recursive output feedback changes future attention, not factual evidence.
        self.spinor = rz(rx(self.spinor, 0.07 + state[0]*0.1), phase(sentence)*0.1)
        return sentence


    def canonicalize(self, text):
        text = expand_contractions(text)
        def resolve(match):
            word = match[0].lower()
            if not re.search(r"(.)\1{2,}", word):
                return word
            # Only join an elongated form to an unambiguous known spelling.
            signature = re.sub(r"(.)\1+", r"\1", word)
            candidates = [w for w in self.lexicon
                          if not re.search(r"(.)\1{2,}", w)
                          and re.sub(r"(.)\1+", r"\1", w) == signature]
            return candidates[0] if len(candidates) == 1 else word
        return re.sub(r"[\w]+(?:'\w+)?", resolve, text)

    def conversational_reply(self, text, state, mood, energy):
        phrase = clean(text)
        if phrase in {"hi", "hello", "hey", "guys", "hey guys"}:
            return self.render("attention", state, mood=mood, energy=energy)
        if phrase in {"okay", "ok", "alright", "all right", "yes", "yeah"}:
            return self.render("acknowledge", state, mood=mood, energy=energy)
        if phrase in {"omg", "ugh", "wow", "oh"}:
            return self.render("reaction", state, mood=mood, energy=energy)
        return None

    def unfamiliar(self, text, state):
        content = list(dict.fromkeys(w for w in tokens(text) if w not in STOP))
        topic = " ".join(content)[:100] or "that"
        # A topic's dictionary entry remembers that clarification was already requested.
        entries = [self.lexicon[w] for w in content if w in self.lexicon]
        recent_questions = sum(
            "mean?" in h["reply"] or "teach me something" in h["reply"]
            for h in self.history[-30:])
        previously_asked = any(e.get("asked", False) for e in entries)
        # Old saved histories also prevent a fresh clarification loop after upgrade.
        prior_inputs = [set(tokens(self.canonicalize(h["input"]))) for h in self.history]
        repeated = previously_asked or any(set(content) <= old for old in prior_inputs)
        if not repeated and recent_questions < 2:
            for entry in entries:
                entry["asked"] = True
            return self.render("unknown", state, topic=topic)
        associations = {}
        for word in content:
            # Morphological links remain observations, not definitions.
            if word.endswith("ing") and word[:-3] in self.lexicon:
                associations[word[:-3]] = self.lexicon[word[:-3]]["count"]
            for neighbor, count in self.lexicon.get(word, {}).get("next", {}).items():
                if neighbor not in content and neighbor not in STOP:
                    associations[neighbor] = associations.get(neighbor, 0) + count
        if associations:
            ordered = sorted(associations, key=lambda w: (-associations[w], phase(w)))
            x, y, z = bloch(self.spinor)
            index = int(abs(x + y + z)*100) % len(ordered)
            return self.render("association", state, topic=topic, neighbor=ordered[index])
        if repeated:
            count = sum(1 for old in prior_inputs if set(content) <= old) + 1
            return self.render("repeat", state, topic=topic, count=count)
        previous = self.history[-1]["input"][:80] if self.history else "our conversation"
        return self.render("context", state, topic=topic, previous=previous)

    def respond(self, text, creature):
        original = text
        text = self.canonicalize(text)
        novel = self.absorb(text)
        self.turn += 1
        words = set(tokens(text))
        # Small lexical affect seed; graph propagation gives learned synonyms affect.
        pleasant = {"kind", "safe", "love", "happy", "friend", "gentle"}
        unpleasant = {"hurt", "hate", "afraid", "cruel", "danger", "sad"}
        expanded = set(words)
        for _ in range(2):
            for edge in self.graph.values():
                s, rel, obj, neg = edge["triple"]
                if not neg and rel in {"is", "means"} and s in expanded:
                    expanded.update(tokens(obj))
        affect = max(-1, min(1, len(expanded & pleasant)-len(expanded & unpleasant)))
        creature.emotional_update(0.5 + 0.3*affect)
        psi, theta, arousal, valence, perturb = creature.state
        creature.state = [min(1, psi + novel*0.06), min(1, theta + 0.03),
                          min(1, arousal + novel*0.05),
                          max(0, min(1, valence + 0.12*affect)),
                          max(0, min(1, perturb + 0.06*novel - 0.05*max(0, affect)))]
        creature.sync_emotions()
        self.rotate(text, creature.state)
        triple = parse(text, "user", self.name)
        key = self.add(triple, "user") if triple else None
        if triple:
            verb = re.search(r"\s(am|is|are|means|likes|like|wants|want|has|have|can)\s", text.lower())
            self.graph[key]["plural"] = bool(verb and verb[1] in {"are", "like", "want", "have"})
            # Known syntax supplies lexical roles; repeated clauses compress to one edge.
            for word in tokens(triple[0]):
                self.lexicon.setdefault(word, {"count": 0, "next": {}})["role"] = "subject"
            for word in tokens(triple[2]):
                self.lexicon.setdefault(word, {"count": 0, "next": {}})["role"] = "object"
        mood = "bright" if creature.state[3] > 0.6 else "low" if creature.state[3] < 0.3 else "settled"
        energy = "energetic" if creature.state[2] > 0.6 else "quiet"
        social = self.conversational_reply(text, creature.state, mood, energy) if not key else None
        if social:
            answer = social
        elif "feel" in words or "feeling" in words or "how are you" in text.lower():
            answer = self.render("feeling", creature.state, mood=mood, energy=energy)
        elif key:
            answer = self.render("learn", creature.state, clause=self.clause(self.graph[key]))
            opposite = edge_key((triple[0], triple[1], triple[2], not triple[3]))
            if opposite in self.graph:
                answer += " I have also learned the opposite; which claim should I trust?"
        else:
            ranked = self.rank(text, creature.state)
            relevant = [k for k in ranked if (set(tokens(text))-STOP) &
                        set(tokens(self.graph[k]["triple"][0] + " " + self.graph[k]["triple"][2]))]
            if "remember" in words:
                relevant = ranked
            if relevant:
                key = relevant[0]
                edge = self.graph[key]
                kind = "peer" if edge["teachers"] and "user" not in edge["evidence"] else "recall"
                # Teacher provenance is used even when the original source was the user.
                if edge["teachers"]:
                    kind = "peer"
                answer = self.render(kind, creature.state, clause=self.clause(edge),
                                     teacher=edge["teachers"][-1] if edge["teachers"] else "")
                edge["uses"] += 1
            else:
                answer = self.unfamiliar(text, creature.state)
        self.history.append({"input": original, "reply": answer})
        self.history = self.history[-30:]
        self.trace["selected_edge"] = key
        return answer

    def teach(self, other, state):
        # Teach only a connection the recipient lacks; never inflate evidence in loops.
        candidates = [k for k in self.graph if k not in other.graph]
        if not candidates:
            return None
        key = self.rank("", state, candidates)[0]
        edge = self.graph[key]
        copied = json.loads(json.dumps(edge))
        copied["uses"] = 0
        copied["teachers"] = list(dict.fromkeys(copied["teachers"] + [self.name]))
        other.graph[key] = copied
        text = self.clause(edge)
        other.absorb(text)
        other.rotate(text, state)
        self.spinor = rx(self.spinor, 0.13)  # Teaching also changes the teacher.
        return text

    def dump(self):
        return {"name": self.name, "spinor": [[v.real, v.imag] for v in self.spinor],
                "lexicon": self.lexicon, "graph": self.graph, "turn": self.turn,
                "last": self.last, "history": self.history}

    @classmethod
    def restore(cls, data):
        engine = cls(data["name"])
        engine.spinor = normalize([complex(*v) for v in data["spinor"]])
        if len(engine.spinor) != 2:
            raise ValueError("Spinor must have two components")
        for attr in ("lexicon", "graph", "turn", "last", "history"):
            setattr(engine, attr, data[attr])
        return engine


def save_world(path, creatures):
    data = {"version": VERSION, "agents": [
        {"engine": c.brain.dump(), "state": c.state} for c in creatures]}
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_world(path, creatures):
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != VERSION:
        raise ValueError("Unsupported memory version")
    records = {r["engine"]["name"]: r for r in data["agents"]}
    pending = []
    for c in creatures:
        r = records[c.name]
        state = r["state"]
        if len(state) != 5 or not all(isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1 for v in state):
            raise ValueError("Invalid emotional state")
        pending.append((LanguageEngine.restore(r["engine"]), state))
    for c, (brain, state) in zip(creatures, pending):
        c.brain, c.state = brain, state
        c.sync_emotions()


def run_chat(lonk_class, memory_path=None):
    path = Path(memory_path) if memory_path else Path(__file__).with_name("lonk_language_memory.json")
    creatures = [lonk_class("Lonk " + letter) for letter in "ABC"]
    for c in creatures:
        c.brain = LanguageEngine(c.name)
    try:
        load_world(path, creatures)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Could not load memory; leaving it untouched: {exc}")
        return
    print("Lonk experimental language laboratory. No models or network calls.")
    print("Teach: stars are bright | Ask: what are stars?")
    print("Address one: A: moss is soft | Teach peers: teach | Inspect: status | Exit: quit")
    print(f"Persistent memory: {path}")
    try:
        while True:
            text = input("\nYou: ").strip()
            if not text:
                continue
            if text.lower() in {"quit", "exit"}:
                break
            if text.lower() == "status":
                for c in creatures:
                    print(c.name, "state=", [round(v, 3) for v in c.state],
                          "words=", len(c.brain.lexicon), "relations=", len(c.brain.graph),
                          "Bloch=", [round(v, 3) for v in bloch(c.brain.spinor)])
                continue
            if text.lower() == "teach":
                lessons = 0
                for teacher in creatures:
                    for student in creatures:
                        if teacher is student:
                            continue
                        clause = teacher.brain.teach(student.brain, student.state)
                        if clause:
                            print(f"{teacher.name} -> {student.name}: {clause}")
                            lessons += 1
                if not lessons:
                    print("They already share all their current connections.")
            else:
                match = re.match(r"^(?:lonk\s+)?([abc]):\s*(.+)$", text, re.I)
                recipients = [creatures[ord(match[1].upper())-65]] if match else creatures
                message = match[2] if match else text
                for c in recipients:
                    print(f"{c.name}: {c.brain.respond(message, c)}")
            save_world(path, creatures)
    except (EOFError, KeyboardInterrupt):
        print()
    except OSError as exc:
        print(f"Memory could not be saved: {exc}")
        return
    print("The Lonks curl up and rest. Their language memories are saved.")
