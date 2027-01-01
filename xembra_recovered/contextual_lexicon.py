"""Bounded word-to-evidence associations, not a general language interpreter.

Only structured observations, explicit player lessons, and copies of those records
enter this store. Displayed/generated dialogue is never parsed or learned.
"""
import copy
import math
import re
from . import game_glossary

MAX_WORDS = 64
MAX_EVIDENCE = 3
MAX_ASKED = 32
MAX_HOPS = 2
MAX_TICK = 1_000_000_000
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)
UID = re.compile(r'lonk-[1-9][0-9]{0,9}')
STOP = frozenset(('a an the and or of to in on is are it i you we they my your '
                  'this that for with as at was were be am do does can could '
                  'would should have has how what why when where please me '
                  'like some any these those its our their them us just also').split())
KINDS = ('item', 'place', 'mood', 'meaning', 'description', 'example')
CHANGES = {'item': ('present', 'gained', 'lost', 'mentioned'),
           'place': ('present', 'visited', 'mentioned'),
           'mood': ('present', 'changed'), 'meaning': ('taught',),
           'description': ('taught',), 'example': ('said',)}


def words(text):
    return [w[:24].rstrip("'’") for w in WORD.findall(str(text)[:512].lower())[:24]]



def sentence_words(prompt):
    """Recognize a small explicit word-play command, not arbitrary intent.

    The suffix supplies sounds to put in an imagined sentence. It supplies no
    definitions, grammatical categories, or world facts. Read-only and bounded.
    """
    if not isinstance(prompt, str) or len(prompt) > 512:
        return []
    match = re.fullmatch(
        r"\s*(?:please\s+)?(?:make|write|create|say|generate)\s+"
        r"(?:me\s+)?(?:a\s+)?(?:(?:new|fun|funny|silly|chaotic|coherent)\s+)?"
        r"sentence\s+(?:with|using)\s+"
        r"(?:(?:some\s+)?(?:fun\s+|funny\s+|silly\s+)?words?\s+)?"
        r"(?:like\s+)?(.+?)\s*[.!?]?\s*", prompt, re.I)
    if not match:
        return []
    supplied = WORD.findall(match.group(1).lower())
    if not supplied or len(supplied) > 12 or any(len(w) > 24 for w in supplied):
        return []
    # Retain order and repetition: these are deliberately supplied sounds.
    return [w for w in supplied if w not in STOP][:6]


def sentence_lines(prompt, mode='clear'):
    """Authored fiction only; callers select with private presentation RNG."""
    supplied = sentence_words(prompt)
    if not supplied:
        return []
    phrase = ' '.join(supplied)[:100].rstrip()
    if mode == 'playful':
        return [f'Imagine: "{phrase}" has challenged the moon to a spoon duel.',
                f'In my nonsense story, "{phrase}" is the password for a hat tornado.',
                f'Picture "{phrase}" arriving on a tiny thunder-powered pancake.',
                f'What if "{phrase}" made the clouds honk backward?',
                f'Imagine a choir of socks yelling "{phrase}" at breakfast.',
                f'In a ridiculous dream, "{phrase}" wins the invisible egg race.']
    return [f'Imagine a tiny bird shouting "{phrase}" at the moon.',
            f'In a silly story, the secret password is "{phrase}".',
            f'Picture a parade of birds singing "{phrase}" as they march.',
            f'What if a little bird named its imaginary boat "{phrase}"?',
            f'Imagine a feathered poet ending every song with "{phrase}".',
            f'In my made-up story, "{phrase}" is written on a very small crown.']

def _text(value, bound=120):
    return isinstance(value, str) and 0 < len(value) <= bound and not any(ord(c) < 32 for c in value)


def _integer(value, bound=MAX_TICK):
    return type(value) is int and 0 <= value <= bound


def _uid(value):
    return isinstance(value, str) and UID.fullmatch(value) is not None


def _label(name, uid):
    # Legacy saves allow line breaks in display names. Evidence labels are
    # single-line presentation text; the unchanged UID carries identity.
    return ' '.join(str(name).split())[:80] or uid


def _word(value):
    return _text(value, 24) and words(value) == [value]


