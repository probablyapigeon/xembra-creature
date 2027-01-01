"""Shared fictional state for one continuous exchange. Never a fact source."""
import json
import re
import time
from difflib import SequenceMatcher

# Place -> connected places, local object, consequence of examining it.
MAP = {
    "garden": (("bridge","orchard","greenhouse"), "lantern", "a moth follows its light"),
    "bridge": (("garden","river","tower"), "rope", "a brass bell rings below us"),
    "river": (("bridge","shore","mill"), "bottle", "a rolled note slides out"),
    "shore": (("river","island","cave"), "shell", "we hear a second tide inside it"),
    "island": (("shore","lighthouse"), "compass", "the needle turns toward home"),
    "lighthouse": (("island","cave"), "mirror", "a beam sweeps across the water"),
    "cave": (("shore","forest","lighthouse"), "crystal", "points of light scatter across the walls"),
    "forest": (("cave","meadow","tower"), "feather", "a nesting bird calls from overhead"),
    "tower": (("forest","bridge","observatory"), "key", "a locked drawer springs open"),
    "observatory": (("tower","meadow"), "telescope", "the moon comes into focus"),
    "meadow": (("forest","orchard","observatory"), "kite", "a gust lifts its tail"),
    "orchard": (("garden","meadow","mill"), "basket", "a little mouse slips out"),
    "mill": (("river","orchard","greenhouse"), "gear", "the waterwheel starts turning"),
    "greenhouse": (("mill","garden"), "seed", "a tiny root curls into the soil"),
}
HINTS = dict(swim='river',swimming='river',water='river',bird='forest',birds='forest',
             flight='meadow',fly='meadow',stars='observatory',moon='observatory',ocean='shore')


def fresh():
    return dict(place='', inventory=[], left={}, visited=[], events=[], forms=[], lines=[],
                choice=[], questions=[], cast={}, members={}, skills={}, turns=0, story=0,
                mode='listening', pause=0, delay=5)


def remember(seq,item,limit):
    seq.append(item)
    del seq[:-limit]


def similar(text,lines):
    norm = ' '.join(re.findall('[a-z]+',text.lower()))
    return bool(norm) and any(SequenceMatcher(None,norm,old).ratio()>.88 for old in lines[-10:])


def report(db):
    row=db.execute("SELECT data,due FROM duet_state JOIN exchange USING(token)").fetchone()
    if not row:
        return 'No active continuous scene. Try /talk Explore the river'
    s=json.loads(row[0])
    wait=max(0,round(row[1]-time.time()))
    timing = f'next turn in about {wait}s' if wait else 'waiting for reply'
    if s.get('research'):
        return (f"Research | turn {s['turns']} | {timing}\n"
                f"Used {s['last_command']} | Asked for {s['next_command']}\n"+'\n'.join(s['events'][-4:]))
    return (f"Dawn + Dusk | turn {s['turns']} | {s.get('speaker_mode','native')} | {s['mode']} | {timing}\n"
            f"Story cast: {', '.join(n.capitalize() for n in s['cast']) or 'Dawn and Dusk'}\n"
            f"Fiction | {s['place'] or 'no location yet'} | carrying: {', '.join(s['inventory']) or 'nothing'}\n"
            +'\n'.join(s['events'][-5:]))


def finish(s,actor,line,curiosity):
    s['turns']+=1
    remember(s['lines'],' '.join(re.findall('[a-z]+',line.lower())),16)
    remember(s['events'],actor+' > '+line[:420],10)
    # A quiet interval after a stretch of activity. Keep the channel open.
    if s['turns']-s['pause']>=10 and (s['mode']=='observe' or s['turns']-s['pause']>=17):
        s['pause']=s['turns']
        s['delay']=max(12,round(25-curiosity/10))
        s['mode']='resting'
    else:
        s['delay']=5


