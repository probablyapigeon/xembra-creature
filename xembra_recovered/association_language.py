"""Per-bird word associations, adapted from Glodunk's XC language policy.

Weighted words, directed transitions, prompt overlap and occasional syllable
drift generate wordplay. Hearing is lexical evidence, never a fact or lesson.
The isolated saved RNG does not consume the historical simulation's randomness.
"""
import copy
import hashlib
import math
import re

MAX_WORDS, MAX_LINKS, MAX_PHRASES, MAX_HISTORY = 128, 512, 32, 24
MAX_COUNT = 1_000_000
_TOKEN = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)


def words(text):
    return [w[:24] for w in _TOKEN.findall(str(text)[:500].lower())][:32]


def _count(value, low=0, high=MAX_COUNT):
    return type(value) is int and low <= value <= high


def validate(m):
    fields = {'version', 'rng', 'tokens', 'bigrams', 'dialect', 'origins',
              'phrases', 'heard', 'spoken', 'history', 'peer_seen'}
    if not isinstance(m, dict) or set(m) != fields or type(m['version']) is not int or m['version'] != 1:
        raise ValueError('Invalid association language checkpoint')
    if not _count(m['rng'], high=2**32-1) or not all(_count(m[k]) for k in ('heard', 'spoken')):
        raise ValueError('Invalid association counter')
    for k in ('tokens', 'bigrams', 'dialect', 'origins'):
        if not isinstance(m[k], dict) or len(m[k]) > MAX_WORDS:
            raise ValueError('Invalid association vocabulary')
    keys = set(m['tokens'])
    if set(m['dialect']) != keys or set(m['origins']) != keys:
        raise ValueError('Invalid association provenance')
    for w, n in m['tokens'].items():
        if not isinstance(w, str) or words(w) != [w] or not _count(n, 1):
            raise ValueError('Invalid associated word')
        if not _count(m['dialect'][w], 1, 5) or not isinstance(m['origins'][w], str) or not 0 < len(m['origins'][w]) <= 80:
            raise ValueError('Invalid associated dialect')
    edges = 0
    for a, row in m['bigrams'].items():
        if a not in keys or not isinstance(row, dict) or not row or len(row) > MAX_WORDS:
            raise ValueError('Invalid association transitions')
        for b, n in row.items():
            if b not in keys or not _count(n, 1):raise ValueError('Invalid association transition')
        edges += len(row)
    if edges > MAX_LINKS:raise ValueError('Too many association transitions')
    if not isinstance(m['phrases'], list) or len(m['phrases']) > MAX_PHRASES:
        raise ValueError('Invalid association phrases')
    if any(not isinstance(p, str) or not p or len(p)>800 or ' '.join(words(p)) != p for p in m['phrases']):
        raise ValueError('Invalid association phrase')
    if not isinstance(m['peer_seen'], list) or len(m['peer_seen']) > 32 or any(not isinstance(s,str) or not re.fullmatch('[0-9a-f]{64}',s) for s in m['peer_seen']):
        raise ValueError('Invalid peer speech history')
    if not isinstance(m['history'], list) or len(m['history']) > MAX_HISTORY:
        raise ValueError('Invalid association history')
    for row in m['history']:
        if not isinstance(row, dict) or set(row) != {'kind','source','text'} or row['kind'] not in ('player','peer','said'):
            raise ValueError('Invalid association history entry')
        if not isinstance(row['source'], str) or not 0 < len(row['source']) <= 80 or not isinstance(row['text'], str) or not 0 < len(row['text']) <= 500:
            raise ValueError('Invalid association history entry')


def _prune(m):
    while len(m['tokens']) > MAX_WORDS:
        del m['tokens'][min(m['tokens'], key=lambda w: (m['tokens'][w], w))]
    for k in ('dialect','origins'):
        m[k] = {w:v for w,v in m[k].items() if w in m['tokens']}
    links = {a:{b:n for b,n in row.items() if b in m['tokens']}
             for a,row in m['bigrams'].items() if a in m['tokens']}
    edges = sorted((n,a,b) for a,row in links.items() for b,n in row.items())
    for _,a,b in edges[:max(0,len(edges)-MAX_LINKS)]:del links[a][b]
    m['bigrams'] = {a:row for a,row in links.items() if row}


def _learn(m, text, source, peer=False, record=True):
    seq = words(text)
    if not seq:return
    source = str(source)[:80] or 'unknown'
    if peer:
        stamp = hashlib.sha256((source+'\0'+' '.join(seq)).encode()).hexdigest()
        if stamp in m['peer_seen']:return
        m['peer_seen'].append(stamp);del m['peer_seen'][:-32]
    weight = 1 if peer else 3
    for w in seq:
        m['tokens'][w] = min(MAX_COUNT,m['tokens'].get(w,0)+weight)
        m['origins'].setdefault(w,source)
        m['dialect'].setdefault(w,1+int(hashlib.sha256((str(m['rng'])+w).encode()).hexdigest()[:8],16)%5)
    for a,b in zip(seq,seq[1:]):
        row=m['bigrams'].setdefault(a,{})
        row[b]=min(MAX_COUNT,row.get(b,0)+weight)
    phrase=' '.join(seq)
    if phrase in m['phrases']:m['phrases'].remove(phrase)
    m['phrases'].append(phrase);del m['phrases'][:-MAX_PHRASES]
    m['heard']=min(MAX_COUNT,m['heard']+1)
    if record:
        m['history'].append({'kind':'peer' if peer else 'player','source':source,'text':str(text)[:500]})
        del m['history'][:-MAX_HISTORY]
    _prune(m)


