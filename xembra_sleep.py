"""Adapted from the July terminal dream processor. One commit per sleep tick."""
from datetime import datetime
from types import SimpleNamespace
import random
from xembra_original import (dream_style_blend, dream_surrealism_layer,
    memory_consolidation, narrative_engine, veridisquo_dream, veridisquo_memory_bloom)


def generate_dream_content(d):
    m, book = d.m, d.book
    i, engine = m.identity.state, m.dream
    mode = "deepdream" if engine.state["mode"] == "deepdream" else "dreaming"
    d.set_mode(mode,scheduled=True)
    physics = {key:float(i[key]) for key in ("drift","entropy","coherence")}
    veridisquo_memory_bloom.seed_bloom(physics)
    veridisquo_dream.apply_dream_mode(physics)
    physics["drift"] = max(0.,min(2.,physics["drift"]))
    token = veridisquo_dream.generate_dream_tokens(physics)[0]
    style = dream_style_blend.blend_dream_style(dict(coherence=physics["coherence"],
                   dream_style={"softness":.8,"symbolism":.6,"surrealism":.7}))
    intensity = min(1., .15 + .35*m.e["curiosity"]/100 + .2*physics["drift"]
                    + .15*physics["entropy"] + .15*style["surrealism"])
    engine.state["intensity"] = intensity
    start = len(engine.state["residue"])
    engine.generate_motifs()
    text = book.compose(m)
    # DreamBook may restore a recurring anchor. Commit only the final motifs.
    motifs = list(dict.fromkeys(engine.state["motifs"]))
    engine.state["motifs"] = motifs
    engine.state["residue"][start:] = ["Dream motif: "+w for w in motifs]
    del engine.state["residue"][:-40]
    graph = getattr(m,"dream_concepts",None)
    known = set(m.feedback.associations())
    if graph:
        known.update(graph.graph)
    known = {w for w in known if 0<len(w)<=40}
    # Only previously taught subjects may cross from session attention to disk.
    recent = m.learning.recent_word
    if not recent and book.episodes:
        recent = book.episodes[-1][-1]
    fragments = [recent] if recent in known else []
    if book.reviews and book.reviews[-1][0] in known:
        fragments.append(book.reviews[-1][0])
    fragments = list(dict.fromkeys(fragments))
    pool = sorted(known-set(fragments),key=lambda w:book.strengths.get(w,0))
    if pool:
        fragments += random.sample(pool[:12],min(3-len(fragments),len(pool[:12])))
    feeling = m.feedback.associations().get(book.emotional_key)
    if feeling:
        emotion = ("affection" if feeling=="love" else
                   "positive" if feeling in m.emotion.positive_words else "negative")
    else:
        emotion = max(d.tones,key=d.tones.get) if d.tones and max(d.tones.values())>0 else "neutral"
    return dict(mode=mode, physics=physics, token=token, style=style, motifs=motifs,
                intensity=intensity, emotion=emotion, fragments=fragments,
                description=text, timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


def consolidate_dream(d, event):
    """Rehearsal is distinct from the fact graph. Cap per-night trait drift."""
    m = d.m
    book = d.book
    key = event["fragments"][0] if event["fragments"] else None
    previous = m.learning.recent_word
    try:
        m.learning.recent_word = key
        if key:
            memory_consolidation.consolidate_memory(m.identity.state,m.learning,m.e)
            del m.learning.memory[:-40]
            event["strength"] = round(m.learning.memory[-1]["strength"],3)
    finally:
        m.learning.recent_word = previous
    for word in event["fragments"]:
        value = book.strengths.pop(word,0)
        book.strengths[word] = min(100, value+1)
    while len(book.strengths)>64:
        del book.strengths[next(iter(book.strengths))]
    # The July increments apply only to a fresh waking experience, once.
    event["growth"] = False
    if key and m.turns > d.last_growth:
        d.last_growth = m.turns
        changes = {"positive":("kindness",.02,3), "negative":("calmness",.03,0),
                   "affection":("kindness",.05,5), "chaos":("silliness",.04,0),
                   "comfort":("calmness",.04,0)}
        if event["emotion"] in changes:
            trait,amount,delta=changes[event["emotion"]]
            personality=m.creature.get("personality",{})
            if trait in personality:
                personality[trait]=min(1., personality[trait]+amount)
            c=min(100.,m.e["curiosity"]+delta)
            m.e["curiosity"]=m.identity.state["curiosity"]=c
            m.e["vector"][1]=c/100
            event["growth"]=True
        d.dream_points+=2
        d.tones.clear()


def process_dream_state(d):
    event = generate_dream_content(d)
    consolidate_dream(d,event)
    # Render once so re-reading cannot sample a different dream.
    m = d.m
    voice = SimpleNamespace(entropy=event["physics"]["entropy"],
                            get_recent_word=lambda:event["motifs"][0])
    identity = dict(m.identity.state, **event["physics"])
    line = narrative_engine.generate_narrative(identity,m.e,voice,{},d.style)
    expanded = dream_surrealism_layer.DreamSurrealismLayer().expand(event)
    event["story"] = expanded + " " + line
    d.book.notes.append(f"Emotion: {event['emotion']} | rehearsal: "
                        + (", ".join(event["fragments"]) or "no eligible lessons")
                        + f" | strength {event.get('strength',0):.3f} | {event['token']}")
    history=m.dream.state["history"]
    history.append({k:event[k] for k in ("mode","motifs","intensity","timestamp")})
    del history[:-40]
    d.event_record=event
    return event
