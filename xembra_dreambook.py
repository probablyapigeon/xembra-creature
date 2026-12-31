"""Bounded dream material, never a source of new facts or chat input."""
import random
import re
from xembra_concepts import cap, sentence, join


PLACES = ("a glass orchard", "a station beneath the sea", "a library with no ceiling",
          "a meadow of paper flowers", "a lighthouse on the moon")
ACTIONS = ("I followed", "I drew a map of", "I found a doorway behind",
           "The wind carried me toward", "I heard a song coming from")
SENSES = ("Every shadow turned the color of", "A little bell rang at the word",
          "The sky filled with letters spelling", "Someone wrote in the sand")


class DreamBook:
    def __init__(self, saved):
        self.episodes = saved.get("episodes", [])[-8:]
        self.reviews = saved.get("reviews", [])[-24:]
        self.scene = saved.get("scene", {})
        self.notes = saved.get("notes", [])
        self.strengths = saved.get("strengths", {})
        self.emotional_key = None
        self.number = saved.get("number", 0)

    def snapshot(self):
        return dict(strengths=self.strengths, episodes=self.episodes, reviews=self.reviews, scene=self.scene,
                    notes=self.notes, number=self.number)

    def encounter(self, m):
        # Keep a verb and short subject, not the chat transcript.
        if m.recent.endswith("?"):
            return
        hit = re.fullmatch(r"i (saw|met|visited|found|miss|remember) ([a-z][a-z' -]{0,51}?)(?: today| yesterday| again)?[.!]*", m.recent)
        if not hit:
            return
        verb, obj = hit.groups()
        if len(obj.split()) > 6 or obj in ("it","them","him","her","that"):
            return
        # Only retain references to concepts already taught. Do not copy
        # arbitrary first-person text into the persistent simulation state.
        known = set(m.feedback.associations())
        known.update(row[0] for row in m.db.execute(
            "SELECT subject FROM facts UNION SELECT word FROM definitions "
            "UNION SELECT object FROM facts WHERE verb='kind' AND positive=1"))
        if obj not in known:
            # Keep a known class from "a beautiful little bird", dropping modifiers.
            if not obj.startswith(("a ", "an ", "the ")):
                return
            head = obj.rsplit(" ",1)[-1]
            if head not in known:
                return
            obj = obj.split()[0] + " " + head
        self.episodes.append([m.turns, verb, obj])
        del self.episodes[:-8]

    def forget(self, name):
        def keep(row):
            return not re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", str(row), re.I)
        self.strengths.pop(name,None)
        self.episodes = list(filter(keep, self.episodes))
        self.reviews = list(filter(keep, self.reviews))
        self.notes = []

    def rehearse(self, graph, topic):
        # Resolve against live knowledge each time. Counts only affect dream order.
        graph.refresh({})
        candidates = []
        subjects = list(graph.graph)[:16]
        if topic in graph.graph:
            subjects = [topic] + [s for s in subjects if s != topic]
        for s in subjects:
            if s in ("xembra","you","i","me") or len(s)>36:
                continue
            for (v,o),(positive,path) in graph.infer(s).items():
                if len(o)>48 or "meaning " in o or o=="term of endearment":
                    continue
                fact = [s,v,o,int(positive)]
                count = self.reviews.count(fact)
                priority = (count, s!=topic, s in graph.classes, subjects.index(s),
                            v not in ("can","have","like","love"), -len(path))
                candidates.append((priority, fact, path))
        if not candidates:
            return "", ""
        _, fact, path = min(candidates, key=lambda row:row[0])
        self.reviews.append(fact)
        del self.reviews[:-24]
        def say(f):
            return cap(sentence(f, f[0] in graph.classes, graph.mass))
        return say(fact), " → ".join(say(f) for f in path)

    def compose(self, m):
        n = self.number
        self.number += 1
        motifs = m.dream.state["motifs"]
        returning = bool(self.scene) and n % 4 != 0
        if not returning:
            place = random.choice([p for p in PLACES if p != self.scene.get("place")])
            self.scene = dict(place=place, anchor=motifs[0])
        place, anchor = self.scene["place"], self.scene["anchor"]
        motifs[0] = anchor
        images = join(list(dict.fromkeys(motifs))[:2])
        kind = "deep dream" if m.dream.state["mode"] == "deepdream" else "soft dream"
        opening = "I returned to" if returning else "I arrived at"
        lines = [f"In a {kind}, {opening} {place}.",
                 f"{ACTIONS[n % len(ACTIONS)]} {images}."]
        self.notes = [f"Imagined setting: {place}. " + ("Carried forward: " if returning else "Motif: ") + anchor]
        topic = ""
        graph = getattr(m, "dream_concepts", None)
        if self.episodes:
            turn, verb, topic = self.episodes[-1-(n % min(3,len(self.episodes)))]
            display = topic
            if graph is not None:
                graph.refresh({})
                if topic in graph.graph and topic not in graph.classes:
                    display = cap(topic)
            lines.append(f"I remembered you telling me that you {verb} {display}.")
            topic = re.sub(r"^(a|an|the) ", "", topic)
            self.notes.append(f"Encounter on turn {turn}: {verb} {display}")
        if graph is not None:
            fact, proof = self.rehearse(graph, topic)
            if fact:
                frame = ("A page unfolded in my hand.", "A voice whispered to me.", "A sign appeared on the path.")[n%3]
                lines.append(f"{frame} “{fact}.”")
                self.notes.append("Rehearsed: " + proof)
        feelings = m.feedback.associations()
        self.emotional_key = None
        if feelings:
            subject = topic if topic in feelings else sorted(feelings)[n % len(feelings)]
            self.emotional_key = subject
            feeling = feelings[subject]
            lines.append(f"{SENSES[n%len(SENSES)]} “{subject}.” I remembered you said it makes you feel {feeling}.")
            self.notes.append(f"Taught association: {subject} → {feeling}")
        lines.append(("A door was opening just as the scene faded.",
                      "Through the door I could see a river running uphill.",
                      "I folded the river into a paper boat.",
                      "I left the boat there for the next dream.")[n%4])
        return " ".join(lines)
