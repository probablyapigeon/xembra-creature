"""Two local terminals, one cancellable exchange, no remote command execution."""
import atexit
import json
import xembra_explore as explore
from xembra_social import Social, claim
import os
from pathlib import Path
import re
import sqlite3
import time
import uuid

from xembra_duet import Duet
import xembra_shared_scene as shared

HELP = ('/explore TOPIC | /access Peer tools | /known Notes\n'
        '/duet shared story and recent events | /talk [TOPIC] until /stop | /bridge on or off | 5 seconds between replies\n'
        '/bridge status | /send TEXT (one reply) | /talk 6 TOPIC (1-12 replies)\n'
        '/stop cancels both sides | /bridge mute or /bridge voice | /bridge demo\n'
        'Exchanges wake both sides. Use /peers for saved reports and history.')

def profile():
    side = os.environ.get('XEMBRA_PAIR_SIDE')
    if side not in ('Dawn','Dusk'):
        return None
    root = Path(os.environ['LOCALAPPDATA'])/'XembraUnited'/'Pair'/side
    root.mkdir(parents=True,exist_ok=True)
    import msvcrt
    lock = (root/'active.lock').open('a+b')
    lock.seek(0)
    try:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        raise SystemExit(f'{side} is already running. Close the earlier pair first.')
    atexit.register(lock.close)
    return root

def clean(line):
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in line).split())[:420]

