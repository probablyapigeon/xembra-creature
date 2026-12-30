"""Compare saved simulation measurements without generating a biography."""
import json
import re


def snapshot(m):
    return dict(turn=m.turns, mood=m.e["mood"], coherence=m.identity.state["coherence"],
                curiosity=m.e["curiosity"], warmth=m.identity.state["traits"]["warmth"],
                drift=m.identity.state["drift"])


class ChangeLog:
    def __init__(self, m):
        self.start = snapshot(m)
        first = self.start
        for line in m.timeline.timeline:
            match = re.match(r"(\d+)\..*?\| mood ([\d.]+) \| coherence ([\d.]+)", line)
            if match and int(match[1]) < first["turn"]:
                first = dict(turn=int(match[1]), mood=float(match[2]), coherence=float(match[3]))
                curiosity = re.search(r"\| curiosity ([\d.]+)", line)
                if curiosity:
                    first["curiosity"] = float(curiosity[1])
        with m.db:
            m.db.execute("CREATE TABLE IF NOT EXISTS change_baselines (name TEXT PRIMARY KEY, metrics TEXT)")
            for name, values in (("earliest",first),("full",self.start)):
                m.db.execute("INSERT OR IGNORE INTO change_baselines VALUES (?,?)",
                             (name,json.dumps(values)))
        self.saved = {k:json.loads(v) for k,v in m.db.execute("SELECT name, metrics FROM change_baselines")}

    def answer(self, m, q):
        q = " ".join(q.lower().replace("’","'").split()).rstrip("?.! ")
        if q in ("/changes session","how have you changed this session","how have you changed since i opened you"):
            base = self.start
        elif q == "/changes full":
            base = self.saved["full"]
        elif q=="/changes" or re.fullmatch(
            r"(?:how (?:have you|did you)|how've you|have you|how much have you) (?:changed?|grown|evolved)"
            r"(?: since (?:we (?:first )?met|we started talking|the beginning|i met you))?", q):
            base = self.saved["earliest"]
        else:
            return None
        now=snapshot(m)
        start=base["turn"]
        if now["turn"]<=start:
            return f"I have a snapshot at turn {start}, but I need another conversation turn to compare it with."
        changed,stable=[],[]
        for key in ("mood","coherence","curiosity","warmth","drift"):
            if key not in base:
                continue
            digits=1 if key in ("mood","curiosity") else 2
            a,b=(f"{round(float(row[key]),digits):g}" for row in (base,now))
            if a==b:
                stable.append(f"{key} was {a} at both points")
            else:
                changed.append(f"{key} went from {a} to {b}")
        prefix=""
        if base is self.saved["earliest"] and start>0:
            prefix=f"My earliest saved measurements start at turn {start}, after we first met. "
        values=". ".join(item.capitalize() for item in changed+stable)
        return (prefix+f"I compared turns {start} and {now['turn']}. "+values+
                ". Those are simulation readings. They don't tell me whether I listen better.")
