"""Small explicit game glossary, not a universal dictionary or comprehension.

Shared immutable knowledge is separate from each bird's memories and player
lessons. Catalog entries use actual authored game descriptions, not identifiers
mined from source code. No corpus, network or third-party package is required.
"""
import re

# Aliases have the same intended game sense. Inflections are explicit rather
# than guessed by stripping arbitrary suffixes from names or unknown words.
_ROWS = '''
bird birds|an animal with feathers, wings and a beak
lonk lonks|one of the simulated creatures living in this game
beak beaks|a bird's hard mouth used for picking things up and eating
feather feathers plumage|the light covering on a bird's body
wing wings|a body part a bird can use to fly or flap
tail tails|the rear part of an animal's body
foot feet|a body part used to stand and walk
egg eggs|a shell-covered structure from which a young bird can hatch
nest nests|a sheltered structure a bird uses for resting or raising young
friend friends friendship|a relationship of liking, trust and companionship
family families|a group connected by kinship or close care
partner partners|someone who takes part in an activity with another
mother mom momma|a parent or a familiar name for someone who cares for you
baby babies offspring|a young creature or a parent's child
parent parents|a creature from which a younger creature comes
name names named|a label used to identify someone or something
forest forests|an area with many trees
tree trees|a large plant with a trunk and branches
branch branches|a part of a tree growing out from its trunk
leaf leaves|a flat plant part that usually gathers light
bush bushes|a woody plant usually smaller and more branched than a tree
grass grasses|plants with narrow leaves that often cover the ground
moss|a small low-growing plant that often forms soft green patches
plant plants|a living organism such as a tree, moss or grass
flower flowers|a plant structure that can produce seeds
seed seeds|a small plant structure from which a new plant can grow
berry berries|a small fleshy fruit
fruit fruits apple apples|the seed-bearing part of a flowering plant, often edible
mushroom mushrooms|a fungus with a visible fruiting body, often shaped like a cap
root roots|the part of a plant that anchors it and takes up water
garden gardens|a place where plants are tended
meadow meadows|an open grassy area
clearing clearings|an open space among trees
rock rocks stone stones|a solid piece of mineral material
pebble pebbles|a small rounded stone
stick sticks twig twigs|a small piece of wood from a tree or bush
wood|the firm material forming much of a tree or branch
soil dirt|the loose material in which many plants grow
dust|very small dry particles
bone bones tooth teeth|hard structures that support an animal or help it bite
water|the liquid that plants and animals need to live
rain|water falling in drops from clouds
cloud clouds|a visible collection of tiny water drops or ice in the sky
sky|the space overhead as seen from the ground
sun|the star that lights Earth's daytime sky
moon|the natural satellite seen orbiting Earth
star stars|a distant object that produces light; a sparkle shape in some game stories
light|illumination that lets things be seen
shadow shadows|a darker area where light is blocked
night|the part of a day when a place faces away from the sun
day|a period of daylight, or a full daily cycle
world worlds|the environment in which the game's creatures and events exist
place places spot spots|a location
home|a place associated with living, belonging or returning
territory territories|a named place a Lonk can visit in this game
room|space, or a part of a building
door doors|a movable barrier or opening used to enter a place
pocket pockets|a small pouch in clothing used to carry things
blanket blankets|a covering used for warmth or comfort
pit pits|a hole or hollow in the ground
object objects thing things|something that can be noticed or referred to
item items|an object the game allows a Lonk to find or carry
inventory|the collection of objects a creature is carrying in this game
treasure treasures|something considered valuable or special
gift gifts|something offered to another without requiring payment
spoon spoons|a small utensil with a bowl-shaped end
sock socks|a covering worn on a foot
hat hats|a covering worn on the head
chair chairs|a seat with support for the back
cube cubes|a shape with six square faces
button buttons|a small fastener, or a control that can be pressed
book books|a collection of written or illustrated pages
story stories tale tales|an account of events, which can be real or imagined
song songs choir|music made with voices; a choir is a group singing together
music|organized sound, such as a melody or rhythm
sound sounds noise noises|vibrations that can be heard
voice voices|sound used by a creature or person to communicate
word words|a unit of language used to express an idea or meaning
meaning meanings definition definitions|the idea or sense associated with a word or expression
sentence sentences phrase phrases|a group of words used together to express something
question questions|an expression asking for information
answer answers|a response to a question
language languages|a system of words and patterns used for communication
conversation conversations dialogue|an exchange of communication between participants
talk talks talking speak speaks speaking speech say says said|communicating using words or a voice
listen listens listening hear hears heard|paying attention to, or noticing, sounds
read reads reading|looking at words and interpreting what they express
teach teaches teaching taught lesson lessons|offering information or practice so another can learn
learn learns learning learned|changing stored knowledge or habits through experience
know knows knowing knowledge|having information or familiarity about something
understand understands|grasping an idea; this game's glossary only supplies limited word meanings
remember remembers remembered recall memory memories|retaining or bringing back information from earlier experiences
forget forgets forgotten|no longer retaining or recalling something
thought thoughts think thinks thinking|considering information or possibilities
idea ideas|a thought, suggestion or possibility
dream dreams dreaming|an imagined experience, often during sleep
imagine imaginary imagination|forming an idea of something that may not be present or real
pretend fiction fictional|something presented as imagined rather than established fact
fact facts true truth|information that agrees with what is actually the case
false wrong incorrect|not matching what is correct or established
perhaps maybe possible possibility|expressing uncertainty rather than a guarantee
secret secrets|information kept from others
rumor rumors gossip|a report passed between others that may not be verified
message messages|something communicated to another
hello hi hey greetings greeting|a way of acknowledging someone when meeting them
goodbye bye|a way of parting from someone
yes yeah yep|an expression of agreement or affirmation
no nope|an expression of refusal or disagreement
please|a word used to make a request politely
thanks thank grateful gratitude|an expression or feeling of appreciation
love loves loving care cares caring|strong affection or concern for someone or something
kind kindness gentle gently|acting with care and consideration
trust trusts trusted|confidence that someone or something is reliable
safe safety|protected from danger or harm
danger dangerous threat threats|a possibility or source of harm
hurt hurting pain|physical or emotional distress; a simulated input in this game
help helps helping|making something easier or offering support
share shares sharing|letting another take part in or receive something
give gives gave giving offer offers|passing or presenting something to another
take takes taking took|receiving or moving something into one's possession
find finds finding found discover discovers discovery|coming across or noticing something
explore explores exploring exploration wander wanders wandering|moving around to discover or experience places
arrive arrived arriving|reaching a place
leave leaving left|moving away or letting something remain behind
walk walks walking step steps|moving along using feet; a step can also be one simulation update
run runs running speed|moving quickly; speed is how fast movement or progress happens
fly flies flying flight|moving through the air
flap flaps flapping|moving wings back and forth
hop hops hopping|making a small jump
dance dances dancing|moving rhythmically or playfully
look looks looking see sees saw seen|directing attention toward something visible
touch touches touched|making physical contact
eat eats eating ate food|taking in nourishment; food is material used for nourishment
hungry hunger|needing or wanting food
soup|a food made mostly from liquid and other ingredients
sleep sleeps sleeping asleep sleepy|resting in a state of reduced awareness
rest rests resting quiet|a pause from activity, or a state with little disturbance
wait waits waiting|allowing time to pass before acting
play plays playing playful fun|an activity or attitude aimed at enjoyment or exploration
choice choices choose chooses chose chosen decision decisions|selecting between possibilities
want wants wanting crave|desiring something
need needs needed|requiring something
hope hopes hoping|wanting a possible future outcome
change changes changed|becoming different
grow grows growing growth|increasing or developing over time
new|recently made, discovered or experienced
old|existing for a longer time
time|the ordering and duration of events
tick ticks|one update of the simulation, not necessarily one real second
again repeat repeated|happening another time
now current currently|at the present moment
before past earlier|at an earlier time
later future|at a time after the present
soon|after a short amount of time
always|on every occasion being described
never|on no occasion being described
sometimes occasionally|on some occasions but not all
little small tiny miniature|having a relatively small size
big large huge|having a relatively large size
soft softness|yielding gently to touch, or used figuratively for gentleness
hard firm|resistant to pressure or change of shape
warm warmth|having a moderate amount of heat, or used figuratively for affection
hot heat|having a high temperature; heat is thermal energy transfer
cold cool|having a relatively low temperature
wet damp soggy moist|containing or covered with water
dry|having little or no moisture
shiny shining sparkle sparkling glimmer glimmers glow glows glowing bright|reflecting or producing noticeable light
dark darkness|having little light
smooth|having an even surface without many bumps
round|curved like a circle or sphere
square|a shape with four equal sides and four right angles
green|a color associated with many leaves and mosses
red|a color often associated with ripe berries or fire
blue|a color often associated with a clear daytime sky
gold golden|a yellow metallic color, or the precious metal of that name
color colors colour colours|a visual quality associated with the light something reflects or emits
loud scream screams screamed screaming screech skreeeeee|a strong or high-volume sound; a screech is a harsh cry
whisper whispers whispered|speaking very softly
rustle rustles rustling|a soft sound made by things brushing against each other
hum hums humming|making a continuous low musical sound
happy happiness glad joyful joy|a positive or pleased feeling; joy is a simulated score here
sad sadness unhappy|an unpleasant feeling associated with loss or disappointment
angry anger annoyed upset|a feeling of frustration or displeasure
afraid fear scared|a response to perceived danger
worry worried anxiety anxious|unease about possible problems; anxiety is a simulated score here
curious curiosity|wanting to discover or learn something
brave courage courageous|acting despite fear or difficulty; courage is a simulated score here
loyal loyalty|remaining committed to someone or something; loyalty is a simulated trait here
wise wisdom|using experience and judgment to make decisions; wisdom is a simulated score here
power powerful energy|capacity to act; the game displays simulated power and energy values
aggression aggressive aggressively|a tendency toward forceful or hostile behavior
emotion emotions mood moods feeling feelings|an affective condition, represented here by simulation values
enthusiasm enthusiastic|eager interest or excitement
enthusiastically|in a way that expresses eager interest or excitement
attached attachment|connected to something or feeling a bond with it
lonely alone|without companionship, or missing companionship
calm peaceful|having little agitation or disturbance
uncertain unsure|not confident that something is known or correct
bold|willing to act with confidence or take a risk
fabulous glorious|very impressive or wonderful, often used playfully
chaos chaotic nonsense unreasonable|disorder or lack of a sensible pattern; often comic language in this game
ominous ominously suspicious suspiciously|suggesting that something may be wrong or uncertain
cursed haunted forbidden|described in a story as affected by magic, ghosts or a prohibition
goblin goblins wizard wizards magic|imaginary beings or powers used in fantasy stories
void|an empty space; a fictional item name in this game
geometry angles|the study or shapes of points, lines, surfaces and their relationships
temporary|lasting for only a limited time
eternal|described as lasting forever
violence fight fights fighting attack attacks battle duel challenge|conflict involving force or competition; these can be simulated game actions
bonk bonks bonked|a comic word for a bump or hit
death dead die dies died poof|the end or disappearance of a creature in the simulation
life alive living|being active as a living creature or simulated individual
generation generations|a position in a sequence of parents and offspring
faction factions group groups|a collection of members with a shared identity
cult cults|an intensely devoted group, used as a comic faction term in this game
belong belongs belonging|being part of a group or associated with a place or person
adopt adopted adoption|taking a new creature into a group or family
imitation imitate imitating|copying an action or style
recoil|moving back in response to surprise or impact
proud pride|pleasure in one's achievements or associations
rent|payment for using someone else's property, used absurdly in the moon joke
owe owes|having an obligation to give or repay something
chair|a seat for one person, usually with a back
coupon|a voucher giving a benefit or discount
card cards|a small flat piece of paper or a collectible game object
trading trade|exchanging one thing for another
rare rarity|uncommon or not often encountered
luck lucky|a favorable outcome attributed to chance
random chance|an outcome selected without being fixed in advance for that event
pattern patterns association associations|a repeated relationship; associations link things without proving their meanings
meaningful|having significance or relevance
identity|the characteristics and history by which someone or something is recognized
symbol symbols symbolic|something used to stand for an idea or meaning
familiar|known from previous experience
important|having significance or deserving attention
problem problems concern concerns|a difficulty or something receiving worried attention
reason reasons purpose|an explanation or an intended goal
wrongly|in an incorrect way
acquired obtained|received or gained possession of something
probably|likely, but not certain
obviously|described as easy to notice; a character saying it does not prove a claim
emotionally|in a way connected with feelings
indoors|inside a building or enclosed space
everywhere|in all places being described
nowhere|in no place
extra|an additional amount
regret|sadness or disappointment about something that happened
fuck fuckstick|a strong expletive or comic insult used in some authored game dialogue
'''

