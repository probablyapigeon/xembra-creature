"""Per-profile research notebook. Only structured answers go into evidence."""
from collections import Counter
from functools import lru_cache
import json
import re
from xembra_explore import valid, nouns, short, ask
from xembra_concepts import singular

SKIP = set("also example part parts thing things name type kind meaning definition word words order species family world subject term person one something form use way time year".split())
TOOLS = ('/wiki','/define','/lesson')

@lru_cache(maxsize=512)
def candidates(text):
    text=re.sub(r"\([^)]*\)", " ", text)

    return list(dict.fromkeys((singular(n) if len(n)>3 else n) for n in nouns(text)
                if n not in SKIP and n.isascii() and len(n)>2))

def compare(topic,items):
    found=[e for e in items if e['source']!='missing']
    if len(found)<2:
        return 'Unresolved. '+('Only one source returned evidence.' if found else 'No usable evidence yet.')
    claims={}
    for item in found:
        for subject,verb,action in re.findall(r"\b([a-z'-]+) (can|cannot|can't) ([a-z'-]+)\b",item['text'].lower()):
            if subject!=topic.lower():
                continue
            key=(subject,action)
            if key in claims and claims[key] != (verb=='can'):
                return f'Conflict about whether {subject} can {action}. Both reports retained.'
            claims[key]=(verb=='can')
    counts={}
    for entry in found:
        for word in candidates(entry['text']):
            if word not in topic.lower().split():
                counts[word]=counts.get(word,0)+1
    overlap=[w for w,n in counts.items() if n>=2]
    if overlap:
        return 'Shared terms: '+', '.join(overlap[:4])+'. Check whether the meanings match.'
    return 'No clear shared terms. These sources may describe different meanings.'

