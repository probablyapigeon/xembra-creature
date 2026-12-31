"""Small controlled-English grammar and proof search. Only explicit lessons are saved."""
import os
import re
import sqlite3
from pathlib import Path
from collections import deque

ADJECTIVE = "adjective meaning "
# Only degree modifiers that preserve the positive property.
DEGREE = re.compile(r"(?:(?:extremely|very|really|exceptionally|incredibly|super|highly) )?([a-z'-]+)$")


def adjective_value(fact):
    _, verb, obj, positive = fact
    if verb == "kind" and positive and obj.startswith(ADJECTIVE):
        return obj[len(ADJECTIVE):]


def singular(s):
    if s.endswith("ies"):
        return s[:-3]+"y"
    if s.endswith(("ches","shes","xes","sses")):
        return s[:-2]
    return s[:-1] if s.endswith("s") and not s.endswith(("ss","us","is")) else s

def noun(s):
    return re.sub(r"^(?:a|an|the|every|all) ", "", s.strip())

def article(s):
    return ("an " if s[0] in "aeiou" else "a ")+s

def cap(s):
    return s[:1].upper()+s[1:]

def join(items):
    return ", ".join(items[:-1])+" and "+items[-1] if len(items)>1 else items[0]

def phrase(subject, verb, obj, yes, mass=()):
    if verb in ("kind","trait"):
        return "is "+("" if yes else "not ")+(article(obj) if verb=="kind" and obj not in mass else obj)
    if verb=="can":
        return ("can " if yes else "cannot ")+obj
    return ({"have":"has","like":"likes","eat":"eats","need":"needs","love":"loves"}[verb] if yes else "does not "+verb)+" "+obj

def sentence(f, generic=False, mass=()):
    return (article(f[0]) if generic and f[0] not in mass else cap(f[0]))+" "+phrase(*f,mass=mass)

def opposing_rules(graph, root):
    queue = deque([(root, 0)])
    seen, claims = set(), {}
    while queue:
        node, depth = queue.popleft()
        if node in seen:
            continue
        seen.add(node)
        for fact in graph.get(node, ()):
            _, verb, obj, positive = fact
            if positive and verb == 'kind':
                queue.append((obj, depth+1))
            sides = claims.setdefault((verb,obj), {})
            sides.setdefault(bool(positive), (depth,fact))
    return {key: sorted(sides.values()) for key,sides in claims.items() if len(sides)==2}