DEFINITIONS={}
for row in _ROWS.strip().splitlines():
    aliases,definition=row.split('|',1)
    for alias in aliases.split():DEFINITIONS[alias]={'definition':definition,'source':'bundled game glossary','kind':'word'}

_CATALOG={}
_WORD=re.compile(r"[^\W_]+(?:['’][^\W_]+)?",re.UNICODE)


def normalize(text):return ' '.join(_WORD.findall(str(text).lower()))


def configure(game):
    """Read authored catalogs only. Never populate personal memories or RNG."""
    _CATALOG.clear()
    for attr,kind in (('ITEMS','item'),('TERRITORIES','place')):
        for name,info in getattr(game,attr,{}).items():
            vibe=info.get('vibe','') if isinstance(info,dict) else ''
            _CATALOG[normalize(name)]={'definition':f'a {kind} in this game, described as {vibe or name}',
                                      'source':'authored '+attr.lower()+' catalog','kind':kind,'name':name}


def lookup(term):
    key=normalize(term)
    return _CATALOG.get(key) or _CATALOG.get('the '+key) or DEFINITIONS.get(key)


def knows(term):return lookup(term) is not None


def strip_greeting(prompt):
    text=str(prompt).strip()
    return re.sub(r'^(?:(?:hello|hi|hey|hiya|yo)\b[\s,!:.]*)+','',text,flags=re.I).strip()