class Bridge:
    def __init__(self,root,conversation,journal,speak):
        self.duet = Duet(self)
        self.name = root.name
        self.other = 'Dusk' if self.name=='Dawn' else 'Dawn'
        self.c, self.journal, self.speak = conversation,journal,speak
        self.voice = False
        self.peer = None
        self.round = None
        self.next_poll = 0
        self.db = sqlite3.connect(root.parent/'bridge.sqlite3',timeout=3)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS research_pause(token TEXT, name TEXT,PRIMARY KEY(token,name));
            CREATE TABLE IF NOT EXISTS attached(token PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS peers(name PRIMARY KEY, seen REAL);
            CREATE TABLE IF NOT EXISTS exchange(id INTEGER PRIMARY KEY, token TEXT, target TEXT,
                line TEXT, left_count INTEGER, due REAL, topic TEXT);
            CREATE TABLE IF NOT EXISTS duet_state(token TEXT PRIMARY KEY,data TEXT);
            CREATE TRIGGER IF NOT EXISTS clear_research_pause AFTER DELETE ON exchange
                BEGIN DELETE FROM research_pause WHERE token=OLD.token; END;
            CREATE TRIGGER IF NOT EXISTS clear_scene AFTER DELETE ON exchange
                BEGIN DELETE FROM duet_state WHERE token=OLD.token; END;
            CREATE TRIGGER IF NOT EXISTS clear_attachment AFTER DELETE ON exchange
                BEGIN DELETE FROM attached WHERE token=OLD.token; END;
        """)
        with self.db:
            self.db.execute('DELETE FROM exchange')
            self.beat()
        self.explore = explore.Exchange(self)
        from xembra_research import Notebook
        self.explore.book = Notebook(self.explore)
        self.c.mind.dynamics.research_sleep = self.research_sleep
        self.social = Social(self)
        self.c.peer_learning = self.social
        self.c.language.bank.peer_words = True
        atexit.register(self.close)

    def research_sleep(self, sleeping):
        if self.db is None:
            return
        with self.db:
            if sleeping:
                self.db.execute("""INSERT OR IGNORE INTO research_pause
                    SELECT token,? FROM exchange JOIN attached USING(token)
                    WHERE left_count<0 AND json_extract(data,'$.kind')='research'""",(self.name,))
            else:
                removed=self.db.execute("DELETE FROM research_pause WHERE name=?",(self.name,))
                if removed.rowcount:
                    self.db.execute('UPDATE exchange SET due=?',(time.time()+1,))

    def beat(self):
        self.db.execute('INSERT OR REPLACE INTO peers VALUES (?,?)',(self.name,time.time()))

    def close(self):
        if self.db is None:
            return
        with self.db:
            self.db.execute('DELETE FROM exchange')
            self.db.execute('DELETE FROM peers WHERE name=?',(self.name,))
        self.db.close()
        self.db = None
        self.reset()

    def reset(self):
        if self.peer:
            self.peer.concepts.db.close()
        self.peer = self.round = None
        self.duet.start(None)
        self.explore.job = self.explore.comment = None

    def online(self):
        return bool(self.db.execute('SELECT 1 FROM peers WHERE name=? AND seen>?',
                                    (self.other,time.time()-180)).fetchone())

    def activity(self):
        d = self.c.mind.dynamics
        asleep = d.sleeping
        d.wake()
        self.idle_due = time.monotonic() + d.clock.interval
        if asleep:
            self.c.mind.save()

    def command(self,text):
        cmd,_,arg = text.strip().partition(' ')
        cmd = cmd.lower()
        arg = clean(arg)
        if cmd=='/research':
            if arg.lower().partition(' ')[0]=='retry':
                return self.explore.book.retry(arg.partition(' ')[2])
            if arg.lower()=='resume':
                return self.command('/explore')
            return self.explore.book.report(arg)
        if cmd=='/known':
            return self.explore.notes(arg)
        if cmd=='/access':
            if arg.lower() in ('on','off'):
                self.explore.access = arg.lower()=='on'
                if not self.explore.access:
                    self.command('/stop')
            return 'Peer tools '+('on' if self.explore.access else 'off')+' this session. '+explore.HELP
        if cmd=='/talk' and arg.partition(' ')[0].lower()=='open':
            cmd,arg='/explore',arg.partition(' ')[2]
        if cmd=='/duet':
            paused=[name for name, in self.db.execute('SELECT name FROM research_pause')]
            return ('Research paused until /wake in '+', '.join(paused)+'\n' if paused else '')+shared.report(self.db)
        if cmd not in ('/bridge','/send','/talk','/stop','/share','/peer','/explore'):
            return None
        if cmd == '/bridge':
            if arg.lower() in ('on','off'):
                return self.command('/talk' if arg.lower()=='on' else '/stop')
            if arg.lower() in ('voice','mute'):
                self.voice = arg.lower()=='voice'
            if arg.lower()=='demo':
                return self.command('/talk 6 How are you feeling?')
            status = 'connected' if self.online() else 'waiting'
            busy = self.db.execute('SELECT left_count FROM exchange').fetchone()
            mode = 'continuous until /stop' if busy and busy[0]<0 else f'{busy[0] if busy else 0} replies left'
            return (f'{self.name} to {self.other} | {status} | {mode}'
                    f' | voice {"on" if self.voice else "off"}\n'+HELP)
        if cmd=='/stop':
            with self.db:
                self.db.execute('DELETE FROM exchange')
            self.reset()
            return 'Exchange stopped in both windows.'
        if not self.online():
            return f'Waiting for {self.other}. Try /bridge status.'
        transfer = None
        if cmd in ('/peer','/explore'):
            if not self.explore.access:
                return 'Peer tools are off. Use /access on.'
            q=arg if arg.startswith('/') else ('/wiki '+arg if arg else '/knowledge')
            if cmd=='/explore' and not arg:
                q=self.explore.book.next_request() or q
            if not explore.valid(q):
                return explore.HELP
            transfer={'kind':'research','request':q}
            if cmd=='/explore' and q.startswith('/define ') and self.explore.book.enabled():
                saved=self.explore.book.get(q.partition(' ')[2])
                if saved:
                    transfer['context']=self.explore.book.context(saved)
            arg=explore.ask(q)
        if cmd == '/share':
            transfer = self.social.share(arg.lower())
            if not transfer:
                return 'Use /share WORD with a short, directly taught definition.'
            arg = transfer['word']+' means '+transfer['meaning']
        count = -1 if cmd=='/explore' else 1
        if cmd=='/talk':
            n,_,rest = arg.partition(' ')
            if re.fullmatch(r'[+-]?\d+',n):
                if not re.fullmatch(r'[1-9]|1[0-2]',n):
                    return 'Use /talk TOPIC for continuous chat or choose 1 to 12 replies.'
                count,arg = int(n),rest
            else:
                count = -1
                if n.lower() in ('forever','continuous','on'):
                    arg = rest
                arg = arg or 'What have you been learning lately?'
        if not arg or arg.startswith('/'):
            return 'Send plain text, e.g. /send Hello there!'
        token = uuid.uuid4().hex
        with self.db:
            row = self.db.execute('INSERT OR IGNORE INTO exchange VALUES(1,?,?,?,?,?,?)',
                (token,self.other,arg,count,time.time()+.3,arg))
            if row.rowcount and count<0:
                self.db.execute('INSERT INTO duet_state VALUES(?,?)',(token,json.dumps(shared.fresh())))
            if row.rowcount and transfer:
                self.db.execute('INSERT INTO attached VALUES(?,?)',(token,json.dumps(transfer)))
        if not row.rowcount:
            return 'Already talking. Use /stop first.'
        if cmd=='/explore' and q.partition(' ')[2]:
            selected=q.partition(' ')[2]
            if self.explore.book.next_request()!=q:
                self.explore.book.focus(selected,'Opening research topic')
        self.activity()
        self.reset()
        mode = 'continuous, use /stop' if count<0 else f'{count} replies'
        return f'You to {self.other} > {arg} ({mode})'

    def answer(self,token,line,remaining,topic):
        if self.round != token:
            self.reset()
            from xembra_language import Conversation
            self.peer = Conversation(':memory:')
            self.round = token
            # Copy this side's lessons only. Peer statements cannot alter its real DB.
            dst = self.peer.concepts.db
            with dst:
                for table,slots in [('definitions','?,?'),('facts','?,?,?,?')]:
                    dst.executemany(f'INSERT OR REPLACE INTO {table} VALUES({slots})',
                        self.c.concepts.db.execute(f'SELECT * FROM {table}'))
            self.peer.mind.e.update({k:self.c.mind.e[k] for k in ('mood','curiosity')})
        peer = self.peer
        peer.enabled = self.c.enabled
        peer.language.bank.capture = False
        if line.startswith('/') or not line:
            return None
        if peer.enabled:
            line = (f'You are Xembra {self.name} talking with Xembra {self.other}. '
                    f'Topic: {topic}. Reply briefly to your peer: {line}')
        elif '?' in line:
            line = line.split('?')[0].rsplit('. ',1)[-1].strip()+'?'
        result = peer.reply(line,{},peer.mind.mood,None)
        if not peer.enabled:
            if 'understand the question' in result or peer.mind.feedback.turn.route == 'fallback':
                result = f'I picked up the word {peer.mind.learning.recent_word or "hello"}.'
            if remaining>1 and '?' not in result:
                result = self.duet.native(line,topic)
        result = clean(result)
        return result if result and not result.startswith('/') else None

    def show(self,line):
        self.journal.emit('\n'+line)
        print('You: '+getattr(self,'draft',''),end='',flush=True)

    def poll(self):
        now = time.time()
        if now < self.next_poll:
            return
        if now >= getattr(self,'next_beat',0):
            with self.db:
                self.beat()
            self.next_beat = now+5
        self.next_poll = now+.25
        row = self.db.execute('SELECT token,line,left_count,due,topic FROM exchange WHERE target=?',
                              (self.name,)).fetchone()
        if not row and self.duet.job is not None:
            self.duet.start(None)
        if not row or now<row[3]:
            return
        token,line,left,due,topic = row
        if self.db.execute('SELECT 1 FROM research_pause WHERE token=?',(token,)).fetchone():
            return
        result = None
        incoming = outgoing = None
        received = False
        try:
            if now-due>180:
                reason = 'Message expired. Start another exchange.'
            elif not self.online():
                reason = self.other + ' is offline. Reopen the other window.'
            else:
                item = self.db.execute('SELECT data FROM attached WHERE token=?',(token,)).fetchone()
                incoming = json.loads(item[0]) if item else None
                received = True
                reason = 'Exchange complete'
                if left:
                    self.activity()
                    self.duet.start(token)
                    if left<0:
                        saved=self.db.execute('SELECT data FROM duet_state WHERE token=?',(token,)).fetchone()
                        if not saved:
                            return
                        self.duet.scene=json.loads(saved[0])
                        self.duet.scene['speaker_mode']='native'
                    outgoing = self.social.proof(line)
                    if incoming and incoming['kind']=='research':
                        result,outgoing=self.explore.step(token,incoming,left<0,self.duet.scene)
                        if result is None:
                            return
                        result=clean(result)
                        if not outgoing:
                            left=1
                    elif incoming and incoming['kind']=='word':
                        result = f"I'll keep {incoming['word']} as a word from {self.other}."
                    elif outgoing:
                        self.duet.scene['mode']='proof'
                        result = ('Yes, ' if outgoing['pos'] else 'No, ') + claim(
                            outgoing['subject'],outgoing['action'],outgoing['pos']) + '.'
                    else:
                        if left<0:
                            if self.c.enabled:
                                try:
                                    self.duet.scene['mode']='model'
                                    result = self.duet.model(line,topic)
                                except Exception as exc:
                                    self.show('Local Qwen unavailable ('+type(exc).__name__+'). Using native dialogue.')
                                    result = self.duet.native(line,topic)
                                if result is None:
                                    return
                            else:
                                self.duet.job = None
                                result = self.duet.native(line,topic)
                            result = clean(result)
                        else:
                            result = self.answer(token,line,left,topic)
                    reason = 'No usable reply. Try another opening line.'
        except Exception as exc:
            reason = 'Bridge error: '+type(exc).__name__+' '+clean(str(exc))
        delay = 1.5
        if left<0 and result:
            shared.finish(self.duet.scene,self.name,result,self.c.mind.e['curiosity'])
            delay=self.duet.scene['delay']
        with self.db:
            if result:
                change = self.db.execute('UPDATE exchange SET target=?,line=?,left_count=?,due=? '
                    'WHERE token=? AND target=?',(self.other,result,(-1 if left<0 else left-1),time.time()+(120 if self.voice else delay),token,self.name))
            else:
                change = self.db.execute('DELETE FROM exchange WHERE token=? AND target=?',(token,self.name))
            if change.rowcount and result:
                if left<0:
                    self.db.execute('UPDATE duet_state SET data=? WHERE token=?',
                                    (json.dumps(self.duet.scene),token))
                self.db.execute('DELETE FROM attached WHERE token=?',(token,))
                if outgoing:
                    self.db.execute('INSERT INTO attached VALUES(?,?)',(token,json.dumps(outgoing)))
        if not change.rowcount:
            return
        if left<0 and result:
            self.duet.remember(line,result)
        if received:
            self.explore.remember(incoming)
        note = self.social.record(line,result,incoming) if received else ''
        if delay>5:
            note+=f'\n[Quiet for {delay}s. Conversation resumes automatically.]'
        self.show(f'{self.other} > {line}' + (f'\n{self.name} > {result}' if result else f'\n[{reason}]')+note)
        if result and self.voice:
            try:
                self.speak(result,self.c.mind.mood)
            finally:
                with self.db:
                    self.db.execute('UPDATE exchange SET due=? WHERE token=? AND target=?',
                        (time.time()+max(0.5,delay-5),token,self.other))
        if not result:
            self.reset()

    def read(self):
        """Poll on the main thread and redraw partial input after a peer speaks."""
        import msvcrt
        self.draft = ''
        print('\nYou: ',end='',flush=True)
        d = self.c.mind.dynamics
        clock = d.clock
        self.idle_due = time.monotonic() + (clock.dream_interval if d.sleeping else clock.interval)
        while True:
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                self.typing_until = time.monotonic()+3
                if key in ('\0','\xe0'):
                    msvcrt.getwch()
                elif key in ('\r','\n'):
                    print()
                    return self.draft
                elif key == '\b' and self.draft:
                    self.draft = self.draft[:-1]
                    print('\b \b',end='',flush=True)
                elif key.isprintable():
                    self.draft += key
                    print(key,end='',flush=True)
                continue
            try:
                if not self.draft or time.monotonic()>=self.typing_until:
                    self.poll()
                elif time.time()>=getattr(self,'next_beat',0):
                    with self.db:
                        self.beat()
                    self.next_beat=time.time()+5
            except sqlite3.Error as exc:
                self.next_poll = time.time()+5
                self.show('Bridge busy: '+str(exc))
            if d.auto and time.monotonic()>=self.idle_due:
                self.journal.save('[Idle] '+clock.step())
                self.idle_due = time.monotonic() + (clock.dream_interval if d.sleeping else clock.interval)
            time.sleep(.04)