class Concepts:
    def __init__(self, path=None):
        if path is None:
            home=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"XembraUnited"
            home.mkdir(parents=True,exist_ok=True)
            path=home/"concepts.sqlite3"
        self.db=sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS definitions(word TEXT PRIMARY KEY, meaning TEXT);
            CREATE TABLE IF NOT EXISTS facts(subject TEXT, verb TEXT, object TEXT, positive INTEGER,
                PRIMARY KEY(subject,verb,object));
        """)
        self.feedback=None
        self.topic=None
        self.proof=None

    def refresh(self,memory):
        memory.clear()
        memory.update(self.db.execute("SELECT * FROM definitions"))
        self.graph={}
        self.adjectives={}
        self.classes=set(memory)
        self.mass=set()
        for fact in self.db.execute("SELECT * FROM facts ORDER BY rowid DESC"):
            if adjective_value(fact):
                self.adjectives.setdefault(fact[0],fact)
            self.graph.setdefault(fact[0],[]).append(fact)
            if fact[1]=="kind":
                self.classes.add(fact[2])
        for word,meaning in memory.items():
            m=re.fullmatch(r"(?:a|an) ([a-z'-]+(?: [a-z'-]+){0,3})",meaning.lower().rstrip(".!?"))
            if not m:
                bare=meaning.lower().rstrip(".!?").split()
                adjectives=set("soft cold warm hot bright dark light heavy sweet gentle quiet loud sleepy red blue green yellow small tiny big happy sad wet dry slow fast fluffy little white black".split())
                if len(bare)==2 and bare[0] in adjectives and bare[1].isalpha():
                    self.mass.update((word,bare[1]))
                    edges=self.graph.setdefault(word,[])
                    edges.extend([(word,"kind",bare[1],1),(word,"trait",bare[0],1)])
                continue
            if m:
                parts=m[1].split()
                edges=self.graph.setdefault(word,[])
                self.classes.add(parts[-1])
                edges.append((word,"kind",parts[-1],1))
                edges.extend((word,"trait",adj,1) for adj in parts[:-1])

    def label(self,s):
        return article(s) if s in self.classes and s not in self.mass else cap(s)

    def infer(self,start):
        blocked = {key for key, ((d,_),(e,_)) in opposing_rules(self.graph,start).items() if d == e}
        # Breadth first: specific statements override inherited defaults.
        queue=deque([(start,[])])
        visited=set()
        result={}
        while queue:
            node,path=queue.popleft()
            if node in visited:
                continue
            visited.add(node)
            for fact in self.graph.get(node,[]):
                _,v,o,pos=fact
                if (v,o) in blocked or (v,o) in result or (v=="kind" and o==start):
                    continue
                result[v,o]=(pos,path+[fact])
                if v=="kind" and pos:
                    queue.append((o,path+[fact]))
            # Resolve direct facts first, then lexical implications at this
            # specificity, then inherited facts. Never persist derived traits.
            for fact in self.graph.get(node, []):
                _, verb, word, positive = fact
                if verb != "trait" or not positive or word not in self.adjectives:
                    continue
                if result.get((verb,word)) != (positive,path+[fact]):
                    continue
                definition = self.adjectives[word]
                meaning = adjective_value(definition)
                degree = DEGREE.fullmatch(meaning)
                if not degree or degree[1] in ("not","never","almost","barely"):
                    continue
                base = degree[1]
                if any(key in result and not result[key][0] for key in
                       (("trait",base),("trait",meaning))):
                    continue
                for value in (base, meaning):
                    if ("trait",value) in blocked:
                        continue
                    result.setdefault(("trait",value),(True,path+[fact,definition]))
        return result

    def subject(self,s):
        s=noun(s)
        if s in ("it","he","she","they","that"):
            return self.topic
        if s not in self.graph and singular(s) in self.graph:
            return singular(s)
        return s

    def describe(self,s,only=None):
        facts=self.infer(s)
        self.topic=s
        selected=[(v,o,p) for (v,o),(p,_) in facts.items() if not only or v==only]
        if not selected:
            return f"What can you teach me about {s}?"
        self.proof=max((facts[v,o][1] for v,o,_ in selected),key=len)
        traits=[]
        expanded=[]
        for v,o,p in selected:
            if v!="trait" or not p:
                continue
            path=facts[v,o][1]
            if adjective_value(path[-1]):
                continue
            definition=self.adjectives.get(o)
            meaning=adjective_value(definition) if definition else None
            if meaning and facts.get(("trait",meaning),(False,))[0]:
                expanded.append(meaning)
                continue
            if o not in traits:
                traits.append(o)
        kinds=[o for v,o,p in selected if v=="kind" and p]
        clauses=[]
        if kinds:
            group=" ".join(traits[:2]+[kinds[0]])
            clauses.append("is "+(group if kinds[0] in self.mass else article(group)))
            traits=traits[2:]
        traits.extend(expanded)
        if traits:
            clauses.append("is "+join(traits))
        for v in ("have","can","like","love","eat","need"):
            objects=[o for verb,o,p in selected if verb==v and p]
            if objects:
                clauses.append(phrase(s,v,join(objects),True))
        clauses.extend(phrase(s,v,o,p) for v,o,p in selected if not p)
        return cap(self.label(s))+" "+join(clauses[:5])+"."

    def explain(self):
        if not self.proof:
            return "Ask me about a fact first."
        steps=[]
        for i,f in enumerate(self.proof):
            meaning=adjective_value(f)
            if meaning:
                steps.append(f"'{f[0]}' means '{meaning}'")
            else:
                steps.append(sentence(f,i>0 or f[0] in self.classes,self.mass))
        return "Because "+join(steps)+"."

    def respond(self,text,memory,lookup):
        raw=text.strip()
        q=raw.lower().rstrip("?.!").strip()
        self.refresh(memory)
        if q in ("why","how do you know","explain"):
            return self.explain()
        if q=="/memory":
            return " ".join(cap(sentence(f,f[0] in self.classes,self.mass))+"." for edges in self.graph.values() for f in edges) or "No lessons yet."
        if q.startswith("/forget "):
            key=q[8:].strip()
            with self.db:
                self.db.execute("DELETE FROM definitions WHERE word=?",(key,))
                self.db.execute("DELETE FROM facts WHERE subject=?",(key,))
            self.refresh(memory)
            self.proof=None
            return f"I cleared definitions and direct lessons about {key}."
        if q=="/help":
            return ("Teach me with 'plim means a sleepy pigeon', 'Pip is a plim' "
                    "and 'pigeons can fly'. Try 'Can Pip fly?', 'why?', or 'describe Pip'. "
                    "Use /words for definitions, /memory for facts, /forget Pip to clear Pip's lessons, "
                    "/chat on for Qwen, and /chat off for native replies. Try 'synonym for happy', "
                    "'what is a pencil used for', '/parse Mira carries a lantern', /links, "
                    "or /similar followed by a phrase.")
        before=memory.copy()
        answer=lookup(raw,memory)
        if answer:
            for k,v in memory.items():
                if before.get(k)!=v:
                    with self.db:
                        self.db.execute("INSERT OR REPLACE INTO definitions VALUES(?,?)",(k,v))
                    if self.feedback:
                        self.feedback.turn.route="definition"
                        self.feedback.turn.subject=k
                    self.topic=k
                    self.proof=None
            return answer
        m=re.fullmatch(r"(?:tell me about|describe|what is|who is|what do you know about|use) (.+?)(?: in a sentence)?",q)
        if m:
            s=self.subject(m[1])
            if s and (s in self.graph or s in memory):
                return self.describe(s) if s in self.graph else lookup(s,memory)
            if s and not s.startswith(("your ","my ")) and q.startswith("what is "):
                return lookup("define "+s,memory)
            return None
        m=re.fullmatch(r"what (?:can (.+?)(?: do)?|does (.+?) (have|like|eat|need|love))",q)
        if m:
            s=self.subject(m[1] or m[2])
            return self.describe(s,m[3] or "can") if s else None
        if q.startswith(("if ", "maybe ", "i think ", "i know ", "i wonder ")):
            return None
        why=q.startswith("why ")
        q=q.removeprefix("why ")
        question=False
        m=re.fullmatch(r"(is|are|can|does|do) ((?:the |a |an )?[\w'-]+) (.+)",q)
        if m:
            question=True
            aux,subject,rest=m.groups()
            q=subject+" "+("" if aux in ("does","do") else aux+" ")+rest
        elif raw.endswith("?"):
            return None
        q=re.sub(r"^(?:actually|no|correction)[:, ]+","",q)
        m=re.fullmatch(r"([a-z'-]+(?: [a-z'-]+){0,3}?) (is|are|can|cannot|can't|has|have|likes?|loves?|eats?|needs?|does not|doesn't|do not|don't) (.+)",q)
        if not m:
            return None
        source,v,o=m.groups()
        if not question and source=="xembra" and v=="can" and o.startswith("you "):
            return None
        if source.split()[0] in "i you we my your how why what when where who there here please this".split():
            return None
        s=self.subject(source)
        if not s:
            return None
        generic=source.startswith(("a ","an ","every ","all ")) or v=="are" or (
            v in ("can","cannot","can't","have","eat","like","love","need","do not","don't")
            and singular(source)!=source and source not in self.graph)
        if generic and source not in ("it","she","he","they"):
            s=singular(s)
        pos=True
        if v in ("does not","doesn't","do not","don't"):
            v,_,o=o.partition(" ")
            if v not in ("have","like","eat","need","love"):
                return None
            pos=False
        if v in ("cannot","can't"):
            v,pos="can",False
        if o.startswith("not "):
            pos=False
            o=o[4:]
        if not o or "," in o or re.search(r"\b(?:but|because|if|when|unless|or)\b",o):
            return None
        if v in ("is","are"):
            kind=o in self.mass or o.startswith(("a ","an ")) or (v=="are" and singular(o)!=o)
            o=singular(noun(o)) if v=="are" and kind else noun(o)
            v="kind" if kind else "trait"
        else:
            v="have" if v=="has" else v.removesuffix("s")
        if not o:
            return None
        if generic:
            self.classes.add(s)
        self.topic=s
        if question:
            found=self.infer(s).get((v,o))
            self.proof=found[1] if found else None
            if self.feedback:
                event=self.feedback.turn
                event.route="proof" if found else "unknown"
                event.subject=s
                event.fact=(s,v,o)
                event.depth=len(self.proof or [])
            if not found:
                clash = opposing_rules(self.graph,s).get((v,o))
                if clash:
                    return f"I don't know which rule applies to {s}. {sentence(clash[0][1])} conflicts with {sentence(clash[1][1])}."
                return f"I don't know whether {self.label(s)} {phrase(s,v,o,pos,self.mass)} yet."
            truth=found[0]
            if why:
                return self.explain()
            return ("Yes, " if truth==pos else "No, ")+sentence((s,v,o,truth),s in self.classes,self.mass)+"."
        if why:
            return None
        if v=="kind" and o==s:
            return "What else can you tell me about it?"
        with self.db:
            if raw.lower().startswith(("actually ", "actually,", "correction:", "no,")) and v=="kind" and pos:
                self.db.execute("DELETE FROM facts WHERE subject=? AND verb='kind' AND positive=1",(s,))
            if v=="kind" and pos and o.startswith(ADJECTIVE):
                self.db.execute("DELETE FROM facts WHERE subject=? AND verb='kind' AND object LIKE 'adjective meaning %'",(s,))
            self.db.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?,?)",(s,v,o,int(pos)))
        if self.feedback:
            self.feedback.turn.route="lesson"
            self.feedback.turn.subject=s
        self.proof=[(s,v,o,pos)]
        return "I'll remember that "+sentence(self.proof[0],s in self.classes,self.mass)+"."