def validate(store, owner_uid=None, tick=None):
    bound = MAX_TICK if tick is None else min(tick, MAX_TICK)
    if (not isinstance(store, dict) or set(store) != {'version', 'entries', 'pending', 'asked', 'cooldown'}
            or type(store['version']) is not int or store['version'] != 1):
        raise ValueError('Invalid contextual word memory.')
    if not _integer(store['cooldown'], 6):
        raise ValueError('Invalid clarification cooldown.')
    asked = store['asked']
    if (not isinstance(asked, list) or len(asked) > MAX_ASKED
            or any(not _word(w) for w in asked) or len(set(asked)) != len(asked)):
        raise ValueError('Invalid clarification history.')
    pending = store['pending']
    if pending is not None and (not isinstance(pending, dict)
            or set(pending) != {'word', 'tick', 'remaining'} or not _word(pending['word'])
            or pending['word'] not in asked or not _integer(pending['tick'], bound)
            or type(pending['remaining']) is not int or not 1 <= pending['remaining'] <= 4):
        raise ValueError('Invalid pending clarification.')
    entries = store['entries']
    if not isinstance(entries, list) or len(entries) > MAX_WORDS:
        raise ValueError('Too many contextual words.')
    seen = set()
    for entry in entries:
        if (not isinstance(entry, dict) or set(entry) != {'word', 'evidence'}
                or not _word(entry['word']) or entry['word'] in seen):
            raise ValueError('Invalid contextual word.')
        seen.add(entry['word'])
        evidence = entry['evidence']
        if not isinstance(evidence, list) or not 1 <= len(evidence) <= MAX_EVIDENCE:
            raise ValueError('Invalid contextual evidence count.')
        keys = set()
        for row in evidence:
            if (not isinstance(row, dict) or set(row) != {'kind', 'meaning', 'example', 'change', 'provenance',
                    'sourceId', 'sourceName', 'tick', 'hops', 'viaId', 'viaName', 'revision'}
                    or row['kind'] not in KINDS or not _text(row['meaning'], 80)
                    or not _text(row['example']) or row['change'] not in CHANGES[row['kind']]
                    or row['provenance'] not in ('observed', 'player', 'heard')
                    or not (row['sourceId'] == 'player' or _uid(row['sourceId']))
                    or not _text(row['sourceName'], 80) or not _integer(row['tick'], bound)
                    or not _integer(row['hops'], MAX_HOPS) or not _integer(row['revision'], 1_000_000)):
                raise ValueError('Invalid contextual evidence.')
            natural = row['kind'] in ('item', 'place', 'mood')
            if natural != (row['sourceId'] != 'player'):
                raise ValueError('Invalid contextual origin.')
            if row['provenance'] == 'heard':
                if (not 1 <= row['hops'] <= MAX_HOPS or not _uid(row['viaId'])
                        or not _text(row['viaName'], 80) or row['viaId'] == owner_uid
                        or row['sourceId'] == owner_uid):
                    raise ValueError('Invalid peer word attribution.')
            elif (row['hops'] != 0 or row['viaId'] is not None or row['viaName'] is not None
                    or (row['provenance'] == 'observed') != natural
                    or (natural and owner_uid is not None and row['sourceId'] != owner_uid)
                    or (row['provenance'] == 'observed' and row['change'] == 'mentioned')):
                raise ValueError('Invalid direct word attribution.')
            key = _key(row)
            if key in keys:
                raise ValueError('Duplicate contextual evidence.')
            keys.add(key)


def memory_for(bird):
    if not hasattr(bird, 'word_memory'):
        bird.word_memory = {'version': 1, 'entries': [], 'pending': None, 'asked': [], 'cooldown': 0}
    # Old birds gain the read-only glossary without replacing their evidence.
    # Dismiss a stale question about an already bundled word at first real use.
    pending=bird.word_memory['pending']
    if pending and game_glossary.knows(pending['word']):bird.word_memory['pending']=None
    return bird.word_memory


def _key(row):
    # Meanings from the player are latest-taught usage, not accumulating votes.
    # Observations of distinct objects/places remain distinct evidence.
    return row['kind'], row['sourceId'], row['meaning'] if row['kind'] in ('item', 'place', 'mood') else ''


