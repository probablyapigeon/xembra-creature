"""Pair-only evidence and episodic history. Never promote speech to direct lessons."""
import json
import re
from xembra_concepts import sentence, opposing_rules

CAN = re.compile(r"can ([a-z][a-z'-]{0,39}) ([a-z][a-z'-]{0,39})[?.!]*",re.I)
WORD = re.compile(r"[a-z][a-z'-]{0,39}",re.I)
HELP = ("/peers history | /peers reports | /peers conflicts | /trust\n"
        "/inquiry on|off (session) | /share WORD | /sources WORD\n"
        "Ask Can Mochi fly? then How do you know? Use /send to request a fresh report.")

def claim(name,verb,pos):
    return sentence((name,'can',verb,pos))

def key(text):
    m = CAN.fullmatch(text.strip())
    if m and m[1].lower() not in 'you i we they he she it my a the someone anyone'.split():
        return tuple(x.lower() for x in m.groups())

class Social:
    def __init__(self, bridge):
        self.b = bridge
        self.other = bridge.other
        self.db = bridge.c.concepts.db
        self.auto = True
        self.last = None
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS encounters(
                id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, peer TEXT,
                incoming TEXT, outgoing TEXT);
            CREATE TABLE IF NOT EXISTS peer_reports(
                id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, peer TEXT,
                subject TEXT, action TEXT, positive INTEGER, evidence TEXT);
            CREATE TABLE IF NOT EXISTS peer_words(
                word TEXT PRIMARY KEY, meaning TEXT, peer TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

    def local(self,k):
        c = self.b.c.concepts
        c.refresh({})
        return c.infer(k[0]).get(('can',k[1]))

    def proof(self,line):
        k = key(line)
        if k:
            found = self.local(k)
            if found:
                pos,path = found
                if len(path)<=12 and all(len(f[0])+len(f[2])<=160 for f in path):
                    return dict(kind='proof', subject=k[0], action=k[1], pos=int(pos), path=path)

    def share(self,word):
        row = self.db.execute('SELECT meaning FROM definitions WHERE word=?',(word,)).fetchone()
        if row and WORD.fullmatch(word) and len(row[0])<=200:
            return dict(kind='word',word=word,meaning=row[0])

    def record(self,line,result,data):
        note = ''
        with self.db:
            if self.b.journal is None or self.b.journal.enabled:
                self.db.execute('INSERT INTO encounters(peer,incoming,outgoing) VALUES(?,?,?)',
                                (self.other,line,result))
                self.db.execute('DELETE FROM encounters WHERE id NOT IN (SELECT id FROM encounters ORDER BY id DESC LIMIT 80)')
            if data and data['kind']=='proof':
                k = data['subject'],data['action']
                self.db.execute('INSERT INTO peer_reports(peer,subject,action,positive,evidence) VALUES(?,?,?,?,?)',
                    (self.other,*k,data['pos'],json.dumps(data['path'])))
                self.db.execute('DELETE FROM peer_reports WHERE id NOT IN (SELECT id FROM peer_reports ORDER BY id DESC LIMIT 200)')
                self.last = k
                note = '\n[Peer report saved. '+self.describe(k)+']'
                if self.b.c.mind.feedback.pending == (k[0],'can',k[1]):
                    self.b.c.mind.feedback.pending = None
            elif data and data['kind']=='word':
                self.db.execute('INSERT OR REPLACE INTO peer_words(word,meaning,peer) VALUES(?,?,?)',
                                (data['word'],data['meaning'],self.other))
                self.db.execute('DELETE FROM peer_words WHERE rowid NOT IN (SELECT rowid FROM peer_words ORDER BY rowid DESC LIMIT 32)')
                note = '\n[Peer vocabulary saved separately. Try /origin '+data['word']+']'
        return note

    def latest(self):
        return list(self.db.execute("""SELECT subject,action,positive FROM peer_reports
            WHERE id IN (SELECT max(id) FROM peer_reports GROUP BY peer,subject,action)
            ORDER BY id DESC"""))

    def describe(self,k,why=False):
        rows = self.db.execute("""SELECT positive,evidence,at FROM peer_reports
            WHERE subject=? AND action=? ORDER BY id DESC""",k).fetchall()
        if not rows:
            return None
        pos,path,when = rows[0]
        local = self.local(k)
        text = f'{self.other} reported that {claim(*k,pos)}.'
        if local:
            text += (' My own lessons agree.' if pos==local[0] else
                     ' My own lessons disagree. I use my local answer: '+claim(*k,local[0])+'.')
        elif ('can',k[1]) in opposing_rules(self.b.c.concepts.graph,k[0]):
            text += ' My local rules conflict, so I am unsure.'
        else:
            text += ' I have no independent confirmation.'
        if any(r[0]!=pos for r in rows):
            text += ' Earlier peer reports differ.'
        if why:
            text += f' {when} UTC. {self.other} used: '+' -> '.join(
                sentence(f,i>0) for i,f in enumerate(json.loads(path)))+'.'
        return text

    def trust(self,conflicts=False):
        c = self.b.c.concepts
        c.refresh({})
        agree = 0
        issues = []
        reports = self.latest()
        for s,v,pos in reports:
            found = c.infer(s).get(('can',v))
            if found:
                if found[0]==pos:
                    agree += 1
                else:
                    issues.append(f'{self.other}: {claim(s,v,pos)}. Local: {claim(s,v,found[0])}.')
        if conflicts:
            return '\n'.join(issues[:10]) or 'No opposing local conclusions among the latest reports.'
        n = self.db.execute('SELECT count(*) FROM encounters').fetchone()[0]
        return (f'{self.other} | {n} retained encounters | distinct latest reports: {len(reports)} | '
                f'{agree} agree with local lessons, {len(issues)} disagree, '
                f'{len(reports)-agree-len(issues)} unchecked. Agreement measures consistency, not truth.')

    def forget(self,word):
        self.last=None
        self.b.explore.book.forget(word)
        with self.db:
            term = '%'+word+'%'
            self.db.execute('DELETE FROM peer_notes WHERE request LIKE ? OR detail LIKE ?',(term,term))
            self.db.execute('DELETE FROM peer_reports WHERE subject=? OR action=? OR evidence LIKE ?',(word,word,term))
            self.db.execute('DELETE FROM peer_words WHERE word=? OR meaning LIKE ?',(word,term))
            self.db.execute('DELETE FROM encounters WHERE incoming LIKE ? OR outgoing LIKE ?',(term,term))

    def command(self,text):
        q=text.strip().lower().rstrip('?.!')
        if q in ('what do you know about '+self.other.lower(),'what have you learned about '+self.other.lower()):
            return self.b.explore.portrait()
        if q in ('/peers','/social'):
            return HELP
        if q in ('/trust', 'do you trust '+self.other.lower()):
            return self.trust()
        if q=='/peers conflicts':
            return self.trust(True)
        if q=='/peers history':
            return '\n'.join(f'{at} UTC | {self.other}: {line}'+(' | Me: '+out if out else '')
                for at,line,out in self.db.execute('SELECT at,incoming,outgoing FROM encounters ORDER BY id DESC LIMIT 6')) or 'No retained encounters.'
        if q=='/peers reports':
            return '\n'.join(f'{at} UTC | {self.other}: {claim(s,v,p)}' for at,s,v,p in
                self.db.execute('SELECT at,subject,action,positive FROM peer_reports ORDER BY id DESC LIMIT 10')) or 'No reports yet.'
        if q.startswith('/sources '):
            word=q[9:].strip()
            rows=[self.b.c.language.bank.inspect(word)]
            if not WORD.fullmatch(word):
                return 'Try /sources Mochi.'
            c = self.b.c
            c.concepts.refresh({})
            for (verb,obj),(pos,path) in list(c.concepts.infer(word).items())[:10]:
                basis = 'Direct lesson' if len(path)==1 else 'Local inference'
                rows.append(basis+' | '+sentence((word,verb,obj,pos)))
            pattern = re.compile(r'\b'+re.escape(word)+r'\b',re.I)
            if any(pattern.search(d) for d in c.mind.dynamics.dreams):
                rows.append('Dream imagery | Mentioned in a saved dream, not factual evidence.')
            if any(pattern.search(part) for part in c.mind.wiki.parts):
                rows.append('Wikipedia mention | '+c.mind.wiki.source+' | See /wiki evidence.')
            for s,v,pos in self.latest():
                if s==word:
                    rows.append(self.describe((s,v),True))
            return '\n'.join(rows)
        if q in ('/inquiry','/inquiry on','/inquiry off'):
            if q!='/inquiry':
                self.auto=q.endswith(' on')
            return 'Automatic peer questions '+('on' if self.auto else 'off')+' for this session.'
        if q.startswith('/forget ') and q[8:].strip():
            self.forget(q[8:].strip())
        if self.last and q in ('why','how do you know','who told you','why is that'):
            return self.describe(self.last,True)
        if q.startswith('/'):
            return None
        self.last=None
        k=key(q)
        if k:
            reply=self.describe(k)
            if reply:
                self.last=k
                return reply
            if not self.local(k) and self.auto and self.b.online() and not self.b.c.mind.dynamics.sleeping:
                sent=self.b.command(f'/send Can {k[0].capitalize()} {k[1]}?')
                return f'I don’t know whether {claim(*k,True)}. '+sent.replace('You to',self.b.name+' to')
        m=re.fullmatch(r'what does ([a-z-]+) mean',q)
        if m:
            row=self.db.execute('SELECT meaning FROM peer_words WHERE word=?',m.groups()).fetchone()
            if row:
                local=self.db.execute('SELECT meaning FROM definitions WHERE word=?',m.groups()).fetchone()
                return f'{self.other} uses {m[1]} to mean {row[0]}.'+(' My own definition is '+local[0]+'.' if local else '')
