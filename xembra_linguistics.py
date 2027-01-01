from pathlib import Path
from types import SimpleNamespace as NS
import copy, math, random, re
from xembra_recovered.xc_procedures import XCProcedures

def xc_language():
    source = (Path(__file__).parent/'xembra_recovered'/'language.xc').read_text(encoding='utf8')
    return XCProcedures(source, dict(math=math, re=re, copy=copy, random=random)).namespaces['language']

from functools import lru_cache
import numpy as np
from xembra_recovered import association_language as assoc, contextual_lexicon as lex
from xembra_recovered.language_engine import LanguageEngine, parse

EXAMPLES = {
    "mood": ("what do you think about how you feel", "how are you feeling today", "how would you describe your current mood", "how do you feel about your feelings"),
    "purpose": ("what gives you a sense of purpose", "what is your purpose", "what are you here for"),
    "thought": ("what do you think", "what's on your mind right now", "what are you thinking about"),
    "metaphor": ("how would you describe your mood in a metaphor", "give me a metaphor for how you feel"),
}
LABELS = tuple(EXAMPLES)

@lru_cache(1)
def prototypes():
    from xembra_native import vector
    return [np.stack([vector(q) for q in phrases]) for phrases in EXAMPLES.values()]


class Language:
    """Persistent vocabulary, creative channels and a linear correction layer."""
    def __init__(self, mind):
        from xembra_wordbank import WordBank
        self.bank = WordBank(mind.db)
        self.loaded = None
        self.random = random.Random()
        self.m = mind
        self.pet = LanguageEngine('Xembra')
        self.bird = NS(name='Xembra', uid=1, memory={}, world=NS(config={}, rng=random.Random(183)))
        self.xc = None
        self.weights = None
        self.last = None
        self.trace = 'No language match yet.'

    def engine(self):
        if self.xc is None:
            self.xc = xc_language()
            self.bird.linguistics = self.xc.initial_language()
        return self.xc

    def prepare(self):
        rows = list(self.bank.rows())
        if rows == self.loaded:
            return
        self.bird = NS(name='Xembra', uid=1, memory={}, world=NS(config={},rng=random.Random(183)))
        self.bird.linguistics = self.engine().initial_language()
        for source,words in rows:
            if words:
                lex.learn(self.bird,words,self.m.turns)
                assoc.hear(self.bird,words,source=source)
                self.engine().learn(self.bird,words,speaker_id=source)
        self.loaded = rows

    def generate(self, cmd, arg):
        self.prepare()
        bird = copy.deepcopy(self.bird)
        bird.world.rng.seed(self.random.getrandbits(64))
        assoc.memory_for(bird)['rng'] = self.random.getrandbits(31)
        dream = cmd == '/xc' and arg.lower() == 'dream'
        if dream:
            dreams = self.m.dynamics.dreams
            if not dreams:
                return 'No saved dream yet. Try /sleep first.'
            arg = dreams[-1].partition(' | ')[-1] or dreams[-1]
            self.engine().learn(bird,arg,speaker_id='dream')
        if cmd == '/compose':
            line = assoc.compose(bird,arg)
        elif arg.lower() == 'reflect':
            line = self.engine().reflect(bird)
        else:
            line = self.engine().compose(bird,prompt=arg)
        if not line:
            return 'Teach me a word or use /sample first.'
        if self.bank.capture:
            self.bank.save('dream output' if dream else 'generated',line)
        return ('Dream wordplay: ' if dream else 'Wordplay: ')+line

    def command(self, text):
        cmd, _, arg = text.strip().partition(' ')
        cmd = cmd.lower()
        arg = arg.strip()
        if cmd == '/language':
            state = 'on' if self.bank.enabled else 'off'
            if not self.bank.capture:
                state += ' (capture paused by /logs off)'
            return (self.trace + f' XC conversation learning {state}. /xc on|off, /xc stats, /origin WORD, '
                    '/usage WORD, /sample TEXT, /compose, /xc reflect, /xc dream. '
                    'Session corrections: /correct mood|thought|purpose|metaphor, /language-reset.')
        if cmd == '/language-reset':
            self.weights = self.last = self.loaded = None
            self.trace = 'No language match yet.'
            return 'Session corrections reset. Saved vocabulary retained. Use /xc clear for removal options.'
        if cmd == '/sample':
            if not re.search('[a-z]',arg,re.I):
                return 'Try /sample tiny purple birds sing at dawn'
            self.bank.save('sample',arg)
            return 'Saved a local language sample. Try /compose or /xc.'
        if cmd in ('/usage','/origin'):
            return self.bank.inspect(arg,cmd=='/usage')
        if cmd == '/xc':
            action = arg.lower()
            if action in ('on','off'):
                self.bank.toggle(action=='on')
                return 'Automatic XC conversation learning '+action+'.'
            if action == 'clear':
                return 'Use /xc clear confirm to delete saved samples, conversation vocabulary and output history. Facts and definitions remain.'
            if action == 'clear confirm':
                self.bank.remove()
                self.loaded = None
                return 'XC samples and output history cleared. Saved facts and definitions remain available.'
            if action == 'stats':
                from collections import Counter
                self.prepare()
                counts = Counter(s for s,_ in self.bank.rows(True))
                return f"{len(self.bird.linguistics['tokens'])} active XC words. Retained sources: {dict(counts)}"
        if cmd in ('/compose','/xc'):
            return self.generate(cmd,arg)
        if cmd == '/correct':
            if not self.last or arg not in LABELS:
                return 'Ask a self-description question first, then /correct mood, thought, purpose or metaphor.'
            x, scores = self.last
            i = LABELS.index(arg)
            j = max((k for k in range(len(scores)) if k != i),key=scores.__getitem__)
            step = max(0., float(.85-scores[i]), float(scores[j]-scores[i]+.25)/2)
            self.weights[i] += step*x
            self.weights[j] -= step*x
            self.last = None
            return 'Session correction applied. Ask again to test it.'

    def answer(self, text, memory):
        q = ' '.join(text.lower().strip().rstrip('?! .').replace('’',"'").split())
        q = re.sub(r'^waht\b','what',q)
        match = re.fullmatch(r"(?:what does (?:the word )?(.+?) mean(?: to you)?|what is the meaning of (.+?)|define (.+?))",q)
        if match:
            word = next(x for x in match.groups() if x)
            if word in memory:
                triple = parse(word+' means '+memory[word], 'user','Xembra')
                if triple and triple[0] == word and triple[2] == memory[word].lower() and not triple[3]:
                    return 'You taught me that '+self.pet.clause(dict(triple=triple)).rstrip('.')+'.'
                return f'You taught me that {word} means {memory[word]}.'
        if len(q)>120 or not re.match(r"^(what|how|why|can you|could you|do you|tell me|describe)\b",q):
            return
        if not re.search(r"\b(you|your|you're)\b",q) or re.search(r"\b(?:my|not|never|don't|isn't|his|her|their)\b",q):
            return
        if q not in ('what are you here for',) and re.search(r"\b(?:about|of|for) (?!how you feel|your (?:feelings|mood)|purpose|you$)",q):
            return
        from xembra_native import ROOT
        if not all((ROOT/name).is_file() for name in ("tokenizer.json", "encoder.onnx")):
            self.trace = "Missing local encoder files."
            return
        try:
            from xembra_native import vector
            x = vector(q)
            sims = np.array([max(matrix @ x) for matrix in prototypes()])
        except (ImportError, OSError, RuntimeError, ValueError):
            self.trace = 'Encoder unavailable.'
            return
        if self.weights is None:
            self.weights = np.zeros((len(LABELS),len(x)))
        scores = sims + self.weights @ x
        self.last = x,scores
        i,j = np.argsort(scores)[-2:][::-1]
        label = LABELS[i]
        self.trace = f'Best match {label}, similarity {sims[i]:.2f}, adjusted margin {scores[i]-scores[j]:.2f}.'
        if scores[i]<.76 or scores[i]-scores[j]<.045:
            self.trace += ' Abstained.'
            return
        m = self.m
        if label == 'purpose':
            return 'My role is to learn what you teach me, connect ideas and explain my answers. I can report programmed goals, but I cannot verify a felt sense of purpose.'
        if label == 'thought':
            return m.meta.command('/thinking')
        if label == 'metaphor':
            image = 'a lake at dawn' if m.mood=='calm' else 'a kite catching the wind' if m.e['mood']>=60 else 'rain on a quiet roof'
            return f'My simulated mood is {m.mood}. I would compare it to {image}.'
        triple = parse('Xembra is '+m.mood,'user','Xembra')
        clause = self.pet.clause(dict(triple=('Xembra',*triple[1:])))
        return f'{clause}. My curiosity is {m.e["curiosity"]:.1f}/100. '+m.reflection.mood()