def _put(store, word, row):
    if not _word(word) or word in STOP:
        return False
    entry = next((e for e in store['entries'] if e['word'] == word), None)
    previous = next((e for e in entry['evidence'] if _key(e) == _key(row)), None) if entry else None
    row = dict(row)
    if previous:
        same_content = all(previous[k] == row[k] for k in row if k != 'revision')
        if same_content:
            return False
        incoming_age = row['tick'], row['revision']
        prior_age = previous['tick'], previous['revision']
        if row['provenance'] == 'heard':
            # Source revisions survive forwarding. Only a newer original lesson
            # (or a genuinely shorter route) can replace an existing peer copy.
            if (previous['provenance'] != 'heard' or incoming_age < prior_age
                    or (incoming_age == prior_age and previous['hops'] <= row['hops'])):
                return False
        elif previous['tick'] > row['tick']:
            return False
        else:
            row['revision'] = min(1_000_000, previous['revision'] + 1)
        entry['evidence'].remove(previous)
    if (entry is not None and len(entry['evidence']) >= MAX_EVIDENCE
            and row['provenance'] == 'heard'
            and not any(e['provenance'] == 'heard' for e in entry['evidence'])):
        return False
    if entry is None:
        entry = {'word': word, 'evidence': []}
        store['entries'].append(entry)
    entry['evidence'].append(copy.deepcopy(row))
    if len(entry['evidence']) > MAX_EVIDENCE:
        # Keep first-hand evidence when many reports of the same word arrive.
        discard = next((e for e in entry['evidence'] if e['provenance'] == 'heard'), entry['evidence'][0])
        entry['evidence'].remove(discard)
    store['entries'].remove(entry)
    store['entries'].append(entry)
    del store['entries'][:-MAX_WORDS]
    if row['kind'] in ('meaning', 'description') and store['pending'] and store['pending']['word'] == word:
        store['pending'] = None
    return True


def mood_word(value):
    value = value if type(value) in (int, float) and math.isfinite(value) else 50
    return 'cheerful' if value > 65 else 'low' if value < 35 else 'steady'


def observe(bird, facts, tick, names=None):
    """Copy typed evidence; neither printed stories nor arbitrary text qualify."""
    names = names or {}
    for fact in facts:
        kind = fact['kind']
        if kind not in ('item', 'place', 'mood'):
            continue
        observed = fact['provenance'] == 'observed'
        if observed and fact['sourceId'] != bird.uid:
            continue
        if not observed and fact['sourceId'] == bird.uid:
            continue
        topic = mood_word(fact['value']) if kind == 'mood' else fact['topic']
        if not _text(topic, 80):
            continue
        example = {'item': 'Item ', 'place': 'Place ', 'mood': 'Mood '}[kind] + fact['change'] + ': ' + topic
        name = _label(names.get(fact['sourceId'], bird.name if observed else fact['sourceId']), fact['sourceId'])
        row = {'kind': kind, 'meaning': topic, 'example': example[:120], 'change': fact['change'],
               'provenance': 'observed' if observed else 'heard', 'sourceId': fact['sourceId'],
               'sourceName': name, 'tick': fact['tick'], 'hops': 0 if observed else 1, 'revision': 0,
               'viaId': None if observed else fact['sourceId'], 'viaName': None if observed else name}
        for word in dict.fromkeys(words(topic)):
            _put(memory_for(bird), word, row)


def observe_present(bird, tick):
    facts = [{'kind': 'item', 'topic': item, 'change': 'present', 'value': None}
             for item in sorted(set(bird.inventory))]
    if bird.territory:
        facts.append({'kind': 'place', 'topic': bird.territory, 'change': 'present', 'value': None})
    facts.append({'kind': 'mood', 'topic': 'how things are going', 'change': 'present',
                  'value': bird.emotion.get('joy', 50)})
    observe(bird, [dict(f, sourceId=bird.uid, provenance='observed', tick=tick) for f in facts], tick)


