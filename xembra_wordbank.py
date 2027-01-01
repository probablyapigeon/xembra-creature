"""Bounded local language evidence. Never import transcripts or model answers."""
import re

def clean(text):
    return ' '.join(w[:40] for w in re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", text[:240].lower()))

class WordBank:
    def __init__(self, db):
        self.db = db
        self.capture = True
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS xc_text(id INTEGER PRIMARY KEY, source TEXT, words TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS xc_setting(id INTEGER PRIMARY KEY, enabled INTEGER)')
        self.enabled = bool(next(db.execute('SELECT enabled FROM xc_setting WHERE id=1'), (1,))[0])

    def toggle(self, enabled):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO xc_setting VALUES(1,?)',(int(enabled),))
        self.enabled = enabled

    def save(self, source, text):
        if source == 'conversation':
            if not self.enabled or not self.capture or len(text)>240 or re.search(
                    r'[@\\/:=\d]|password|secret|token|passphrase|api key|https?|\bpin\b', text,re.I):
                return
        words = clean(text)
        if not words:
            return
        limit = {'sample':32,'conversation':48,'generated':16,'dream output':16}[source]
        with self.db:
            self.db.execute('INSERT INTO xc_text(source,words) VALUES(?,?)',(source,words))
            self.db.execute('DELETE FROM xc_text WHERE source=? AND id NOT IN '
                            '(SELECT id FROM xc_text WHERE source=? ORDER BY id DESC LIMIT ?)',
                            (source,source,limit))

    def remove(self, key=None):
        with self.db:
            if key is None:
                self.db.execute('DELETE FROM xc_text')
            elif clean(key):
                self.db.execute("DELETE FROM xc_text WHERE instr(' '||words||' ',?)>0",(' '+clean(key)+' ',))

    def rows(self, history=False):
        for source, words in self.db.execute('SELECT source,words FROM xc_text ORDER BY id'):
            if history or source in ('sample','conversation'):
                yield source,words
        if getattr(self,'peer_words',False):
            for word,meaning,peer in self.db.execute('SELECT word,meaning,peer FROM peer_words'):
                yield 'peer '+peer, clean(f'{word} means {meaning}')
        for word,meaning in self.db.execute('SELECT word,meaning FROM definitions ORDER BY rowid DESC LIMIT 32'):
            yield 'definition', clean(f'{word} means {meaning}')
        from xembra_concepts import sentence
        for fact in self.db.execute('SELECT subject,verb,object,positive FROM facts ORDER BY rowid DESC LIMIT 32'):
            yield 'fact', clean(sentence(fact))

    def inspect(self, arg, usage=False):
        word = clean(arg)
        if not word:
            return 'Try /origin bird or /usage bird.'
        found = {}
        for source, words in self.rows(True):
            if ' '+word+' ' in ' '+words+' ':
                found[source] = words
        if not found:
            return 'No retained XC evidence for '+word+'.'
        if usage:
            return '\n'.join(f'{s}: {v}' for s,v in found.items())
        return word+' appears in '+', '.join(found)+'. Generated lines are excluded from training.'
