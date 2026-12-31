"""Choose a content word by grammatical role, with a lightweight fallback."""
import re

SKIP = set("i you she he it they we a an the and or if to then am is are was were be been do did can could would will have had has my your their very little really just so at of on in from this that again today yesterday tomorrow now earlier later how what why who when where which".split())


def salient(text, known=(), trace=None):
    tokens = re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", text.casefold())
    candidates = [w for w in tokens if w not in SKIP]
    if not candidates:
        return None
    scores = {w: 3 if w in known else 0 for w in candidates}
    if len(tokens) <= 80:
        try:
            from xembra_native import parse
            for row in parse(text):
                w = row[1].casefold()
                if w not in scores:
                    continue
                pos = {"PROPN":6,"NOUN":5,"ADJ":2,"VERB":1}.get(row[3],0)
                role = {"obj":6,"nsubj":5,"iobj":4,"root":2,"obl:tmod":-10}.get(row[7],0)
                scores[w] = max(scores[w], pos + role + (3 if w in known else 0))
        except (ImportError, OSError, RuntimeError, AttributeError, ValueError):
            pass
    winner = max(reversed(candidates),key=scores.get)
    if trace is not None:
        tie = list(scores.values()).count(scores[winner]) > 1
        trace[winner] = (f"My word selector scored {winner} {scores[winner]} among {len(scores)} candidates. "
                         + ("The last tied word won." if tie else "It had the highest score."))
    return winner