def _lesson(text, pending):
    # Full-message anchored, deliberately narrow syntax. Negation and arbitrary
    # multi-clause prose are never converted into inferred world properties.
    full_words = WORD.findall(text.lower())
    if len(text) > 512 or len(full_words) > 24 or any(len(w) > 24 for w in full_words):
        return None
    normalized = ' '.join(words(text))
    # A final full stop is allowed; sentence boundaries/conjunctions are not
    # quietly stripped into a definition with a different scope.
    body = text.strip().rstrip('.')
    if (any(c in body for c in '.;!?\n') or re.search(r'\b(and|but|because|although|or)\b', body, re.I)
            or not normalized):
        return None
    match = re.fullmatch(r"([^ ]+) (means|is|are|feels) (.+)", normalized)
    if match:
        word, verb, meaning = match.groups()
        if word in ('it', 'that', 'this'):
            if not pending or word != 'it' or verb not in ('means', 'is'):
                return None
            word = pending['word']
        if word in STOP or len(meaning) > 80:
            return None
        return word, ('meaning' if verb == 'means' else 'description'), meaning
    return None


def learn(bird, text, tick):
    store = memory_for(bird)
    lesson = _lesson(text, store['pending'])
    if lesson:
        word, kind, meaning = lesson
        row = {'kind': kind, 'meaning': meaning, 'example': ' '.join(words(text))[:120],
               'change': 'taught', 'provenance': 'player', 'sourceId': 'player', 'sourceName': 'Player',
               'tick': tick, 'hops': 0, 'viaId': None, 'viaName': None, 'revision': 0}
        _put(store, word, row)
        if store['pending'] and store['pending']['word'] == word:
            store['pending'] = None
        return
    # Mere exposure is a remembered example, not a guessed definition.
    example = ' '.join(words(text))[:120]
    if not example:
        return
    row = {'kind': 'example', 'meaning': 'player usage', 'example': example, 'change': 'said',
           'provenance': 'player', 'sourceId': 'player', 'sourceName': 'Player',
           'tick': tick, 'hops': 0, 'viaId': None, 'viaName': None, 'revision': 0}
    for word in dict.fromkeys(sentence_words(text) or words(text)):
        _put(store, word, row)
    # Unrelated chatter cancels the conversational question; it is not its answer.
    store['pending'] = None


def turn(store):
    if store['cooldown']:
        store['cooldown'] -= 1
    if store['pending']:
        store['pending']['remaining'] -= 1
        if store['pending']['remaining'] == 0:
            store['pending'] = None


def candidates(store, row_words, prompt=''):
    entries = [e for e in store['entries'] if e['word'] in row_words and e['word'] not in STOP]
    asked = set(words(prompt))
    topical = [e for e in entries if e['word'] in asked]
    entries = topical or entries
    result = [(e['word'], r) for e in entries for r in e['evidence']]
    substantive = [(w, r) for w, r in result if r['kind'] != 'example']
    # A meaningful lesson/observation wins over an unrelated word in its example.
    return substantive or result


def clarification(store, word, prompt, tick):
    opted_in=bool(re.match(r'^\s*(?:please\s+)?(?:quiz me|ask me about|you may ask about)\b',prompt or '',re.I))
    if (not opted_in or game_glossary.knows(word) or not prompt or sentence_words(prompt) or re.search(r'(.)\1{3,}', word)
            or word not in words(prompt) or word in STOP
            or store['pending'] is not None or store['cooldown'] or word in store['asked']):
        return None
    entry = next((e for e in store['entries'] if e['word'] == word), None)
    if entry and any(r['kind'] != 'example' for r in entry['evidence']):
        return None
    store['asked'].append(word)
    del store['asked'][:-MAX_ASKED]
    store['pending'] = {'word': word, 'tick': tick, 'remaining': 4}
    store['cooldown'] = 6
    return f'What does "{word}" mean here? You can teach me: {word} means ...'


