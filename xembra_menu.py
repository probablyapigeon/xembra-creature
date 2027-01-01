"""Read-only terminal directory. Never execute a suggested command."""
import difflib
import shutil
import textwrap

GROUPS = {
"Chat & controls": """
/chat on|off    Enable local Qwen or return to native replies.
/logs    Show the Secret Xembra Reports file path.
/logs on|off    Toggle transcripts. Off also pauses XC chat and generated-line capture.
/abilities    See what Xembra can do.
/systems    List extended systems. Alias /modules.
/engines    List governors and tools.
/bridge    Pair status and help. Launch Start Xembra Pair.cmd.
/bridge demo    Start a six-reply exchange.
/bridge voice|mute    Speak or silence local peer replies.
/send TEXT    Send one line and receive one reply.
/duet    Inspect shared scene, inventory, recent events and pauses.
/talk [TOPIC]    Chat continuously until /stop. Also /bridge on.
/talk N TOPIC    Exchange 1 to 12 replies.
/stop    Cancel the current exchange in both windows.
bye    Save and exit. Also quit or goodbye.
""",
"Memory & teaching": """
/words    List taught word definitions.
/memory    List learned facts and relationships.
/links    Show up to 20 action lessons.
/similar TEXT    Find the closest lesson by meaning.
/feelings    Show learned emotional associations.
/conflicts [NAME]    Check opposing rules and exceptions.
/recall    Recall a fragment from this session.
/journal    Summarize simulated memories. For chat logs use /logs.
/forget NAME    Remove direct lessons and reset session language learning.
""",
"Mind & emotions": """
/mind    Mood, curiosity, coherence and drift. Alias /brain.
/emotion    Simulated mood and recent cues.
/identity    Inspect personality traits. Alias /personality.
/self    Hear a self-description.
/bond    Inspect simulated trust and closeness.
/goals    Show active goals.
/growth    Energy and development. Alias /energy.
/changes    Compare saved measurements over time.
/interests    See recently noticed longer words.
""",
"Thoughts & reflection": """
/thinking    Select the latest thought for follow-ups.
/thought    Show reflection status and the latest thought.
/thoughts    Browse up to 10 session reflections.
/whythisthought    See how the selected thought was generated.
/introspect    Evaluate the selected wording.
/reflect    Run one new reflection cycle.
/reflect deeper    Review the selected thought, up to two levels.
/uncertainty    Check unresolved questions and evidence.
/metacognition    Show reflection shortcuts.
/review    Check the last conversational reply.
""",
"Sleep & dreams": """
/auto on|off    Enable or pause automatic reflection.
/idle    Show automatic cycles and status. Alias /auto.
/sleep    Enter sleep and start a dream.
/wake    Return to waking mode.
/dream    Check current dream state.
/lastdream    Read the last saved dream.
/dreams    Browse recent dreams.
/dreamwhy    Trace dream memories and motifs.
/dreamstory    Narrate the saved dream.
/dreamphysics    Inspect dream measurements and growth.
""",
"Language & wordplay": """
/language    See the latest language match and correction options.
/sample TEXT    Save a local wordplay sample.
/usage WORD    Show retained examples by source.
/compose [TEXT]    Recombine words using learned associations.
/xc [TEXT]    Generate wordplay with the XC language engine.
/origin WORD    Show retained sources of a word.
/xc stats    Count active words and retained sources.
/xc on|off    Save or pause automatic vocabulary learning from chats.
/xc dream    Remix the latest dream without teaching it as fact.
/xc clear    See how to erase saved XC examples.
/xc reflect    Reflect on a copy of XC language state.
/correct LABEL    Adjust the last eligible match for this session. Labels are mood, thought, purpose, metaphor.
/language-reset    Reset session corrections only.
/vocabulary    Generate a line from recent vocabulary.
/parse TEXT    Inspect sentence structure in native mode.
""",
"Offline Wikipedia": """
/wiki    Show offline library help.
/wiki TOPIC    Open an article, e.g. /wiki Pigeon.
/wiki find WORDS    Search article titles.
/wiki more    Continue reading.
/wiki ask QUESTION    Find a relevant excerpt.
/wiki learn    Explain extracted facts.
/wiki links    Compare an article with lessons.
/wiki evidence    Show supporting excerpts.
/wiki source    Show the citation.
/wiki clear    Close the active article.
""",
"Reading & math": """
/paste    Start a passage in native mode. Finish with /end.
/end    Finish only while pasting, on its own line.
/summary    Summarize current reading notes.
/clear notes    Discard session reading notes.
/math    Show calculator help. Also /math help.
/math EXPR    Calculate an expression, e.g. /math 2^8.
/steps    Explain the last calculation.
""",
"World, stories & diagnostics": """
/world    Describe the simulated surroundings.
/scene    Generate scene details.
/story    Narrate a story or sleeping scene.
/style [MODE]    View or set story style. Choose neutral, soft, warm, curious, surreal, alien or dreamlike.
/flow    See how the last reply was routed.
/focus    Show a current topic or open question.
/salience    Show the selected focus word.
/timeline    Inspect recent turns.
/kernel    Show kernel readings.
/simulate    Advance a separate simulation one step.
/veridis    Preview Veridis Quo or inspect sleeping physics.
""",
"Menu & examples": """
/    Open this directory. Also /help, /menu, /options or /?.
/1 to /11    Open a numbered section, e.g. /5 for dreams.
/all    Print all sections for scrolling. Also /help all.
/find WORD    Search names and descriptions. Also /help WORD.
Teach    Try "flooflet means a tiny purple bird" then "Mochi is a flooflet".
Reason    Try "A bird can fly", "Can Mochi fly?" and "Why?"
Explore    Try "What do you think about how you feel?"
""",
"Peer learning (Dawn & Dusk)": """
/research [TOPIC]    Inspect evidence, gaps and follow-up questions.
/research trail    Show the original question and evidence links.
/research interests    Rank topics from this profile’s recent research.
/research history    Browse saved investigations.
/research retry TOPIC    Reopen missing sources or recheck a peer lesson.
/research resume    Restart exploration from the current question.
/explore [TOPIC]    Take turns researching and getting acquainted. Alias /talk open.
/peer /COMMAND    Ask for an approved lookup, e.g. /peer /wiki Pigeon.
/access on|off    Show or change peer tool access for this session. Off stops the exchange.
/known [WORD]    Search saved answers from your peer.
/peers    Social learning help. Alias /social.
/peers history    Show six recent peer encounters.
/peers reports    See recent attributed claims.
/peers conflicts    Compare reports with local lessons.
/trust    Count agreements, disagreements and unknowns.
/sources WORD    Show vocabulary sources and reported ability proofs.
/share WORD    Send a directly taught definition to the other profile.
/inquiry on|off    Ask your peer about unknown abilities automatically.
""",
}
PAGES = {title: [line.split("    ",1) for line in block.strip().splitlines()]
         for title,block in GROUPS.items()}