def question_term(prompt):
    text=strip_greeting(prompt).rstrip('.!?')
    patterns=(r'(?:please\s+)?(?:what does|what do|what|do you know what)\s+(?:a |an |the )?(.+?)\s+means?(?:\s+here)?',
              r'(?:please\s+)?what is the meaning of\s+(.+)',
              r'(?:please\s+)?(?:what is|what are|what\'s|define|meaning of|tell me about)\s+(?:a |an |the )?(.+)')
    for pattern in patterns:
        match=re.fullmatch(pattern,text,re.I)
        if match:
            term=match.group(1).strip(' "\'“”')[:80]
            return term if len(normalize(term).split())<=6 else None
    return None


def _personal(bird,term):
    store=getattr(bird,'word_memory',{}) if bird is not None else {}
    for entry in reversed(store.get('entries',[])):
        if entry['word']==normalize(term):
            for row in reversed(entry['evidence']):
                if row['kind'] in ('meaning','description') and row['provenance']=='player':
                    return row
    return None


def context(term,bird):
    if bird is None:return ''
    key=normalize(term);entry=lookup(term) or {}
    name=entry.get('name')
    if name and entry['kind']=='item' and name in bird.inventory:return ' I am carrying '+name+'.'
    if name and entry['kind']=='place' and name==bird.territory:return ' That is where I am now.'
    if key in ('curiosity','curious','loyalty','loyal','aggression','aggressive'):
        field={'curious':'curiosity','loyal':'loyalty','aggressive':'aggression'}.get(key,key)
        if field in bird.personality:return f' My {field} score is {bird.personality[field]:.0f}/100.'
    field={'happy':'joy','courageous':'courage','brave':'courage','wise':'wisdom','worried':'anxiety','anxious':'anxiety'}.get(key,key)
    if field in bird.emotion:return f' My {field} score is {bird.emotion[field]:.0f}/100.'
    if key=='moss' and bird.territory and 'moss' in bird.territory.lower():return ' I am at '+bird.territory+'.'
    return ''