def line(word, row, bird):
    kind, meaning = row['kind'], row['meaning']
    if row['provenance'] == 'observed':
        if kind == 'item':
            prefix = 'I have ' if meaning in bird.inventory else 'I remember having '
        elif kind == 'place':
            prefix = 'I am at ' if meaning == bird.territory else 'I remember being at '
        else:
            prefix = 'I feel ' if mood_word(bird.emotion.get('joy', 50)) == meaning else 'I remember feeling '
        return prefix + meaning + '.'
    if row['provenance'] == 'heard':
        via = row['viaName'][:32]
        if kind in ('item', 'place', 'mood'):
            return f'{via} mentioned {meaning}.'
        if kind == 'example':
            return f'{via} passed on "{row["example"][:70]}" as an example of "{word}".'
        return f'{via} passed on the player\'s lesson: "{word}" ' + ('means ' if kind == 'meaning' else 'was described as ') + f'"{meaning}".'
    if kind == 'meaning':
        return f'You taught me "{word}" means "{meaning}".'
    if kind == 'description':
        return f'You described "{word}" as "{meaning}".'
    return f'I remember you using "{word}" in "{row["example"][:90]}".'



def renderings(word, row, bird):
    """Equivalent attributed phrasings, never inferred or imaginary evidence."""
    original = line(word, row, bird)
    kind, meaning = row['kind'], row['meaning']
    if row['provenance'] == 'observed':
        if kind == 'item':
            alternatives = ([f'{meaning} is in my inventory.', f'I am carrying {meaning}.',
                             f'Among my things: {meaning}.'] if meaning in bird.inventory else
                            [f'{meaning} used to be in my inventory.', f'I had {meaning} before.'])
        elif kind == 'place':
            alternatives = ([f'Here I am at {meaning}.', f'My current spot is {meaning}.',
                             f'{meaning} is where I am.'] if meaning == bird.territory else
                            [f'I was at {meaning} before.', f'{meaning} is a place I remember being.'])
        else:
            alternatives = ([f'My mood is {meaning}.', f'Right now, I am feeling {meaning}.',
                             f'{meaning} describes my mood.']
                            if mood_word(bird.emotion.get('joy', 50)) == meaning else
                            [f'My mood used to be {meaning}.', f'I felt {meaning} before.'])
        return [original] + alternatives
    if row['provenance'] == 'heard':
        via = row['viaName'][:32]
        if kind in ('item', 'place', 'mood'):
            return [original, f'I heard about {meaning} from {via}.',
                    f'{via} brought up {meaning}.']
        return [original]
    if kind == 'meaning':
        return [original, f'In your lesson, "{word}" means "{meaning}".',
                f'You gave "{word}" the meaning "{meaning}".']
    if kind == 'description':
        return [original, f'Your description of "{word}" was "{meaning}".',
                f'In your words, "{word}" was "{meaning}".']
    return [original]

def transfer(source, target, word=None):
    """Copy at most one word's evidence; never restate it as own experience."""
    origin = getattr(source, 'word_memory', None)
    if not origin or source.uid == target.uid:
        return False
    entries = [e for e in origin['entries'] if word is None or e['word'] == word]
    for entry in reversed(entries):
        rows = [r for r in entry['evidence'] if r['hops'] < MAX_HOPS and r['sourceId'] != target.uid]
        # Prefer an explicit lesson or observation over surface examples.
        rows.sort(key=lambda r: (r['kind'] == 'example', -r['tick']))
        for row in rows:
            copied = dict(row, provenance='heard', hops=row['hops'] + 1, viaId=source.uid, viaName=_label(source.name, source.uid))
            if _put(memory_for(target), entry['word'], copied):
                return True
    return False


def status(bird):
    """Pure bounded summary. It never creates/migrates memory or draws RNG."""
    store = getattr(bird, 'word_memory', None)
    entries = store['entries'] if store else []
    counts = {p: sum(any(r['provenance'] == p for r in e['evidence']) for e in entries)
              for p in ('observed', 'player', 'heard')}
    recent = []
    for entry in reversed(entries[-4:]):
        row = entry['evidence'][-1]
        recent.append({'word': entry['word'], **{k: copy.deepcopy(row[k]) for k in
                       ('kind', 'meaning', 'example', 'provenance', 'sourceId', 'sourceName', 'tick', 'viaName')}})
    return {'available': store is not None, 'words': len(entries), 'observedWords': counts['observed'],
            'taughtWords': counts['player'], 'heardWords': counts['heard'],
            'pendingWord': store['pending']['word'] if store and store['pending'] else None, 'recent': recent}