def gap(s,line,local,known,rng,curiosity):
    # These are conversational clues only. Ask the owner for a separate proof.
    for subject,kind in re.findall(r"\b([A-Za-z'-]+) is an? ([a-z'-]+)[.!]",line,re.I):
        s['members'][subject.lower()]=kind.lower()
    for kind,ability in re.findall(r"\b([A-Za-z'-]+) can ([a-z'-]+)[.!]",line,re.I):
        s['skills'][kind.lower()]=ability.lower()
    for mapping in (s['members'],s['skills']):
        while len(mapping)>32:
            mapping.pop(next(iter(mapping)))
    if s['questions'] and rng.random() > .35+curiosity/160:
        return
    for name in reversed(s['members']):
        if name in ('it','he','she','there','that','this','what','you','i'):
            continue
        kind=s['members'][name]
        if name in s['members'].values():
            continue
        visited=set()
        while kind in s['members'] and kind not in visited and kind not in s['skills']:
            visited.add(kind)
            kind=s['members'][kind]
        ability=s['skills'].get(kind)
        if not ability:
            continue
        pair=[name,ability]
        if pair in s['questions'] or pair in known or ('can',ability) in local.infer(name):
            continue
        remember(s['questions'],pair,24)
        s['mode']='investigate'
        return f'Can {name.capitalize()} {ability}?'


def scene(s,line,topic,rng,curiosity):
    def say(form,text):
        remember(s['forms'],form,6)
        s['mode']=form
        s['story']+=1
        return text

    place=s['place']
    if not place:
        hints=re.findall('[a-z]+',(topic+' '+line+' '+' '.join(s['skills'].values())).lower())
        place=next((w for w in hints if w in MAP),None)
        place=place or next((HINTS[w] for w in hints if w in HINTS),None) or rng.choice(list(MAP))
        s['place']=place
        remember(s['visited'],place,12)
        return say('begin',f"Let's imagine we're at the {place}. There's a {MAP[place][1]} here.")
    neighbors,obj,effect=MAP[place]
    recent=s['forms'][-4:]
    routes=sorted(neighbors,key=lambda p:(p in s['visited'][-5:],rng.random()))
    if s['choice']:
        routes=s['choice']
        s['choice']=[]
        selected=routes[0]
        s['place']=selected
        remember(s['visited'],selected,12)
        return say('choose',rng.choice([
            f"I'd take the path to the {selected}. We arrive just as the light changes.",
            f"The {selected} sounds promising. Let's go there together.",
            f"I choose the {selected}. I can still see the {place} behind us."]))
    options=[]
    def add(form,weight,text):
        if form not in recent and not similar(text,s['lines']):
            options.append((form,weight,text))
    for character,skill in s['cast'].items():
        if skill=='swim' and place in ('shore','river','island','bridge'):
            add('character',8,f"In our story, {character.capitalize()} swims past the {place} and sends ripples toward us.")
        elif skill=='fly' and place not in ('cave','greenhouse'):
            add('character',7,f"{character.capitalize()} circles above the {place}. From there, the path to the {routes[0]} is easy to see.")
    if obj not in s['inventory'] and obj not in s['left']:
        add('collect',4,f"I pick up the {obj} at the {place} and tuck it into our bag.")
        add('observe',5,f"When I touch the {obj}, {effect}.")
    if s['inventory']:
        item=rng.choice(s['inventory'])
        home=next(p for p,v in MAP.items() if v[1]==item)
        if home!=place:
            add('recall',3,f"Remember the {item} we found at the {home}? We've carried it all the way to the {place}.")
        add('leave',1,f"I leave the {item} at the {place} for the next travelers.")
    if place in s['left'].values():
        old=next(k for k,v in s['left'].items() if v==place)
        add('revisit',3,f'The {old} is still where we left it at the {place}.')
    add('fork',2+curiosity/25,f"From the {place}, should we head toward the {routes[0]} or the {routes[1]}?")
    target=routes[0]
    landmark=MAP[target][1]
    detail=f"I spot a {landmark} there." if landmark not in s['inventory'] and landmark not in s['left'] else "The path looks familiar."
    add('travel',4,f"We follow the path from the {place} to the {target}. {detail}")
    add('listen',2,f"We stop at the {place} and listen. I can hear footsteps coming from the {routes[0]}.")
    if not options:
        options=[('travel',1,f"Let's leave the {place} and explore the {routes[0]}.")]
    form,_,text=rng.choices(options,weights=[o[1] for o in options])[0]
    if form=='collect':
        s['inventory'].append(obj)
    elif form=='leave':
        s['inventory'].remove(item)
        s['left'][item]=place
    elif form=='fork':
        s['choice']=routes[:2]
    elif form=='travel':
        s['place']=routes[0]
        remember(s['visited'],s['place'],12)
    return say(form,text)