ALIASES = {'/modules','/brain','/personality','/energy','/auto'}
KNOWN = ALIASES | {name.split()[0] for rows in PAGES.values() for name,_ in rows}
MENU = {'/', '/help','/menu','/options','/?'}

def status(chat,auto,logs,sleeping):
    return '  |  '.join(['Asleep' if sleeping else 'Awake',
        'Qwen '+('on' if chat else 'off'), 'Auto '+('on' if auto else 'off'),
        'Text logs '+('on' if logs else 'off')])

def display(text, state='', width=None):
    q = ' '.join(text.casefold().split())
    if not q.startswith('/'):
        return None
    cmd,_,term = q.partition(' ')
    width = max(24,min(88,width or shutil.get_terminal_size().columns-2))
    lines = []
    def add(s, hang=''):
        lines.extend(textwrap.wrap(s,width,subsequent_indent=hang) or [''])
    if cmd in MENU and not term:
        add('XEMBRA  /  COMMANDS')
        if state:
            add(state)
        for i,title in enumerate(PAGES,1):
            add(f'  /{i:<3} {title}')
        add('')
        add('/all  Full list     /find WORD  Search')
        add('Try /find mood or /5. Type / to return.')
        return '\n'.join(lines)
    if cmd not in MENU | {'/all','/find'}:
        if cmd[1:].isdigit() and len(cmd)<=3:
            term = cmd[1:]
        elif not term and cmd in {'/chat','/forget','/parse','/similar','/end'}:
            return display('/find '+cmd,width=width)
        elif cmd in KNOWN:
            return None
        else:
            guess = difflib.get_close_matches(cmd,sorted(KNOWN | MENU | {'/find','/all'}),1,.65)
            return ('Did you mean '+guess[0]+'? ' if guess else 'Unknown command. ')+'Type / for the menu.'
    if cmd == '/all':
        term = 'all'
    if not term:
        return 'Try /find dream or /find memory. Type / for the menu.'
    for i,(title,rows) in enumerate(PAGES.items(),1):
        if term.lstrip('/').isdigit() and term.lstrip('/') != str(i):
            continue
        if term not in ('all',str(i),'/'+str(i)) and term not in title.lower():
            rows = [(name,desc) for name,desc in rows if term in (name+' '+desc).lower()]
        if not rows:
            continue
        if lines:
            add('')
        add(f'/{i}  {title.upper()}')
        col = min(21,max(len(name) for name,_ in rows)+2)
        for name,desc in rows:
            if width-col<32 or len(name)>=col:
                add(name)
                add('   '+desc,'   ')
            else:
                add(name.ljust(col)+desc,' '*col)
    if not lines:
        return 'No matching commands. Try /find mood or /all.'
    add('')
    add('/ Menu    /all Full list    /find WORD Search')
    return '\n'.join(lines)