def memory_for(bird):
    if hasattr(bird,'association_memory'):return bird.association_memory
    seed=int(hashlib.sha256((str(bird.uid)+'\0'+bird.name).encode()).hexdigest()[:8],16)
    m={'version':1,'rng':seed,'tokens':{},'bigrams':{},'dialect':{},'origins':{},
       'phrases':[],'heard':0,'spoken':0,'history':[],'peer_seen':[]}
    # Lazy migration learns only attributed old player material. Import and
    # inspection remain pure; old checkpoints are not rewritten on load.
    old=getattr(bird,'speech_memory',{}).get('phrases',[])
    corpus=[r['text'] for r in old if r.get('hops',0)==0]
    if not corpus:corpus=list(bird.memory.get('player_interactions',[]))[-MAX_PHRASES:]
    if not corpus:corpus=sorted(bird.memory.get('player_words',[]))[:MAX_WORDS]
    for text in corpus:_learn(m,text,'player',record=False)
    bird.association_memory=m
    return m


def hear(bird,text,source='player',peer=False):
    if peer and source==bird.uid:return
    _learn(memory_for(bird),text,source,peer)


def _draw(m):
    m['rng']=(1664525*m['rng']+1013904223)%2**32
    return m['rng']/2**32


def _choose(m,weighted):
    point=_draw(m)*sum(n for _,n in weighted)
    for value,n in weighted:
        point-=n
        if point<0:return value
    return weighted[-1][0]


def compose(bird,prompt='',record=True):
    m=memory_for(bird)
    if not m['tokens']:return None
    def weighted(seq):return [(w,max(1,int(math.sqrt(m['tokens'][w])))*m['dialect'][w]) for w in seq]
    overlap=list(dict.fromkeys(w for w in words(prompt) if w in m['tokens']))
    word=_choose(m,weighted(overlap or list(m['tokens'])))
    sentence=[word]
    for _ in range(3+int(_draw(m)*6)):
        row=m['bigrams'].get(word,{})
        word=(_choose(m,[(w,n*m['dialect'][w]) for w,n in row.items()]) if row and _draw(m)<.78
              else _choose(m,weighted(list(m['tokens']))))
        sentence.append(word)
    drift_draw = _draw(m)
    if record and drift_draw<.05:
        i=int(_draw(m)*len(sentence));a=sentence[i];b=_choose(m,weighted(list(m['tokens'])))
        drift=(a[:max(1,len(a)//2)]+b[len(b)//2:])[:24]
        if drift not in m['tokens'] and words(drift)==[drift]:
            m['tokens'][drift]=1;m['dialect'][drift]=5;m['origins'][drift]=str(bird.uid)[:80]
            sentence[i]=drift;_prune(m)
    text=' '.join(sentence)
    if text in m['phrases'] or text==' '.join(words(prompt)):
        alternatives=[w for w in m['tokens'] if w!=sentence[-1]]
        if alternatives:sentence[-1]=_choose(m,weighted(alternatives));text=' '.join(sentence)
    text=text[:180]
    if record:record_said(bird,text)
    return text


def record_said(bird,text):
    m=memory_for(bird)
    m['spoken']=min(MAX_COUNT,m['spoken']+1)
    m['history'].append({'kind':'said','source':str(bird.uid)[:80],'text':text[:180]});del m['history'][:-MAX_HISTORY]


def status(bird):
    m=getattr(bird,'association_memory',None)
    if m is None:return {'available':False,'words':0,'heard':0,'spoken':0,'history':[]}
    return {'available':bool(m['tokens']),'words':len(m['tokens']),'heard':m['heard'],
            'spoken':m['spoken'],'history':copy.deepcopy(m['history'][-8:])}


def exchange(first,second,tick):
    """Occasional two-turn wordplay; ordinary grounded exchanges stay available."""
    if not all(len(memory_for(b)['tokens'])>=2 for b in (first,second)):return None
    if _draw(first.association_memory)>=.35:return None
    turns=[];prompt=''
    for bird,listener in ((first,second),(second,first)):
        text=compose(bird,prompt)
        hear(listener,text,bird.uid,peer=True)
        turns.append({'speakerId':bird.uid,'targetId':listener.uid,'text':text,
                      'speechMode':'playful','intent':'wordplay','topic':'learned word associations',
                      'grounding':{'provenance':'wordplay','sourceId':bird.uid,'tick':tick},
                      'responseTo':None if not turns else 0})
        prompt=text
    return tuple(turns)