def definition_reply(prompt,bird=None):
    term=question_term(prompt)
    if not term:return None
    personal=_personal(bird,term)
    if personal:
        return {'topic':term,'known':True,'lines':[f'In your usage, "{term}" means "{personal["meaning"]}".']}
    entry=lookup(term)
    if entry:
        definition=entry['definition'].rstrip('.')
        suffix=context(term,bird)
        return {'topic':term,'known':True,'lines':[(f'"{term}" means {definition}.'+suffix)[:180],
            (f'{term.capitalize()}: {definition}.'+suffix)[:180]]}
    if bird is not None and normalize(term)==normalize(bird.name):
        return {'topic':term,'known':True,'lines':[f'{bird.name} is my name. It identifies this particular Lonk.']}
    return {'topic':term,'known':False,'lines':[f'I do not have a bundled meaning for "{term}". We can still play with its sounds.']}


def usage_lines(terms,bird=None):
    """Meaning-informed alternatives; current facts are added only if observed."""
    rows=[]
    for term in dict.fromkeys(terms):
        entry=lookup(term)
        if entry:
            rows.append((f'{term.capitalize()}: {entry["definition"].rstrip(".")}.'+context(term,bird))[:180])
    return rows


def status():
    return {'terms':len(DEFINITIONS)+len(_CATALOG),'baseWords':len(DEFINITIONS),
            'catalogNames':len(_CATALOG),'source':'explicit game glossary and authored item/place catalogs',
            'universalDictionary':False}
