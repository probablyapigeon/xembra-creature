"""Per-conversation integration of the recovered Xembra modules."""
from types import SimpleNamespace
import numpy as np
from xembra_original import (
    name, hug, grandma, wordbook,
    autonomous_cycle, cognitive_cycle, curiosity_drift, diagnostic_kernel,
    dream_style_blend, dream_surrealism_layer, emotional_tone, energy,
    evolution_drift, evolution_language, identity_llm_narration,
    memory_consolidation, memory_depth, memory_dialogue, memory_log,
    narrative_engine, qt_engine, reply_stabilizer, scene, self_identity,
    sleep_cycle, soft_memory, veridisquo_idle, veridisquo_dream, world_interaction,
    world_state_llm_expansion, xembra_state, xembra_update,
)


class LearningView:
    """Expose the older learning interface without a second vocabulary store."""
    def __init__(self, core, level, words):
        self.core = core
        self.evolution_level = level
        self.entropy = core.entropy
        self.vocab = self.concepts = words

    def get_recent_word(self):
        return self.core.get_recent_word() or "quiet"

    def get_memory_fragment(self):
        return next((item for item in reversed(self.core.memory) if "strength" in item), None)


class Dynamics:
    def __init__(self, mind, saved):
        self.m = mind
        self.energy = saved.get("energy", 100.)
        self.level = saved.get("level", 1.)
        self.depth = saved.get("depth", 0.)
        self.x = np.array(saved.get("x", [0., 0.]))
        self.memory = np.array(saved.get("memory", [0., 0.]))
        self.rest = saved.get("rest", "rested")
        self.style = saved.get("style", "neutral")
        from xembra_idle import Clock
        self.auto = saved.get("auto", True)
        from xembra_dreambook import DreamBook
        self.book = DreamBook(saved.get("book", {}))
        self.dreams = saved.get("dreams", [])[-12:]
        self.tones = {}
        self.event_record = saved.get("event_record", {})
        self.dream_points = saved.get("dream_points", 0)
        self.last_growth = saved.get("last_growth", 0)
        self.sync_terminal = None
        # Mode is authoritative. The scheduled flag only controls the timer.
        self.set_mode("awake" if saved.get("sleeping") else mind.dream.state["mode"])
        self.clock = Clock(self)
        self.buffer, self.words, self.interests = [], {}, []
        self.log = memory_log.MemoryLog()
        self.stabilizer = reply_stabilizer.ReplyStabilizer()
        self.reflection = {}
        self.last_event = None
        self.simulation = None

    @property
    def sleeping(self):
        state = self.m.dream.state
        return state.get("scheduled", False) and state["mode"] != "awake"

    def set_mode(self,mode,scheduled=False):
        state = self.m.dream.state
        state["scheduled"] = scheduled and mode != "awake"
        if mode == "awake":
            state.update(motifs=[], intensity=0.)
        self.m.dream.state["mode"] = self.m.identity.state["sleep_state"] = mode
        if self.sync_terminal:
            self.sync_terminal(mode)
        if hasattr(self,'research_sleep'):
            self.research_sleep(self.sleeping)

    def dream_once(self):
        from xembra_sleep import process_dream_state
        event = process_dream_state(self)
        description = event["description"]
        self.dreams.append(event["timestamp"] + " | " + description)
        del self.dreams[:-12]
        self.clock.status = "Sleeping. " + description
        self.clock.goal = "Rest and dream."
        self.clock.question = ""
        return description

    def wake(self):
        self.clock.quiet = 0
        if self.sleeping:
            self.set_mode("awake")
            self.clock.status = "Awake. Use /dreams for recent dreams."

    def snapshot(self):
        return dict(event_record=self.event_record, dream_points=self.dream_points, last_growth=self.last_growth,
                    book=self.book.snapshot(), auto=self.auto, dreams=self.dreams, sleeping=self.sleeping, energy=self.energy, level=self.level, depth=self.depth, rest=self.rest,
                    style=self.style, x=self.x.tolist(), memory=self.memory.tolist())

    def view(self):
        return LearningView(self.m.learning, self.level, self.words)

    def tick(self, text):
        m = self.m
        i = m.identity.state
        if self.auto and not m.signal:
            reason = "repetition" if m.fixed else "question" if "question" in m.flags else "lesson or filtered input"
            self.clock.status = f"Turn {m.turns} skipped reflection ({reason}). Idle timer still active."
        if m.fixed:
            return
        self.book.encounter(m)
        # Time is measured in user turns. Rest is independent of symbolic dreaming.
        if self.energy < 20 or self.rest == "tired":
            self.energy = min(100., energy.regen_energy(self.energy) + 10)
        else:
            self.energy = energy.regen_energy(energy.drain_energy(self.energy, m.e["mood"]))
        self.rest = sleep_cycle.update_sleep_state(self.rest, self.energy)
        self.level = evolution_drift.update_evolution(self.level, i, m.e["curiosity"])
        state = memory_depth.update_memory_depth({"memory_depth":self.depth}, text)
        self.depth = min(1., state["memory_depth"])
        # Bounded QT feedback. X, CU, ST are state, curiosity and stability inputs.
        stimulus = np.array(m.e["vector"]) - .5
        x, mem = cognitive_cycle.xembra_cycle(
            self.x + .05*stimulus, self.memory, qt_engine.qt_personality,
            {"X":1., "CU":1., "ST":1.}, stimulus, np.array([0., stimulus[1]]),
            np.array([i["coherence"], 0.]), qt_engine.weight)
        self.x, self.memory = np.tanh(x), np.tanh(mem)
        if m.signal and not m.steady:
            c = curiosity_drift.update_curiosity(m.e["curiosity"], m.novelty)
            m.e["curiosity"] = float(np.clip(c + self.x[1], 0, 100))
            m.e["vector"][1] = m.e["curiosity"]/100
        if m.signal:
            soft_memory.update_soft_memory(self.buffer, text[:300])
            wordbook.word_book(text[:300], self.interests)
            del self.interests[:-40]
        self.log.store_interaction(text[:300])
        self.log.store_identity(i)
        self.log.store_emotion(m.e)
        self.log.store_learning(self.view())
        if m.event:
            self.log.store_world_event(m.event)
            self.last_event = world_interaction.process_world_event(
                i, m.learning, m.e, {"name":m.event,"type":"scene","value":m.event})
        if self.auto and m.signal:
            # The turn engine already updated drift. A second update here
            # clamps it below the legacy deepdream threshold.
            drift = i["drift"]
            try:
                self.reflect("conversation")
            finally:
                i["drift"] = drift
        elif m.signal and m.turns % 4 == 0:
            memory_consolidation.consolidate_memory(i,m.learning,m.e)

    def reflect(self, origin="manual"):
        self.clock.status = "Reflection ran on turn " + str(self.m.turns) + "."
        m = self.m
        if not m.learning.recent_word:
            self.clock.status = "Reflection skipped: no recent words."
            return self.clock.status
        self.reflection = autonomous_cycle.run_autonomous_cycle(m.identity.state,m.e,m.learning)
        m.meta.record(self.reflection, origin)
        del m.learning.memory[:-40]
        return self.reflection["thought"] or self.reflection["inner"] or "I'm thinking."

    def learned(self, word):
        evolution_language.learn_evolution_word(self.words, word, emotion=self.m.e["mood"]/100)
        if len(self.words)>128:
            self.words.pop(next(iter(self.words)))

    def forget(self, word):
        self.book.forget(word)
        self.m.meta.history.clear()
        self.m.meta.select(None)
        self.m.learning.attention = {}
        self.clock.question = self.clock.goal = ""
        self.reflection = {}
        self.words.pop(word, None)
        self.buffer.clear()
        self.interests.clear()
        self.reflection.clear()
        self.m.learning.memory.clear()
        self.m.learning.recent_word = None
        self.log = memory_log.MemoryLog()

    def greeting(self, q):
        if q in ("xembra","hey xembra","hi xembra"):
            return name.name_reaction(q)
        if q in ("hug","hugs","hug me","can i have a hug","give me a hug"):
            return hug.hug_reaction(q)
        if q in ("grandma","grandmother"):
            return grandma.detect_grandma(q)

    def narrative(self):
        m = self.m
        line = narrative_engine.generate_narrative(m.identity.state, m.e, self.view(),
                    m.creature.get("relationship",{}), self.style)
        # The old stabilizer dampens its argument. Keep that effect out of core state.
        return self.stabilizer.stabilize(line, SimpleNamespace(identity_state=m.identity.state.copy()))

    def command(self, q):
        m = self.m
        i = m.identity.state
        if q in ("/systems", "/modules"):
            return ("/growth /energy /reflect /auto on|off /sleep /wake /dreams /dreamwhy /dreamstory /dreamphysics /salience /idle /review /thought /metacognition /recall /journal /story "
                    "/style /scene /self /veridis /simulate /vocabulary /interests")
        if q in ("/energy","/growth"):
            tone = emotional_tone.detect_emotional_tone(i,m.e,m.learning)
            return (f"Energy {self.energy:.1f}/100 ({self.rest}) | evolution {self.level:.2f} "
                    f"| memory depth {self.depth:.2f} | tone {tone} | QT {self.x.round(3).tolist()}")
        if q == "/salience":
            return "Current focus word: " + (m.learning.recent_word or "none")
        if q == "/dreamstory":
            return self.event_record.get("story","No shared dream yet. Try /sleep.")
        if q == "/dreamphysics" or (q == "/veridis" and self.sleeping):
            if not self.event_record:
                return "No saved physics yet. Try /sleep."
            event = self.event_record
            p = event["physics"]
            return (f"{event['timestamp']} | {event['token']} | {event['mode']} | "
                    f"drift {p['drift']:.3f} | coherence {p['coherence']:.3f} | entropy {p['entropy']:.3f} | "
                    f"intensity {event['intensity']:.3f} | symbolism {event['style']['symbolism']:.3f} | "
                    f"growth applied {event['growth']} | cumulative dream points {self.dream_points}")
        if q == "/dreamwhy":
            return " | ".join(self.book.notes) or "No recent dream notes. Try /sleep."
        if q == "/dreams":
            return "\n".join(reversed(self.dreams)) or "No saved sleep cycles yet."
        if q == "/sleep":
            if not self.auto:
                return "Auto is off. Use /auto on before /sleep."
            if self.sleeping:
                return self.clock.status
            self.dream_once()
            m.save()
            return self.clock.status + " Use /dreams to look, or /wake to wake me."
        if q == "/wake":
            self.wake()
            self.set_mode("awake")
            m.save()
            return "I'm awake. Try /dreams."
        if q in ("/auto","/idle"):
            return self.clock.report()
        if q == "/review":
            return self.clock.review
        if q in ("/auto on","/auto off"):
            self.auto = q.endswith("on")
            if not self.auto:
                self.wake()
            m.save()
            self.clock.status = ("Auto on, saved. Idle checks every 30 seconds, dreams every 5 minutes asleep."
                                 if self.auto else "Auto off, saved. Idle cycles stopped.")
            return self.clock.status
        if q=="/reflect":
            line = self.reflect()
            m.save()
            return line
        if q=="/thought":
            inner = self.reflection.get("inner") or self.reflection.get("thought")
            return self.clock.status + (" Last thought: " + inner if inner else " No thought yet. Try /reflect.")
        if q=="/recall":
            echo = soft_memory.soft_memory_recall(self.buffer)
            return echo or "No conversation to recall this session."
        if q=="/journal":
            report = memory_consolidation.build_autobiographical_memory(
                i,m.learning,m.e,m.personality,m.world.state,m.dream,m.timeline)
            line = memory_dialogue.generate_memory_dialogue(i,self.view())
            return f"{self.log.summary()}\nRecent fragments: {len(report['episodic'])}. {line}"
        if q=="/interests":
            return "Recent longer words: "+", ".join(self.interests[-12:]) if self.interests else "No words collected yet."
        if q=="/vocabulary":
            return evolution_language.generate_evolution_language(
                self.words,self.level,m.e["mood"],i["sleep_state"]) or "Teach me a word this session first."
        if q=="/self":
            return self_identity.generate_self_identity_line(i,m.e,self.view())+" "+identity_llm_narration.identity_narration(i)
        if q=="/scene":
            detail = world_state_llm_expansion.WorldStateLLMExpansion().expand(m.world.get_snapshot())
            return detail.replace("..",".")+" "+(self.last_event or scene.render_scene(1+int(m.personality.traits["expressiveness"]//40)))
        if q=="/story":
            if self.sleeping and self.event_record:
                return self.event_record["story"]
            if self.m.dream.state["mode"] != "awake":
                # Spontaneous imagery already exists. Render that same snapshot.
                return self.command("/dream")
            return self.narrative()
        if q=="/style" or q.startswith("/style "):
            style=q.partition(" ")[2]
            modes="neutral soft warm curious surreal alien dreamlike"
            if style in modes.split():
                self.style=style
                m.save()
            return f"Story style {self.style}. Choices: {modes}."
        if q=="/simulate":
            if not self.simulation:
                self.simulation=xembra_state.XembraState(i["drift"],i["entropy"],i["coherence"])
            return "Simulation: "+xembra_update.update_step(self.simulation)
        if q=="/veridis":
            # Preview Veridis Quo without replacing the user's live physics.
            state={**i,"eigenvalues":m.kernel.eigenvalues().tolist(),"blooms":[]}
            veridisquo_idle.apply_idle_mode(state)
            if i["sleep_state"]!="awake":
                veridisquo_dream.apply_dream_mode(state)
            report=diagnostic_kernel.run_kernel_diagnostic(state)
            return (f"{state['mode']} {report['sparkline']} | {report['coherence_meter']} "
                    f"| blooms {len(report['blooms'])}\n"+"\n".join(report["qt_c"]))
        if q=="/dream" and self.sleeping and self.dreams:
            return self.dreams[-1]
        if q=="/dream" and m.dream.express():
            style=dream_style_blend.blend_dream_style({"coherence":i["coherence"],
                "dream_style":{"softness":.8,"symbolism":.6,"surrealism":.7}})
            desc=dream_surrealism_layer.DreamSurrealismLayer().expand(m.dream.express())
            return f"{desc} Symbolism {style['symbolism']:.2f}."
