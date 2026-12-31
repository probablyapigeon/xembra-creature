"""A small controlled-English planner for native conversation."""
import re
from collections import deque
from dataclasses import dataclass

from xembra_concepts import cap, join, phrase
from xembra_reflection import normalize


@dataclass(frozen=True)
class Fact:
    role: str
    predicate: str
    path: tuple = ()


# Predicates describe the installed tools, not lessons written to the user's DB.
TOOLS = {
    "qwen": ("Qwen", (
        Fact("definition", "is an optional local language model"),
        Fact("ability", "can follow more flexible wording than my native patterns"),
        Fact("ability", "can draft open-ended replies"),
        Fact("example", "can write a poem about Grandma"),
        Fact("example", "can retell a story from another character's perspective"),
        Fact("mechanism", "gets recent messages and selected context from me when you enable it with /chat on"),
        Fact("mechanism", "sends back a suggested reply"),
        Fact("limit", "can make mistakes even when the wording sounds convincing"),
    )),
    "calculator": ("My calculator", (
        Fact("definition", "is a separate local math tool"),
        Fact("ability", "can evaluate arithmetic expressions"),
        Fact("example", "can calculate 15 percent of 80"),
        Fact("mechanism", "handles supported expressions separately from chat through /math"),
    )),
    "reader": ("My reader", (
        Fact("definition", "is a session-only tool for reading passages"),
        Fact("ability", "can summarize a passage"),
        Fact("example", "can pick key sentences from a short science article"),
        Fact("mechanism", "selects sentences from the text you give me between /paste and /end"),
    )),
}
ALIASES = {"your calculator":"calculator", "math":"calculator", "your reader":"reader"}
PATTERNS = (
    ("example", r"what (?:else |more )?can you do (?:with (.+?)(?: on| enabled)?|when (.+?) is (?:on|enabled))"),
    ("example", r"(?:give me |show me )?an example (?:of|with) (.+)"),
    ("ability", r"what (?:does (.+?) (?:add|do|help with)|can (.+?) do|changes (?:if i turn (.+?) on|when (.+?) is on))"),
    ("mechanism", r"how does (.+?) (?:help(?: you)?|work)"),
    ("limit", r"what (?:can't (.+?) do|are the limitations of (.+))"),
    ("definition", r"(?:what is|what's|who is|define|tell me about) (.+)"),
)
FOLLOW = {"more":"more", "what else":"more", "tell me more":"more", "go on":"more",
          "give me an example":"example", "for example":"example",
          "why":"proof", "how do you know":"proof", "why did you say that":"proof",
          "explain that":"proof", "what about its limitations":"limit"}


class Planner:
    def __init__(self):
        self.recent = deque(maxlen=24)
        self.topic = None

    def parse(self, q):
        if q.startswith("about "):
            q = "tell me " + q
        if self.topic and re.fullmatch(
                r"(?:(?:can|could|would) you )?(?:(?:give|show|tell) me )?"
                r"(?:another|one more|a different|a second|an) (?:example|one)(?: of that)?", q):
            return self.topic, "example"
        if self.topic and q in FOLLOW:
            return self.topic, FOLLOW[q]
        if q in ("do you need qwen", "can you work without qwen", "are you still xembra without qwen"):
            return "qwen", "independence"
        for role, pattern in PATTERNS:
            match = re.fullmatch(pattern, q)
            if match:
                name = next(group for group in match.groups() if group)
                if name in ("it", "he", "she", "they", "that"):
                    name = self.topic
                return ALIASES.get(name, name), role
        return None, None

    def answer(self, text, concepts, turn):
        q = normalize(text)
        name, role = self.parse(q)
        self.topic = None
        if not name or name in ("you", "yourself", "me"):
            return
        tool = name in TOOLS
        if tool:
            label, facts = TOOLS[name]
        else:
            name = concepts.subject(name)
            if not name or name not in concepts.graph:
                return
            label = cap(concepts.label(name))
            facts = []
            for (verb, obj), (positive, path) in concepts.infer(name).items():
                kind = "definition" if verb == "kind" else "detail"
                if verb == "can":
                    kind = "ability" if positive else "limit"
                facts.append(Fact(kind, phrase(name, verb, obj, positive, concepts.mass), tuple(path)))
        self.topic = name
        turn.subject = name
        turn.route = "native " + role
        if role == "proof":
            if tool:
                return f"I'm describing how {label} is configured in this program. I haven't run a new test of it."
            turn.depth = len(concepts.proof or ())
            return concepts.explain()
        concepts.topic = None if tool else name
        concepts.proof = None
        if role == "independence":
            if q.startswith("are you still"):
                return "Yes. Qwen changes how I generate some replies. My saved lessons stay with Xembra when you switch it off."
            prefix = "No." if q.startswith("do you need") else "Yes."
            return prefix + " I'm still Xembra with Qwen off. I can use taught facts, follow proofs and calculate locally."
        if not tool and role == "definition" and q.startswith(("who is ", "about ", "what is ", "what's ")):
            description = concepts.describe(name)
            turn.depth = len(concepts.proof or ())
            for fact in facts:
                if fact.predicate in description:
                    self.recent.append((name, fact))
            return description
        roles = {role}
        if role == "ability" and not tool:
            roles.add("limit")
        if role == "more":
            roles = {f.role for f in facts}
        options = [f for f in facts if f.role in roles]
        if not tool and role == "definition" and not options:
            options = facts
        if not tool and role == "example":
            options = [f for f in facts if f.role == "ability"]
        if not tool and role == "mechanism":
            options = []
        if not options:
            if not tool and role == "mechanism":
                return f"I don't have a rule explaining how {label} works."
            return f"I don't have a matching fact about {label} yet."
        fresh = [f for f in options if (name,f) not in self.recent]
        if role == "example" and not fresh and re.search(r"another|one more|different|second", q):
            return f"I've used all my current examples for {label}. Ask me what else I know about it."
        if role == "more" and not fresh:
            return f"That's all I can add about {label} from these facts."
        pool = fresh or options
        count = 2 if tool and role in ("ability","mechanism") else 1
        selected = pool[:count]
        if not fresh and len(pool)>1 and count==1:
            selected = [max(pool, key=lambda f:list(self.recent)[::-1].index((name,f)))]
        self.recent.extend((name,f) for f in selected)
        if not tool:
            concepts.proof = list(selected[0].path)
            turn.depth = len(concepts.proof)
        prefix = "For example, " if role == "example" else ""
        if role == "example" and "another" in q:
            prefix = "Another example is that "
        if not fresh and role != "example":
            prefix = "From my notes, "
        subject = label
        if prefix and (label.startswith("My ") or name in concepts.classes):
            subject = label[:1].lower()+label[1:]
        return prefix + subject + " " + join([f.predicate for f in selected]) + "."