class Notebook:
    def __init__(self,exchange):
        self.x=exchange
        self.db=exchange.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS investigations(
            id INTEGER PRIMARY KEY, topic TEXT UNIQUE COLLATE NOCASE, reason TEXT,
            evidence TEXT DEFAULT '[]', status TEXT DEFAULT 'open',
            comparison TEXT DEFAULT '', followup TEXT DEFAULT '',
            updated TEXT DEFAULT CURRENT_TIMESTAMP)""")
        self.db.execute("CREATE TABLE IF NOT EXISTS research_focus(id INTEGER PRIMARY KEY,topic TEXT)")
        exchange.b.c.mind.research=self

    def enabled(self):
        j=self.x.b.journal
        return self.x.access and (j is None or j.enabled)

    def get(self,topic=None):
        if not topic:
            focus=self.db.execute('SELECT topic FROM research_focus WHERE id=1').fetchone()
            topic=focus[0] if focus else ''
        row=self.db.execute('SELECT topic,reason,evidence,status,comparison,followup,updated FROM investigations WHERE topic=?',(topic,)).fetchone()
        if not row:
            return None
        t,r,e,status,comparison,followup,updated=row
        return dict(topic=t,reason=r,items=json.loads(e),status=status,comparison=comparison,followup=followup,updated=updated)

    def focus(self,topic,reason):
        if not self.enabled() or not valid('/wiki '+topic):
            return
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO investigations(topic,reason) VALUES(?,?)',(topic,reason))
            self.db.execute('INSERT OR REPLACE INTO research_focus VALUES(1,?)',(topic,))
            self.db.execute("""DELETE FROM investigations WHERE topic!=? AND id NOT IN
                (SELECT id FROM investigations ORDER BY id DESC LIMIT 100)""",(topic,))

    def next_request(self):
        g=self.get()
        if not g or g['status']!='open' or not self.enabled():
            return None
        done={r['tool'] for r in g['items']}
        order=('/lesson','/wiki','/define') if g['reason'].startswith('Heard') else TOOLS
        return next((t+' '+g['topic'] for t in order if t not in done),None)

    def path(self,g):
        chain=[]
        while g and g['topic'] not in [x['topic'] for x in chain]:
            chain.insert(0,g)
            if not g['reason'].startswith('Follow-up from '):
                break
            g=self.get(g['reason'][15:])
        return chain

    def interests(self):
        scores=Counter()
        for topic,raw,reason in self.db.execute(
                "SELECT topic,evidence,reason FROM investigations WHERE status!='open' ORDER BY id DESC LIMIT 50"):
            scores[topic.lower()]+=1
            if reason.startswith('Follow-up from '):
                scores[reason[15:].lower()]+=2
            for e in json.loads(raw):
                if e['source']=='local lesson':
                    scores.update(candidates(e['text']))
        return scores

    def context(self,g):
        # Only use terms from references or lessons already supplied by this peer.
        words=[]
        for node in self.path(g):
            words.append(node['topic'].lower())
            for item in node['items']:
                if item['source']!='missing' and item['tool']!='own':
                    words.extend(candidates(item['text']))
        return list(dict.fromkeys(words))[:24]

    def test_link(self,g,parent):
        target=g['topic'].lower()
        terms=set(candidates(parent['topic']))|{singular(parent['topic'].lower())}
        for e in parent['items']:
            if e['source']!='missing':
                terms.update(candidates(e['text']))
        terms.discard(singular(target))
        matches={}
        for item in g['items']:
            if item['source']=='missing':
                continue
            common=terms.intersection(candidates(item['text']))
            if common:
                matches[item['source']]=sorted(common)
        return matches

    def review(self,g):
        chain=self.path(g)
        if len(chain)<2:
            return g['comparison']
        parent=chain[-2]
        matches=self.test_link(g,parent)
        link=parent['topic']+' and '+g['topic']
        if matches:
            src,words=next(iter(matches.items()))
            return f"I linked {link} through {words[0]} in {src}. That is a clue only."
        return f"I couldn't confirm the link between {link}. I'll revisit {chain[0]['topic']}."

    def branch(self,g):
        chain=self.path(g)
        if len(chain)>=3 or (len(chain)>1 and not self.test_link(g,chain[-2])):
            return ''
        topic=singular(g['topic'].lower())
        linked=self.test_link(g,chain[-2]) if len(chain)>1 else {}
        votes=Counter()
        lessons=set()
        for e in g['items']:
            if e['source']=='missing' or re.match(r'(?i)^(see |same as )',e['text']):
                continue
            if linked and e['source'] not in linked:
                continue
            words=set(candidates(e['text']))-{topic}
            votes.update(words)
            if e['source']=='local lesson':
                lessons.update(words)
        pool=[w for w in votes if not self.get(w) and valid('/wiki '+w)]
        if not pool:
            return ''
        prefs=self.interests()
        return max(sorted(pool),key=lambda w:(w in lessons,votes[w],prefs[w],len(w)))

    def seed(self,prior=None):
        if not self.enabled():
            return
        if self.next_request():
            return
        old=self.get()
        options=[]
        if old:
            for parent in reversed(self.path(old)):
                if parent['status']=='open':
                    continue
                count=self.db.execute("SELECT count(*) FROM investigations WHERE reason=?",
                    ('Follow-up from '+parent['topic'],)).fetchone()[0]
                if count<3:
                    child=self.branch(parent)
                    if child:
                        options.append((child,'Follow-up from '+parent['topic']))
                        break
        if prior and prior['source']=='lesson topics':
            own=set(self.x.topics())
            options.extend((t,'Heard from '+self.x.b.other+' and missing from my lessons') for t in prior['text'].split(', ')
                           if t not in own and t!='No taught subjects yet.')
        for word, in self.db.execute("SELECT object FROM facts WHERE verb IN ('kind','can') AND positive=1 ORDER BY rowid DESC LIMIT 32"):
            options.append((word,'A relationship in my lessons needs more context'))
        for topic, in self.db.execute("SELECT word FROM definitions ORDER BY rowid DESC LIMIT 20"):
            options.append((topic,'Compare a taught word with references'))
        if prior and prior['source'] not in ('missing','simulation','lesson topics'):
            options.extend((w,'A term in '+self.x.b.other+"'s reply") for w in candidates(prior['text']))
        if prior:
            options.extend((topic,'No evidence collected for this subject yet') for topic in
                           ('curiosity','memory','learning','language','bird','water'))
        prefs=self.interests()
        options.sort(key=lambda pair:(pair[1].startswith('Follow-up'),pair[1].startswith('Heard'),prefs[pair[0].lower()]),reverse=True)
        for topic,reason in options:
            if valid('/wiki '+topic) and not self.get(topic):
                self.focus(topic,reason)
                break

    def question(self,g):
        if g['reason'].startswith('Follow-up from '):
            return 'Does the evidence connect '+g['topic']+' back to '+g['reason'][15:]+'?'
        return 'How do the sources describe '+g['topic']+', and where do they differ?'

    def goal(self):
        g=self.get()
        if not g:
            return ''
        if g['status']=='open':
            return self.question(g)
        return ('Next question: What is '+g['followup']+'?') if g['followup'] else ''

    def receive(self,prior):
        if not prior or not self.enabled():
            return
        tool,_,topic=prior['q'].partition(' ')
        if tool not in TOOLS or not valid(prior['q']):
            return
        g=self.get(topic)
        if not g or g['status']!='open':
            return
        items=g['items']
        if not items:
            source,own=self.x.read('/lesson '+topic)
            if source=='local lesson':
                items.append(dict(tool='own',via=self.x.b.name,source=source,text=own))
        if any(item['tool']==tool for item in items):
            return
        items.append(dict(tool=tool,via=self.x.b.other,source=prior['source'],text=prior['text']))
        status='open'
        comparison=compare(topic,items) if len(items)>=2 else ''
        follow=''
        if all(any(i['tool']==t for i in items) for t in TOOLS):
            status='reviewed' if not comparison.startswith(('Unresolved','Conflict')) else 'unresolved'
            follow=self.branch(g)
            if len(self.path(g))>1 and not self.test_link(g,self.path(g)[-2]):
                status='unresolved'
        with self.db:
            self.db.execute("""UPDATE investigations SET evidence=?,status=?,comparison=?,followup=?,
                updated=CURRENT_TIMESTAMP WHERE topic=?""",(json.dumps(items),status,comparison,follow,topic))

    def forget(self,word):
        pattern='%'+word+'%'
        with self.db:
            self.db.execute("""DELETE FROM investigations WHERE topic LIKE ? OR evidence LIKE ?
                OR reason LIKE ? OR followup LIKE ?""",(pattern,)*4)
            self.db.execute("DELETE FROM research_focus WHERE topic LIKE ?",(pattern,))

    def retry(self,topic):
        if not self.enabled():
            return 'Turn on /logs and /access before saving research.'
        g=self.get(topic)
        if not g:
            return 'No saved investigation for that topic.'
        kept=[x for x in g['items'] if x['source']!='missing' and x['tool']!='own']
        if len(kept)==3:
            kept=[x for x in kept if x['tool']!='/lesson']
        source,own=self.x.read('/lesson '+g['topic'])
        if source=='local lesson':
            kept.append(dict(tool='own',via=self.x.b.name,source=source,text=own))
        with self.db:
            self.db.execute('''UPDATE investigations SET status='open',evidence=?,comparison='',
                followup='',updated=CURRENT_TIMESTAMP WHERE topic=?''',(json.dumps(kept),g['topic']))
        self.focus(g['topic'],g['reason'])
        return 'Reopened '+g['topic']+'. Next: '+self.next_request()+'. Use /research resume if stopped.'

    def report(self,arg):
        if arg.lower()=='interests':
            return 'Recent research interests (history scores) | '+(', '.join(
                f'{t} {n}' for t,n in self.interests().most_common(8)) or 'No completed research yet.')
        if arg.lower()=='trail':
            arg=''
        if arg.lower()=='history':
            return '\n'.join(f'{t} | {s} | {at} UTC' for t,s,at in self.db.execute(
                'SELECT topic,status,updated FROM investigations ORDER BY updated DESC,id DESC LIMIT 12')) or 'No research yet.'
        g=self.get(arg)
        if not g:
            return 'No saved investigation yet. Start /explore or /explore Pigeon.'
        lines=[self.question(g),g['reason']+' | '+g['status']+' | '+g['updated']+' UTC']
        chain=self.path(g)
        lines.extend(['Trail | '+' -> '.join(x['topic'] for x in chain),'Started because '+chain[0]['reason']])
        if len(chain)>1:
            lines.append('Hypothesis | The two topics share context beyond the lookup term.')
            if g['status']!='open':
                lines.append(self.review(g))
                for src,words in self.test_link(g,chain[-2]).items():
                    lines.append(src+' | '+', '.join(words))
        for child, in self.db.execute("SELECT topic FROM investigations WHERE reason=? AND status!='open'",('Follow-up from '+g['topic'],)):
            sub=self.get(child)
            lines.append('Follow-up | Revisited | '+self.review(sub))
            for leaf, in self.db.execute("SELECT topic FROM investigations WHERE reason=? AND status!='open'",('Follow-up from '+child,)):
                lines.append('Via '+child+' | '+self.review(self.get(leaf)))
        for item in g['items']:
            lines.append(f"{item['tool']} via {item['via']} | {item['source']} | {item['text']}")
        if g['comparison']:
            lines.append(g['comparison'])
        if g['followup'] and self.get(g['followup']):
            lines.append('Follow-up | '+g['followup']+' | '+self.get(g['followup'])['status'])
        elif g['followup']:
            lines.append('Follow-up: What is '+g['followup']+'?')
        if g['status']=='open':
            lines.append('Pending: '+', '.join(t for t in TOOLS if t not in {i['tool'] for i in g['items']}))
        return '\n'.join(lines)
