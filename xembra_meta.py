"""Session-only inspection of native reflection cycles."""
from collections import deque
from dataclasses import dataclass
import re
from xembra_concepts import sentence, opposing_rules

ALIASES = {
    '/thinking': ('what are you thinking', 'what are you thinking about', "what's on your mind", 'what is on your mind'),
    '/whythisthought': ('why that thought', 'why are you thinking about that', 'why did you think that', 'why this thought'),
    '/introspect': ('what do you think about that thought', 'what do you think about your thoughts', 'what do you think about what you are thinking', "what do you think about what you're thinking"),
    '/uncertainty': ('what are you uncertain about', 'what are you unsure about'),
    '/conflicts': ('do any of your beliefs conflict', 'do you have any conflicting beliefs'),
    '/reflect deeper': ('reflect deeper', 'think more deeply about that'),
    '/metacognition': ('how do you think about your thoughts',),
    '/thoughts': ('show me your recent thoughts',),
}

@dataclass(frozen=True)
class Trace:
    turn: int
    origin: str
    word: str
    attention: str
    inner: str
    outer: str
    signals: str

    def show(self, outer=False):
        return f"Turn {self.turn} ({self.origin}), focus {self.word}. {self.outer if outer else self.inner}"


def conflicts(graph, subject):
    """Compare shortest positive class paths without changing the inference engine."""
    lines = []
    for root in ([subject] if subject else graph):
        for (d,a),(e,b) in opposing_rules(graph, root).values():
            label = 'Unresolved equal-depth conflict' if d == e else 'Exception, closer rule wins'
            lines.append(f"{root} — {label}. {sentence(a)} vs {sentence(b)}.")
            if len(lines) >= 5:
                return '\n'.join(lines)
    return '\n'.join(lines)
    return '\n'.join(lines) or 'I found no opposing class rules in the lessons I checked.'


class Meta:
    def __init__(self, mind):
        self.m = mind
        self.history = deque(maxlen=10)
        self.select(None)

    def select(self, item, outer=False):
        self.item, self.outer, self.level = item, outer, 0

    def record(self, result, origin):
        m = self.m
        word = m.learning.recent_word
        attention = getattr(m.learning, 'attention', {})
        reason = attention.get(word, 'I reused my recent focus without a recorded score.')
        item = Trace(m.turns, origin, word, reason, result['inner'] or result['thought'],
                     result['thought'] or result['inner'], getattr(m.learning,'inner_signals',''))
        self.history.append(item)
        if origin == 'manual':
            self.select(item, True)

    def review(self):
        m = self.m
        t = m.feedback.turn
        result = m.dynamics.clock.review
        if m.feedback.pending:
            result += ' ' + m.feedback.inspect('/focus')
        if t.depth:
            result += ' Last proof used ' + ('a direct lesson.' if t.depth == 1 else f'inference across {t.depth} steps.')
        return result

    def command(self, text):
        q = re.sub(r'\s+', ' ', text.lower().strip().rstrip('?.!').replace('’',"'"))
        q = re.sub(r'^xembra,? ', '', q)
        cmd = next((k for k,v in ALIASES.items() if q in v), q)
        latest = self.history[-1] if self.history else None
        if cmd == '/thought':
            self.select(latest)
            return None
        if cmd.startswith('/conflicts ') or cmd == '/conflicts':
            subject = cmd.partition(' ')[2].strip()
            graph = getattr(getattr(self.m, 'dream_concepts', None), 'graph', {})
            if subject and subject not in graph:
                return 'No recorded lessons for ' + subject + '.'
            return conflicts(graph, subject)
        if cmd not in ALIASES:
            return None
        if cmd == '/metacognition':
            return (f'{len(self.history)}/10 recent reflections in this session. '
                    '/thinking /thoughts /whythisthought /introspect /reflect deeper '
                    '/uncertainty /conflicts [name]. For imagined dream material use /dreamwhy.')
        if cmd == '/uncertainty':
            return self.review()
        if cmd == '/thoughts':
            return '\n'.join(t.show() for t in reversed(self.history)) or 'No reflections this session.'
        if cmd == '/thinking' or self.item is None:
            self.select(latest)
        t = self.item
        if not t:
            return 'No recorded thought this session. Tell me something, then try /reflect.'
        if cmd == '/thinking':
            return t.show()
        if cmd == '/whythisthought':
            detail = ('The autonomous line uses separate wording. My inner line was selected this way. '
                      if self.outer else '')
            return f"Turn {t.turn}, {t.origin}. My focus was {t.word}. {t.attention} {detail}{t.signals}"
        if cmd == '/introspect':
            self.level = 0
            line = t.outer if self.outer else t.inner
            match = 'names' if re.search(
                r'\b'+re.escape(t.word)+r'\b', line, re.I) else 'does not name'
            return (f'“{line}” My wording {match} my focus, {t.word}. '
                    'I generated that description from a template. It gives me no new evidence about the subject.')
        if self.level == 0:
            self.level = 1
            same = sum(x.word == t.word for x in self.history)
            return (f'I counted {same} stored cycles focused on {t.word} in this session window. '
                    'Repeated attention can come from reusing one word. It cannot confirm a belief.')
        if self.level == 1:
            self.level = 2
            c = getattr(self.m, 'dream_concepts', None)
            facts = c.infer(t.word) if c else {}
            if not facts:
                return f'I have no supporting concept rules for {t.word}. I can ask for a lesson.'
            (v,o),(pos,path) = next(iter(facts.items()))
            basis = 'Direct lesson' if len(path)==1 else f'Inference in {len(path)} steps'
            return f'{basis} in my current memory. {sentence((t.word,v,o,pos))}. I can check exceptions with /conflicts {t.word}.'
        return 'I reached my two-step review limit. Use /thinking to select the latest thought.'
