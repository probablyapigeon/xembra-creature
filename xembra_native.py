"""Local language tools. Never send user input to a remote service."""
from pathlib import Path
from functools import lru_cache
import os, sys, re, sqlite3
import numpy as np
from xembra_concepts import singular, cap, article, noun, join

ROOT=Path(os.environ['LOCALAPPDATA'])/'XembraUnited'


@lru_cache(1)
def parser():
    import ufal.udpipe as ud
    model=ud.Model.load(str(ROOT/'english.udpipe'))
    return model,ud.Pipeline(model,'tokenize','','','conllu')

def parse(line):
    return [t for t in (row.split('\t') for row in parser()[1].process(line).splitlines())
            if len(t)==10 and t[0].isdigit()]

@lru_cache(1)
def wordnet():
    import nltk
    nltk.data.path.insert(0,str(ROOT))
    return nltk.corpus.wordnet

@lru_cache(1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tok.enable_truncation(max_length=128)
    tok.enable_padding()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    return tok,ort.InferenceSession(str(ROOT/'encoder.onnx'),opts,providers=['CPUExecutionProvider'])

@lru_cache(512)
def vector(text):
    tok,net=encoder()
    x=tok.encode(text)
    ids=np.array([x.ids],dtype=np.int64)
    hidden=net.run(None,dict(input_ids=ids,attention_mask=np.ones_like(ids),token_type_ids=np.zeros_like(ids)))[0]
    v=hidden[0].mean(axis=0)
    return v/max(np.linalg.norm(v),1e-8)

def nearest(query,rows):
    if not rows:
        return 0,None
    q=vector(query)
    return max(((float(vector(s) @ q),s) for s in rows),key=lambda item:item[0])

def lexical(word,relation):
    senses=wordnet().synsets(word.replace(" ","_"))
    answers=[]
    for sense in senses[:5]:
        if relation=='opposite':
            names=[ant.name() for l in sense.lemmas() for ant in l.antonyms()]
        elif relation=='kind':
            names=[h.lemma_names()[0] for h in sense.hypernyms()]
        else:
            names=sense.lemma_names()
        for name in names:
            name=name.replace('_',' ')
            if word!=name.lower() and name not in answers:
                answers.append(name)
        if answers:
            break
    if answers:
        return "WordNet lists "+join(answers[:4])+" for that sense of "+word+"."
    return "I couldn't find that relationship in WordNet."

@lru_cache(1)
def commons():
    return sqlite3.connect((ROOT/'commonsense.db').as_uri()+'?mode=ro',uri=True)

@lru_cache(256)
def lookup(word,rel):
    rows=commons().execute("SELECT DISTINCT o FROM edges WHERE s=? AND v=? AND length(o)<60 ORDER BY length(o) LIMIT 45",(word,rel)).fetchall()
    options=[o for o, in rows if o and o!=word]
    if rel=='UsedFor' and len(options)>2:
        # Rank suggestions by relevance to both the object and its lexical gloss.
        senses=wordnet().synsets(word.replace(' ','_'),pos='n')
        prompt=word+': '+(senses[0].definition() if senses else 'common uses')
        ref=vector(prompt)
        options.sort(key=lambda o:float(vector(o) @ ref),reverse=True)
        selected=[]
        for o in options:
            if all(float(vector(o) @ vector(x))<.72 for x in selected):
                selected.append(o)
        return selected[:2]
    return options

def present(verb):
    if re.search('[^aeiou]y$',verb):
        return verb[:-1]+'ies'
    return verb+('es' if verb.endswith(('ch','sh','s','x','o')) else 's')

class Native:
    def __init__(self,concepts):
        self.c=concepts
        self.db=concepts.db
        self.db.execute("CREATE TABLE IF NOT EXISTS links(s TEXT,v TEXT,o TEXT,source TEXT,PRIMARY KEY(s,v,o))")
        self.last=None

    def save(self,s,v,o,text):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO links VALUES(?,?,?,?)",(s,v,o,text))
        self.c.topic=s

    def objects(self,s,v):
        return [o for o, in self.db.execute("SELECT o FROM links WHERE s=? AND v=? ORDER BY rowid DESC",(s,v))]

    def actor(self,name):
        return cap(article(name)) if name in self.c.classes else cap(name)

    def predict(self,s):
        facts=self.c.infer(s)
        for (v,o),(yes,path) in facts.items():
            if v!='have' or not yes:
                continue
            tool=singular(o)
            for action in self.objects(tool,'helps'):
                if ('can',action) in facts and not facts['can',action][0]:
                    self.last=s,tool
                    return f"If {article(s)} has {o} but cannot {action}, what does it use {o} for?"

    def after(self,text,memory,answer):
        if answer and answer.startswith("I'll remember that "):
            self.c.refresh(memory)
            s=self.c.topic
            if s and re.search(r"\b(cannot|can't|can not)\b",text.lower()):
                return self.predict(s) or answer
        return answer

    def respond(self,text,memory):
        q=text.lower().strip().rstrip("?.!").replace("’","'")
        self.c.classes.update(s for s, in self.db.execute(
            "SELECT DISTINCT s FROM links WHERE lower(source) LIKE 'the %' OR lower(source) LIKE 'a %' OR lower(source) LIKE 'an %'"))
        if q.startswith('/forget '):
            with self.db:
                self.db.execute("DELETE FROM links WHERE s=?",(q[8:].strip(),))
            self.last=None
            return
        if q=='/links':
            return " ".join(row[0].rstrip('.')+'.' for row in self.db.execute("SELECT DISTINCT source FROM links LIMIT 20")) or "No action lessons yet."
        if q.startswith('/parse '):
            return ', '.join(t[1]+' '+t[7]+' → '+t[6] for t in parse(text[7:]))
        if q.startswith('/similar '):
            rows=[t[0] for t in self.db.execute("SELECT source FROM links ORDER BY rowid DESC LIMIT 100")]
            rows.extend(k+" means "+v for k,v in list(memory.items())[-100:])
            score,line=nearest(q[9:],rows)
            return "Closest lesson: "+line if score>.34 else "No close lesson found."
        if q.startswith('/'):
            return
        m=re.fullmatch(r"(?:what(?:'s| is) (?:a |the )?)?(synonyms?|opposite|another word|antonym|broader term)(?: of| for)? (.+)",q)
        if m:
            return lexical(m[2],{'opposite':'opposite','antonym':'opposite','broader term':'kind'}.get(m[1],'synonym'))
        m=re.fullmatch(r"what (?:is|are) (.+?) used for",q)
        if m:
            tool=singular(noun(m[1]))
            known=self.objects(tool,'helps')
            if known:
                return "You taught me that "+article(tool)+" can help something "+join(known)+"."
            items=lookup(tool,'UsedFor')
            return "ConceptNet lists these uses: "+join(items[:3])+"." if items else "I don't know that use yet."
        if q.startswith('what do you know about '):
            s=singular(noun(q.removeprefix("what do you know about ")))
            if s in self.c.graph:
                return
            for rel,link in [('IsA','is a kind of'),('CapableOf','can'),('RelatedTo','is associated with')]:
                items=lookup(s,rel)
                if items:
                    return "According to ConceptNet, "+s+" "+link+" "+items[0]+"."
        if q.startswith(('i ','you ','we ','my ','your ','how do you','why ','if ','no,','actually','that ','she ','he ')) or " means " in q:
            return
        m=re.fullmatch(r"([\w-]+) helps? (?:[\w-]+ )?(?:to )?([\w-]+)",q)
        if m and not text.endswith('?'):
            self.save(singular(m[1]),'helps',m[2],text)
            return "I'll remember that "+q+"."
        m=re.fullmatch(r"([\w-]+) (?:([\w-]+) (?:using|with) (?:their |its )?([\w-]+)|uses? (?:their |its )?([\w-]+) to ([\w-]+))",q)
        if m and not text.endswith('?'):
            s=singular(m[1])
            if s=='they' and self.last:
                s=self.last[0]
            tool=singular(m[3] or m[4])
            action=m[2] or m[5]
            self.save(s,'uses:'+tool,action,text)
            other=[v for v in self.objects(tool,'helps') if v!=action]
            if other:
                categories=[wordnet().synsets(a,pos='v') for a in (other[0],action)]
                if all(group and group[0].lexname()=='verb.motion' for group in categories):
                    return (f"Maybe {tool}s help with different ways of moving. "
                            f"They can help some animals {other[0]}, while {article(s)} uses them to {action}.")
                return f"Maybe {tool}s serve more than one purpose. They can help some animals {other[0]}, while {article(s)} uses them to {action}."
            return "I'll remember that "+q+"."
        m=re.fullmatch(r"what (?:do|does) (.+?) use (?:their |its )?(.+) for",q)
        if m:
            s=singular(noun(m[1]))
            if s in ('they','it'):
                s=self.c.topic
            actions=self.objects(s,'uses:'+singular(m[2]))
            if actions:
                return cap(article(s))+" uses "+m[2]+" to "+join(actions)+"."
        ask=re.fullmatch(r"what (?:does|do) (?:a |an |the )?([\w'-]+) ([\w'-]+)",q)
        if ask:
            name,verb=ask.groups()
            objs=self.objects(name,verb)
            if objs:
                return self.actor(name)+" "+present(verb)+" "+join(objs)+"."
        if q.startswith(('what does ','what do ','who ')):
            tokens=parse(text)
            root=next((t[2].lower() for t in tokens if t[7]=='root'),None)
            sub=next((t[1].lower() for t in tokens if t[7]=='nsubj'),None)
            if sub and root:
                objs=self.objects(sub,root)
                if objs:
                    return cap(sub)+" "+present(root)+" "+join(objs)+"."
            if q.startswith('who ') and root:
                for s,o in self.db.execute("SELECT s,o FROM links WHERE v=?",(root,)):
                    if noun(o)==noun(' '.join(q.split()[2:])):
                        return self.actor(s)+" "+present(root)+" "+o+"."
            return
        if re.match(r"^(what|how|can|is|are|do|does|tell|who|where|when|describe|use|define|it|they)\b",q):
            return
        if text.endswith('?') or not 3<=len(q.split())<=8 or re.search(r"\b(is|are|can|cannot|can't|have|has|likes?|needs?|loves?|eats?|not|never|might|should|would|could|will|did|don't|doesn't|and|or)\b",q):
            return
        tokens=parse(text.rstrip('.')+'.')
        root=next((t for t in tokens if t[7]=='root' and t[3]=='VERB' and 'Tense=Pres' in t[5]),None)
        if not root:
            return
        sub=next((t for t in tokens if t[7]=='nsubj' and t[6]==root[0]),None)
        obj=next((t for t in tokens if t[7]=='obj' and t[6]==root[0]),None)
        offset=int(q.split()[0] in ('the','a','an'))
        if not sub or not obj or int(sub[0])!=1+offset or int(root[0])!=2+offset or int(obj[0])!=len(q.split()):
            return
        s,v,o=sub[1].lower(),root[2].lower(),' '.join(q.split()[2+offset:])
        if sub[3]=='PRON' or root[1].lower()!=present(v):
            return
        self.save(s,v,o,text)
        if offset:
            self.c.classes.add(s)
        return "I'll remember that "+(article(s) if offset else cap(s))+" "+present(v)+" "+o+"."

