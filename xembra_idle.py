"""Session-only clock. Only the main thread touches Xembra or SQLite."""
from collections import deque
from concurrent.futures import Future, TimeoutError
from threading import Thread
import sys
from xembra_original.sleep_cycle import update_sleep_state
from xembra_original.coherence_engine import update_coherence


def read_turn(dynamics, prompt, journal):
    clock = dynamics.clock
    if not (dynamics.auto and sys.stdin.isatty()):
        return input(prompt)
    line = Future()

    def read():
        try:
            line.set_result(input(prompt))
        except BaseException as exc:
            line.set_exception(exc)

    Thread(target=read, daemon=True).start()
    while dynamics.auto:
        try:
            return line.result(timeout=clock.dream_interval if dynamics.sleeping else clock.interval)
        except TimeoutError:
            if line.done():
                return line.result()
        try:
            journal.save("[Idle] " + clock.step())
        except Exception as exc:
            dynamics.auto = False
            clock.status = f"Idle paused after {type(exc).__name__}: {exc}"
            print("\n" + clock.status)
            break
    return line.result()


class Clock:
    interval = 30
    limit = 10
    dream_interval = 300

    def __init__(self, dynamics):
        self.d = dynamics
        self.count = 0
        self.quiet = 0
        self.events = deque(maxlen=10)
        self.status = "No reflection yet."
        self.review = "No conversational reply to check yet."
        self.goal = ""
        self.question = ""

    def audit(self, source, answer):
        flags = self.d.m.flags
        if source == "clarify" or "don't know" in answer or "don't have" in answer:
            verdict = "Unresolved. I need a rephrasing or more information."
        elif source == "fallback":
            verdict = "Uncertain. A fallback may have missed the question."
        elif "question" in flags:
            verdict = "Answered by a matching route. Relevance and correctness are unverified."
        else:
            verdict = "No direct question detected."
        self.review = f"Turn {self.d.m.turns} | {source} | {verdict}"

    def report(self):
        m = self.d.m
        readings = dict(mood=m.e["mood"], curiosity=m.e["curiosity"],
                        warmth=100*m.identity.state["traits"]["warmth"],
                        entropy=100*m.learning.entropy, depth=100*self.d.depth,
                        **m.personality.traits)
        edges = [k for k,v in readings.items() if v >= 99 or v <= 1]
        mode = "on" if self.d.auto else "off"
        return (f"Auto {mode} | {self.count} idle cycles this session | {self.interval}s, "
                f"sleep after {self.limit} quiet cycles, dreams every {self.dream_interval}s.\n{self.status}\nNear limits: "
                + (", ".join(edges) or "none") + "\n" + self.review
                + ("\nGoal: " + self.goal if self.goal else "")
                + ("\n" + self.question if self.question else "")
                + "".join("\n" + event for event in list(self.events)[-3:]))

    def step(self):
        d = self.d
        if not d.auto:
            return "Auto off."
        m = d.m
        before = m.e["mood"]
        energy = d.energy
        self.count += 1
        # Keep idle changes separate from turn history and explicit lessons.
        self.quiet += 1
        if d.sleeping or self.quiet >= self.limit:
            d.dream_once()
        elif m.learning.recent_word and energy >= 20:
            d.reflect("idle")
            self.status = "Idle reflection ran."
        else:
            self.status = "Recovery only. " + ("Low energy." if energy < 20 else "No recent words.")
        d.energy = min(100., energy + 4)
        d.rest = update_sleep_state(d.rest, d.energy)
        m.e["mood"] = round(50 + (before-50)*.90, 2)
        m.e["vector"][0] = m.e["mood"]/100
        if before != m.e["mood"]:
            m.reflection.events.append((m.turns, f"idle recovery #{self.count}", before, m.e["mood"]))
        for key, value in m.personality.traits.items():
            m.personality.traits[key] = 50 + .98*(value-50)
        i = m.identity.state
        traits = i["traits"]
        traits["warmth"] = .5 + .94*(traits["warmth"]-.5)
        i["coherence"] = update_coherence(i,m.e,m.learning)
        self.question = ""
        if d.sleeping:
            self.goal = "Rest and dream."
        elif energy < 20:
            self.goal = "Recover energy."
        elif m.feedback.pending:
            self.goal = "Revisit an unanswered question."
            self.question = m.feedback.inspect("/focus")
        elif m.e["curiosity"] >= 55 and m.feedback.associations():
            links = list(m.feedback.associations().items())
            topic, feeling = links[(self.count-1) % len(links)]
            self.goal = "Explore a remembered association."
            self.question = f"You linked {topic} with feeling {feeling}. What about {topic} stands out to you?"
        else:
            self.goal = "Review recent words." if m.learning.recent_word else "Rest."
        event = (f"#{self.count} after turn {m.turns} | mood {before:g} -> {m.e['mood']:g} | "
                 f"energy {energy:.1f} -> {d.energy:.1f} | {self.goal}")
        if d.sleeping:
            event += " " + d.dreams[-1]
        self.events.append(event)
        m.save()
        return event
