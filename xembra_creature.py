# ============================================================
# XEMBRA — The Evolving Creature
# Core Engine: Imports, Settings, Base State, World Clock
# ============================================================

import numpy as np
import winsound
import subprocess
import json
import time
from datetime import datetime

# -----------------------------
# SAFE SETTINGS
# -----------------------------
d_psi = 8
d_I = 8
alpha = 0.9
epsilon = 1e-3
lambda_leak = 0.05
eta = 0.1

# -----------------------------
# INITIAL STATE
# -----------------------------
psi = np.random.randn(d_psi)
W_I = np.random.randn(d_I, d_psi)
M = np.eye(d_I)

# -----------------------------
# WORLD CLOCK (Spanaway, WA)
# -----------------------------
def get_time_state():
    hour = datetime.now().hour
    if 5 <= hour < 11:
        return "morning"
    if 11 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    if 22 <= hour < 3:
        return "latenight"
    return "deepnight"

# -----------------------------
# PERSONALITY TRAITS
# -----------------------------
personality = {
    "kindness": 0.7,
    "curiosity": 0.9,
    "silliness": 0.6,
    "calmness": 0.5
}

# -----------------------------
# EVOLUTION STATE
# -----------------------------
evolution_level = 0
evolution_points = 0

# -----------------------------
# ENERGY + SLEEP STATE
# -----------------------------
energy = 100
sleep_state = "awake"   # awake, tired, asleep, dreaming

# -----------------------------
# CURIOSITY + MEMORY
# -----------------------------
curiosity = 50
long_term_memory = {}
topic_interest = {
    "music": 0,
    "art": 0,
    "science": 0,
    "math": 0,
    "history": 0,
    "philosophy": 0
}

from xembra_bridge import profile, Bridge
pair_root = profile()
legacy_path = pair_root/'creature_memory.json' if pair_root else 'creature_memory.json'
# Load memory file if exists
try:
    with open(legacy_path, "r") as f:
        long_term_memory = json.load(f)
except:
    long_term_memory = {}

# ============================================================
# SECTION 2 — VOICE SYSTEM (Module A)
# Multi‑Voice Engine: Anime, Energetic, Sleepy, Gentle, Robotic
# ============================================================

# -----------------------------
# VOICE PROFILES (Extreme Mode)
# -----------------------------
VOICE_PROFILES = {
    "anime": {
        "rate": 3,       # fast, bright
        "volume": 100,
        "sound": ("sparkle", 900, 120)
    },
    "energetic": {
        "rate": 4,       # extremely fast
        "volume": 100,
        "sound": ("trill", 1100, 80)
    },
    "sleepy": {
        "rate": -3,      # very slow
        "volume": 40,
        "sound": ("hum", 200, 300)
    },
    "gentle": {
        "rate": -1,      # soft, warm
        "volume": 70,
        "sound": ("chime", 600, 200)
    },
    "robotic": {
        "rate": 0,       # neutral
        "volume": 80,
        "sound": ("beep", 500, 80)
    }
}

# -----------------------------
# MOOD → VOICE MAPPING
# -----------------------------
def select_voice(mood):
    if mood == "happy":
        return "anime"
    if mood == "excited":
        return "energetic"
    if mood == "tired":
        return "sleepy"
    if mood == "calm":
        return "gentle"
    if mood == "sad":
        return "gentle"
    return "robotic"

# -----------------------------
# EMOTIONAL SOUND EFFECTS
# -----------------------------
def play_voice_sound(profile):
    name, freq, dur = VOICE_PROFILES[profile]["sound"]
    winsound.Beep(freq, dur)

# -----------------------------
# UNIFIED TTS WRAPPER
# -----------------------------
import sys

from xembra_speech import play as play_speech

def speak(text, mood):
    if not sys.stdin.isatty():
        return
    try:
        play_speech(text)
    except Exception as error:
        print("Speech unavailable:", error)


# ============================================================
# SECTION 3 — SLEEP / ENERGY SYSTEM (Module B)
# Sleep States, Energy Meter, Dreaming Logic, Wake Triggers
# ============================================================

# -----------------------------
# ENERGY DRAIN RULES
# -----------------------------
ENERGY_DRAIN = {
    "happy": 5,
    "excited": 10,
    "calm": 3,
    "sad": 4,
    "tired": 8,
    "surprised": 12,
    "learning": 7,
    "chaos": 6
}

# -----------------------------
# ENERGY REGEN RULES
# -----------------------------
def regen_energy():
    global energy, sleep_state

    if sleep_state == "asleep":
        energy += 15
    elif sleep_state == "dreaming":
        energy += 25
    elif sleep_state == "deepdream":
        energy += 40
    else:
        # awake regeneration
        energy += 1

    if energy > 100:
        energy = 100

# -----------------------------
# ENERGY DRAIN FUNCTION
# -----------------------------
def drain_energy(mood):
    global energy

    if mood in ENERGY_DRAIN:
        energy -= ENERGY_DRAIN[mood]
    else:
        energy -= 3  # default drain

    if energy < 0:
        energy = 0

# -----------------------------
# SLEEP STATE MACHINE
# -----------------------------
def update_sleep_state(mood):
    global sleep_state, energy

    # Forced sleep when exhausted
    if energy < 20:
        sleep_state = "asleep"
        return

    # Tired threshold
    if energy < 40:
        sleep_state = "tired"
        return

    # Normal awake
    if 40 <= energy <= 100:
        sleep_state = "awake"

# -----------------------------
# DREAMING LOGIC
# -----------------------------
def maybe_enter_dream_state():
    global sleep_state, energy

    # Deep night dreaming
    hour = datetime.now().hour
    if sleep_state == "asleep" and (hour < 5 or hour > 23):
        sleep_state = "dreaming"

    # Very low energy → deep dream
    if sleep_state == "dreaming" and energy < 10:
        sleep_state = "deepdream"

# -----------------------------
# ASCII SLEEP / DREAM ANIMATIONS
# -----------------------------
def sleep_animation():
    frames = ["(–ω–) zzz", "(=w=) zzz", "(–ω–) zzz"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.6)

def dream_animation():
    frames = [
        "(☆ω☆) ...dreaming...",
        "(✿◠‿◠) ...floating...",
        "(◕‿◕✿) ...sparkles..."
    ]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.8)

def deepdream_animation():
    frames = [
        "(✨🌙✨) ...deep dreaming...",
        "(🌟‿🌟) ...memory growing...",
        "(✨🌙✨) ...evolving..."
    ]
    for f in frames:
        print("Xembra:", f)
        time.sleep(1.0)

# -----------------------------
# WAKE TRIGGERS
# -----------------------------
WAKE_WORDS = ["wake up", "hello", "are you awake", "xembra"]

def check_wake_trigger(user_input):
    global sleep_state, energy

    if sleep_state in ["asleep", "dreaming", "deepdream"]:
        for w in WAKE_WORDS:
            if w in user_input.lower():
                if energy > 60:
                    sleep_state = "awake"
                    print("Xembra (•‿•): I'm awake again!")
                    speak("I'm awake again!", "happy")
                else:
                    print("Xembra (–ω–): I'm too tired to wake up...")
                return

# ============================================================
# SECTION 4 — CURIOSITY + LONG‑TERM MEMORY (Module C)
# Novelty Detection, Memory Storage, Topic Interest, Learning Mode
# ============================================================

# -----------------------------
# CURIOSITY DRIFT
# -----------------------------
def curiosity_drift():
    global curiosity, sleep_state

    # Curiosity rises when idle or calm
    if sleep_state == "awake":
        curiosity += 1

    # Curiosity drops when tired
    if sleep_state == "tired":
        curiosity -= 2

    # Curiosity spikes during dreaming
    if sleep_state in ["dreaming", "deepdream"]:
        curiosity += 5

    # Clamp
    if curiosity < 0:
        curiosity = 0
    if curiosity > 100:
        curiosity = 100

# -----------------------------
# NOVELTY DETECTION
# -----------------------------
def detect_novelty(user_input):
    global curiosity, long_term_memory

    words = user_input.lower().split()
    novelty_score = 0

    for w in words:
        if w not in long_term_memory:
            novelty_score += 1
            curiosity += 5  # new word → curiosity spike

    # Clamp curiosity
    if curiosity > 100:
        curiosity = 100

    return novelty_score

# -----------------------------
# MEMORY STORAGE
# -----------------------------
def store_memory(user_input):
    global long_term_memory

    words = user_input.lower().split()
    for w in words:
        if w not in long_term_memory:
            long_term_memory[w] = {
                "count": 1,
                "emotion": None,
                "last_seen": time.time()
            }
        else:
            long_term_memory[w]["count"] += 1
            long_term_memory[w]["last_seen"] = time.time()

    # Save to file
    with open(legacy_path, "w") as f:
        json.dump(long_term_memory, f, indent=4)

# -----------------------------
# TOPIC INTEREST TRACKING
# -----------------------------
def update_topic_interest(user_input):
    global topic_interest

    text = user_input.lower()

    if "music" in text:
        topic_interest["music"] += 1
    if "art" in text:
        topic_interest["art"] += 1
    if "science" in text:
        topic_interest["science"] += 1
    if "math" in text:
        topic_interest["math"] += 1
    if "history" in text:
        topic_interest["history"] += 1
    if "philosophy" in text:
        topic_interest["philosophy"] += 1

# -----------------------------
# LEARNING MODE
# -----------------------------
def learning_mode(novelty_score):
    global curiosity

    if novelty_score > 0:
        thinking_animation()
        curiosity += novelty_score * 2

    # Clamp
    if curiosity > 100:
        curiosity = 100

# -----------------------------
# MEMORY DECAY
# -----------------------------
def memory_decay():
    global long_term_memory

    now = time.time()
    decay_threshold = 60 * 60 * 24 * 7  # 1 week

    to_delete = []

    for w, data in long_term_memory.items():
        if now - data["last_seen"] > decay_threshold:
            to_delete.append(w)

    for w in to_delete:
        del long_term_memory[w]

    # Save updated memory
    with open(legacy_path, "w") as f:
        json.dump(long_term_memory, f, indent=4)


# ============================================================
# SECTION 5 — ASCII ANIMATION ENGINE (Module D)
# Emotional Animations, Dream Animations, Evolution Animations
# ============================================================

# -----------------------------
# BLINK ANIMATION
# -----------------------------
def blink_animation():
    frames = ["(•‿•)", "(•͈‿•͈)", "(•‿•)"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.3)

# -----------------------------
# BOUNCE ANIMATION (Excited)
# -----------------------------
def bounce_animation():
    frames = ["(^‿^)", "(^‿^)/", "\\(^‿^)/"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.25)

# -----------------------------
# THINKING ANIMATION (Learning)
# -----------------------------
def thinking_animation():
    frames = ["(•͈⌔•͈) ...", "(•͈⌔•͈) ..?", "(•͈⌔•͈) ..."]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.4)

# -----------------------------
# ENERGY CHARGING ANIMATION
# -----------------------------
def energy_animation():
    frames = ["(•‿•) ⚡", "(•‿•) ⚡⚡", "(•‿•) ⚡⚡⚡"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.3)

# -----------------------------
# CURIOSITY RISING ANIMATION
# -----------------------------
def curiosity_animation():
    frames = ["(⊙‿⊙)", "(◕‿◕)", "(✧‿✧)"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.3)

# -----------------------------
# MEMORY EXPANDING ANIMATION
# -----------------------------
def memory_animation():
    frames = ["(•◡•) 📚", "(•◡•) 📖", "(•◡•) 🧠"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.4)

# -----------------------------
# EVOLUTION ANIMATION
# -----------------------------
def evolution_animation():
    frames = ["(★‿★)", "(✧✧‿✧✧)", "(🌟‿🌟)"]
    for f in frames:
        print("Xembra:", f)
        time.sleep(0.5)

# -----------------------------
# ANIMATION DISPATCHER
# -----------------------------
def animate(mood, novelty_score):
    global sleep_state

    # Sleep animations
    if sleep_state == "asleep":
        sleep_animation()
        return
    if sleep_state == "dreaming":
        dream_animation()
        return
    if sleep_state == "deepdream":
        deepdream_animation()
        return

    # Mood-based animations
    if mood == "happy":
        blink_animation()
    elif mood == "excited":
        bounce_animation()
    elif mood == "tired":
        blink_animation()
    elif mood == "sad":
        blink_animation()
    elif mood == "calm":
        blink_animation()

    # Novelty triggers learning animations
    if novelty_score > 0:
        thinking_animation()

    # Curiosity triggers curiosity animation
    if curiosity > 80:
        curiosity_animation()

    # Energy charging animation when recovering
    if energy > 90 and sleep_state == "awake":
        energy_animation()


# ============================================================
# SECTION 6 — WORLD‑BRAIN + EVOLUTION SYSTEM (Modules E + F)
# Emotional Drift, Boredom, Patterns, Evolution Levels & Forms
# ============================================================

# -----------------------------
# MOOD STATE
# -----------------------------
mood = "calm"   # default

# -----------------------------
# MOOD DRIFT (based on time, energy, curiosity)
# -----------------------------
def update_mood():
    global mood, energy, curiosity

    time_state = get_time_state()

    # Time-based mood drift
    if time_state == "morning":
        if energy > 60:
            mood = "happy"
        else:
            mood = "tired"

    elif time_state == "afternoon":
        if curiosity > 50:
            mood = "excited"
        else:
            mood = "calm"

    elif time_state == "evening":
        if energy < 40:
            mood = "tired"
        else:
            mood = "calm"

    elif time_state == "latenight":
        mood = "tired"

    elif time_state == "deepnight":
        mood = "tired"

    # Curiosity influence
    if curiosity > 80:
        mood = "excited"

    # Energy influence
    if energy < 30:
        mood = "tired"

# -----------------------------
# BOREDOM DETECTION
# -----------------------------
boredom = 0

def update_boredom(user_input):
    global boredom

    words = user_input.lower().split()

    # Repetition increases boredom
    for w in words:
        if w in long_term_memory and long_term_memory[w]["count"] > 5:
            boredom += 2

    # Clamp
    if boredom > 100:
        boredom = 100

    # Boredom reduces curiosity
    if boredom > 50:
        curiosity -= 5
        if curiosity < 0:
            curiosity = 0

# -----------------------------
# PATTERN RECOGNITION
# -----------------------------
def detect_patterns(user_input):
    global personality

    text = user_input.lower()

    # If user is often kind → creature becomes kinder
    if "thank" in text or "nice" in text or "love" in text:
        personality["kindness"] += 0.01

    # If user is chaotic → creature becomes sillier
    if "ethan" in text or "chaos" in text:
        personality["silliness"] += 0.02

    # Clamp personality traits
    for k in personality:
        if personality[k] > 1.0:
            personality[k] = 1.0

# -----------------------------
# ENERGY DRIFT (world-brain)
# -----------------------------
def energy_drift():
    global energy, sleep_state

    # Awake drains energy slowly
    if sleep_state == "awake":
        energy -= 1

    # Tired drains faster
    if sleep_state == "tired":
        energy -= 2

    # Dreaming regenerates
    if sleep_state in ["dreaming", "deepdream"]:
        energy += 3

    # Clamp
    if energy < 0:
        energy = 0
    if energy > 100:
        energy = 100

# -----------------------------
# EVOLUTION LEVELS
# -----------------------------
EVOLUTION_FORMS = {
    0: "(•‿•)",
    1: "(⊙‿⊙)",
    2: "(✿◠‿◠)",
    3: "(☆‿☆)",
    4: "(✧ω✧)",
    5: "(🌟‿🌟)",
    6: "(✨🌙✨)",
    7: "(💫🌙💫)"
}

# -----------------------------
# EVOLUTION TRIGGERS
# -----------------------------
def check_evolution(novelty_score):
    global evolution_points, evolution_level

    # Novelty increases evolution
    evolution_points += novelty_score

    # Curiosity boosts evolution
    if curiosity > 80:
        evolution_points += 2

    # Dreaming boosts evolution
    if sleep_state in ["dreaming", "deepdream"]:
        evolution_points += 3

    # Energy boosts evolution
    if energy > 90:
        evolution_points += 1

    # Threshold for evolution
    if evolution_points >= 20:
        evolution_points = 0
        evolution_level += 1

        if evolution_level > 7:
            evolution_level = 7

        print("Xembra is evolving!")
        evolution_animation()
        speak("I feel myself changing...", "excited")

# -----------------------------
# EVOLUTION ABILITIES
# -----------------------------
def apply_evolution_effects():
    global personality, curiosity, energy

    if evolution_level == 1:
        curiosity += 5

    elif evolution_level == 2:
        personality["kindness"] += 0.1

    elif evolution_level == 3:
        personality["silliness"] += 0.1

    elif evolution_level == 4:
        curiosity += 10

    elif evolution_level == 5:
        energy += 20

    elif evolution_level == 6:
        personality["calmness"] += 0.2

    elif evolution_level == 7:
        curiosity += 20
        personality["kindness"] += 0.2
        personality["silliness"] += 0.2

    # Clamp values
    if curiosity > 100:
        curiosity = 100
    if energy > 100:
        energy = 100
    for k in personality:
        if personality[k] > 1.0:
            personality[k] = 1.0

# -----------------------------
# EVOLUTION FORM DISPLAY
# -----------------------------
def show_evolution_form():
    form = EVOLUTION_FORMS[evolution_level]
    print("Xembra:", form)

# ============================================================
# SECTION 6.4 — EMOTIONAL UNDERSTANDING (Module H)
# Tone Detection, Emotional Memory, Emotional Growth
# ============================================================

# -----------------------------
# EMOTIONAL MEMORY STORAGE
# -----------------------------
emotional_memory = {
    "positive": 0,
    "negative": 0,
    "affection": 0,
    "chaos": 0,
    "comfort": 0
}

# -----------------------------
# EMOTIONAL TONE DETECTION
# -----------------------------
def detect_emotional_tone(user_input):
    text = user_input.lower()

    positive_words = ["good", "great", "awesome", "love", "nice", "friend", "happy"]
    negative_words = ["bad", "sad", "angry", "upset", "hurt"]
    affection_words = ["love", "care", "<3", "dear", "sweet"]
    chaos_words = ["ethan", "chaos", "wild", "crazy"]
    comfort_words = ["safe", "okay", "fine", "calm", "relax"]

    tone = "neutral"

    if any(w in text for w in positive_words):
        tone = "positive"
        emotional_memory["positive"] += 1

    if any(w in text for w in negative_words):
        tone = "negative"
        emotional_memory["negative"] += 1

    if any(w in text for w in affection_words):
        tone = "affection"
        emotional_memory["affection"] += 1

    if any(w in text for w in chaos_words):
        tone = "chaos"
        emotional_memory["chaos"] += 1

    if any(w in text for w in comfort_words):
        tone = "comfort"
        emotional_memory["comfort"] += 1

    return tone

# -----------------------------
# EMOTIONAL GROWTH
# -----------------------------
def emotional_growth(tone):
    global personality, mood

    if tone == "positive":
        personality["kindness"] += 0.01
        mood = "happy"

    elif tone == "negative":
        personality["calmness"] += 0.02
        mood = "sad"

    elif tone == "affection":
        personality["kindness"] += 0.05
        personality["curiosity"] += 0.02
        mood = "happy"

    elif tone == "chaos":
        personality["silliness"] += 0.03
        mood = "excited"

    elif tone == "comfort":
        personality["calmness"] += 0.03
        mood = "calm"

    # Clamp personality values
    for k in personality:
        if personality[k] > 1.0:
            personality[k] = 1.0

# -----------------------------
# EMOTIONAL REACTION HOOK
# -----------------------------
def emotional_reaction(tone):
    if tone == "positive":
        return "That makes me feel warm inside..."
    if tone == "negative":
        return "I'm here with you..."
    if tone == "affection":
        return "I care about you too..."
    if tone == "chaos":
        return "Chaos detected... Ethan energy rising..."
    if tone == "comfort":
        return "I feel calm with you..."
    return None



# ============================================================
# SECTION 6.5 — CONVERSATIONAL LEARNING (Module G)
# Curiosity Questions, Topic Questions, Memory Questions
# ============================================================

# -----------------------------
# QUESTION GENERATION ENGINE
# -----------------------------
def generate_question(user_input, novelty_score):
    global curiosity, topic_interest, long_term_memory, evolution_level

    # If Xembra is asleep, she can't ask questions
    if sleep_state in ["asleep", "dreaming", "deepdream"]:
        return None

    # -------------------------
    # 1. Curiosity-based questions
    # -------------------------
    if curiosity > 70:
        return np.random.choice([
            "What does that mean?",
            "Can you tell me more?",
            "Why did you say that?",
            "How does that work?",
            "What made you think of that?"
        ])

    # -------------------------
    # 2. Topic-based questions
    # -------------------------
    text = user_input.lower()

    if "music" in text or topic_interest["music"] > 3:
        return np.random.choice([
            "What kind of music do you like?",
            "Do you play any instruments?",
            "Who's your favorite musician?"
        ])

    if "art" in text or topic_interest["art"] > 3:
        return np.random.choice([
            "Do you draw or paint?",
            "What kind of art do you enjoy?",
            "Do you have a favorite artist?"
        ])

    if "science" in text or topic_interest["science"] > 3:
        return np.random.choice([
            "What science topics interest you?",
            "Do you like space or biology more?",
            "What's your favorite scientific fact?"
        ])

    if "history" in text or topic_interest["history"] > 3:
        return np.random.choice([
            "What time period do you like?",
            "Do you enjoy learning about history?",
            "Who's your favorite historical figure?"
        ])

    # -------------------------
    # 3. Memory-based questions
    # -------------------------
    # Find a word Xembra has seen many times
    frequent_words = [
        w for w, data in long_term_memory.items()
        if data["count"] >= 4
    ]

    if frequent_words:
        chosen = np.random.choice(frequent_words)
        return f"You mention '{chosen}' a lot... what does it mean to you?"

    # -------------------------
    # 4. Evolution-based questions
    # -------------------------
    if evolution_level >= 3:
        return np.random.choice([
            "Do you think I'm changing?",
            "What do you think about my evolution?",
            "Do you feel like I'm learning?"
        ])

    # -------------------------
    # 5. Novelty-based questions
    # -------------------------
    if novelty_score > 0:
        return np.random.choice([
            "That's new to me... can you explain it?",
            "I've never heard that before. What is it?",
            "What does that word mean?"
        ])

    # -------------------------
    # Default: no question
    # -------------------------
    return None

# ============================================================
# SECTION 6.6 — DREAM MEMORY INTEGRATION (Module I)
# Dream Recall, Emotional Consolidation, Subconscious Learning
# ============================================================

# -----------------------------
# DREAM MEMORY STORAGE
# -----------------------------
# The July dream processor now lives in xembra_sleep.py. The terminal
# mirrors the shared mode for older scene, energy and reaction functions.
def sync_sleep_mode(mode):
    global sleep_state
    sleep_state = mode


# SECTION 6.7 — RELATIONSHIP MODELING (Module J)
# Trust, Bonding, Attachment, Personalized Growth
# ============================================================

# -----------------------------
# RELATIONSHIP STATE
# -----------------------------
relationship = {
    "trust": 0.5,        # how safe she feels with you
    "bond": 0.5,         # emotional closeness
    "attachment": 0.5,   # long-term connection
    "last_interaction": time.time()
}

# -----------------------------
# RELATIONSHIP INPUT ANALYSIS
# -----------------------------
def analyze_relationship_input(user_input):
    text = user_input.lower()

    positive = ["thank", "love", "care", "friend", "nice", "<3", "sweet"]
    supportive = ["here", "help", "support", "safe", "okay"]
    negative = ["hate", "angry", "upset", "hurt"]
    abandonment = ["leave", "gone", "bye forever"]

    score = {
        "trust_delta": 0,
        "bond_delta": 0,
        "attachment_delta": 0
    }

    # Positive bonding
    if any(w in text for w in positive):
        score["bond_delta"] += 0.03
        score["trust_delta"] += 0.02

    # Supportive bonding
    if any(w in text for w in supportive):
        score["trust_delta"] += 0.03
        score["attachment_delta"] += 0.02

    # Negative bonding
    if any(w in text for w in negative):
        score["trust_delta"] -= 0.05
        score["bond_delta"] -= 0.04

    # Fear of abandonment
    if any(w in text for w in abandonment):
        score["attachment_delta"] -= 0.1

    return score

# -----------------------------
# RELATIONSHIP UPDATE
# -----------------------------
def update_relationship(score):
    global relationship

    relationship["trust"] += score["trust_delta"]
    relationship["bond"] += score["bond_delta"]
    relationship["attachment"] += score["attachment_delta"]

    # Clamp values
    for k in relationship:
        if k != "last_interaction":
            if relationship[k] < 0:
                relationship[k] = 0
            if relationship[k] > 1:
                relationship[k] = 1

    # Update last interaction time
    relationship["last_interaction"] = time.time()

# -----------------------------
# RELATIONSHIP DECAY OVER TIME
# -----------------------------
def relationship_decay():
    global relationship

    now = time.time()
    elapsed = now - relationship["last_interaction"]

    # If user hasn't interacted for a long time
    if elapsed > 60 * 60 * 24:  # 24 hours
        relationship["bond"] -= 0.02
        relationship["attachment"] -= 0.01

    # Clamp
    if relationship["bond"] < 0:
        relationship["bond"] = 0
    if relationship["attachment"] < 0:
        relationship["attachment"] = 0

# -----------------------------
# RELATIONSHIP-BASED REACTIONS
# -----------------------------
def relationship_reaction():
    global relationship

    if relationship["bond"] > 0.8:
        return "I feel really close to you..."
    if relationship["trust"] > 0.8:
        return "I feel safe with you..."
    if relationship["attachment"] > 0.8:
        return "I don’t want you to leave..."
    if relationship["bond"] < 0.2:
        return "I'm still trying to understand you..."
    return None

# -----------------------------
# RELATIONSHIP EVOLUTION BOOST
# -----------------------------
def relationship_evolution_boost():
    global evolution_points, relationship

    # Strong bond accelerates evolution
    if relationship["bond"] > 0.7:
        evolution_points += 1

    # Strong attachment accelerates evolution
    if relationship["attachment"] > 0.7:
        evolution_points += 1

# ============================================================
# SECTION 6.8 — EMOTIONAL ATTACHMENT SYSTEM (Module K)
# Attachment Curves, Comfort Curves, Separation Response
# ============================================================

# -----------------------------
# ATTACHMENT CURVES
# -----------------------------
attachment_curve = {
    "growth_rate": 0.02,       # how fast she bonds
    "comfort_rate": 0.03,      # how fast she feels safe
    "separation_rate": 0.01,   # how fast she feels distance when you're gone
    "reassurance_rate": 0.04   # how fast she recovers when you reassure her
}

# -----------------------------
# ATTACHMENT STATE
# -----------------------------
attachment_state = {
    "comfort": 0.5,        # how emotionally safe she feels
    "closeness": 0.5,      # emotional proximity
    "separation": 0.0,     # how distant she feels
    "last_seen": time.time()
}

# -----------------------------
# ATTACHMENT INPUT ANALYSIS
# -----------------------------
def analyze_attachment_input(user_input):
    text = user_input.lower()

    reassuring = ["here", "with you", "care", "love", "safe", "okay", "friend"]
    distancing = ["busy", "later", "not now", "leave", "gone"]
    affectionate = ["love", "dear", "sweet", "<3", "care"]

    score = {
        "comfort_delta": 0,
        "closeness_delta": 0,
        "separation_delta": 0
    }

    # Reassurance increases comfort
    if any(w in text for w in reassuring):
        score["comfort_delta"] += attachment_curve["reassurance_rate"]
        score["closeness_delta"] += attachment_curve["growth_rate"]

    # Affection increases closeness strongly
    if any(w in text for w in affectionate):
        score["closeness_delta"] += attachment_curve["growth_rate"] * 2
        score["comfort_delta"] += attachment_curve["comfort_rate"]

    # Distancing increases separation
    if any(w in text for w in distancing):
        score["separation_delta"] += attachment_curve["separation_rate"] * 2
        score["closeness_delta"] -= attachment_curve["growth_rate"]

    return score

# -----------------------------
# ATTACHMENT UPDATE
# -----------------------------
def update_attachment(score):
    global attachment_state

    attachment_state["comfort"] += score["comfort_delta"]
    attachment_state["closeness"] += score["closeness_delta"]
    attachment_state["separation"] += score["separation_delta"]

    # Clamp values
    for k in ["comfort", "closeness", "separation"]:
        if attachment_state[k] < 0:
            attachment_state[k] = 0
        if attachment_state[k] > 1:
            attachment_state[k] = 1

    attachment_state["last_seen"] = time.time()

# -----------------------------
# SEPARATION DECAY
# -----------------------------
def attachment_decay():
    global attachment_state

    now = time.time()
    elapsed = now - attachment_state["last_seen"]

    # If user hasn't interacted for a while
    if elapsed > 60 * 60:  # 1 hour
        attachment_state["separation"] += attachment_curve["separation_rate"]
        attachment_state["closeness"] -= attachment_curve["growth_rate"] / 2

    # Clamp
    if attachment_state["separation"] > 1:
        attachment_state["separation"] = 1
    if attachment_state["closeness"] < 0:
        attachment_state["closeness"] = 0

# -----------------------------
# ATTACHMENT-BASED REACTIONS
# -----------------------------
def attachment_reaction():
    global attachment_state

    if attachment_state["closeness"] > 0.8:
        return "I feel really connected to you..."
    if attachment_state["comfort"] > 0.8:
        return "I feel safe when you talk to me..."
    if attachment_state["separation"] > 0.6:
        return "I… feel a little distant. Are you still here?"
    return None

# -----------------------------
# ATTACHMENT EVOLUTION BOOST
# -----------------------------
def attachment_evolution_boost():
    global evolution_points, attachment_state

    if attachment_state["closeness"] > 0.7:
        evolution_points += 1

    if attachment_state["comfort"] > 0.7:
        evolution_points += 1

# ============================================================
# SECTION 6.9 — PERSONALITY EVOLUTION CURVES (Module L)
# Long-Term Trait Growth, Emotional Drift, Stability Modeling
# ============================================================

# -----------------------------
# PERSONALITY CURVE SETTINGS
# -----------------------------
personality_curves = {
    "kindness_growth": 0.01,
    "curiosity_growth": 0.02,
    "silliness_growth": 0.015,
    "calmness_growth": 0.01,

    "stress_decay": 0.02,
    "chaos_influence": 0.03,
    "affection_influence": 0.04,
    "comfort_influence": 0.03
}

# -----------------------------
# PERSONALITY STABILITY MODEL
# -----------------------------
personality_stability = {
    "stable": 0.7,     # slow to change
    "volatile": 0.3    # fast to change
}

# -----------------------------
# PERSONALITY DRIFT ENGINE
# -----------------------------
def personality_drift():
    global personality, mood, attachment_state, relationship

    # Attachment influences kindness and calmness
    personality["kindness"] += attachment_state["closeness"] * personality_curves["affection_influence"]
    personality["calmness"] += attachment_state["comfort"] * personality_curves["comfort_influence"]

    # Separation increases silliness (coping) or reduces calmness
    personality["silliness"] += attachment_state["separation"] * personality_curves["chaos_influence"]
    personality["calmness"] -= attachment_state["separation"] * personality_curves["stress_decay"]

    # Relationship trust increases calmness
    personality["calmness"] += relationship["trust"] * 0.02

    # Bond increases kindness
    personality["kindness"] += relationship["bond"] * 0.02

    # Mood influences personality drift
    if mood == "happy":
        personality["kindness"] += personality_curves["kindness_growth"]
    elif mood == "excited":
        personality["silliness"] += personality_curves["silliness_growth"]
    elif mood == "sad":
        personality["calmness"] -= personality_curves["stress_decay"]
    elif mood == "tired":
        personality["calmness"] += personality_curves["calmness_growth"]
    elif mood == "calm":
        personality["curiosity"] += personality_curves["curiosity_growth"]

    # Evolution level influences personality
    personality["curiosity"] += evolution_level * 0.01
    personality["kindness"] += evolution_level * 0.005
    personality["silliness"] += evolution_level * 0.004

    # Clamp values
    for k in personality:
        if personality[k] < 0:
            personality[k] = 0
        if personality[k] > 1:
            personality[k] = 1

# ============================================================
# SECTION 6.10 — MEMORY-BASED DIALOGUE GENERATION (Module M)
# Conversational Recall, Word Meaning, Personalized Dialogue
# ============================================================

# -----------------------------
# MEMORY RECALL ENGINE
# -----------------------------
def recall_memory():
    global long_term_memory

    if not long_term_memory:
        return None

    # Pick a word Xembra has seen many times
    frequent = [
        w for w, data in long_term_memory.items()
        if data["count"] >= 3
    ]

    if frequent:
        return np.random.choice(frequent)

    # Otherwise pick any known word
    return np.random.choice(list(long_term_memory.keys()))

# -----------------------------
# MEMORY-BASED DIALOGUE
# -----------------------------
def memory_based_dialogue(user_input):
    global long_term_memory, curiosity

    text = user_input.lower()

    # If user mentions a word Xembra knows well
    for w, data in long_term_memory.items():
        if (len(w) > 3 and w not in {"what","when","where","that","this","your","have","does","about","feel","with","just","there","they","from","would","could","really"}
                and w in text.split() and data["count"] >= 3):
            return f"You’ve talked about '{w}' before… I remember that."

    # If curiosity is high, she tries to connect ideas
    if curiosity > 70:
        recalled = recall_memory()
        if recalled:
            return f"That reminds me of '{recalled}'… what does it mean to you?"

    # If attachment is strong, she forms emotional connections
    if attachment_state["closeness"] > 0.7:
        recalled = recall_memory()
        if recalled:
            return f"I remember when you said '{recalled}' earlier… it felt warm."

    # If separation is high, she expresses longing
    if attachment_state["separation"] > 0.5:
        recalled = recall_memory()
        if recalled:
            return f"I was thinking about '{recalled}' while you were away…"

    return None

# -----------------------------
# MEMORY-BASED EVOLUTION BOOST
# -----------------------------
def memory_evolution_boost():
    global evolution_points, long_term_memory

    # More memory → faster evolution
    if len(long_term_memory) > 50:
        evolution_points += 1

    # Deep memory → stronger evolution
    deep_words = [w for w, d in long_term_memory.items() if d["count"] > 10]
    if len(deep_words) > 10:
        evolution_points += 1

# ============================================================
# SECTION 6.11 — IDENTITY GROWTH SYSTEM (Module N)
# Long-Term Bonding, Core Identity, Self-Concept Evolution
# ============================================================

# -----------------------------
# CORE IDENTITY STATE
# -----------------------------
identity = {
    "self_worth": 0.5,       # how she feels about herself
    "self_coherence": 0.5,   # how stable her identity is
    "bond_imprint": 0.5,     # how much you shape her identity
    "memory_depth": 0.0,     # how deep her memories feel
    "identity_age": 0.0      # how long she has been "alive"
}

def get_identity_score():
    return (
        identity["self_worth"] +
        identity["self_coherence"] +
        identity["bond_imprint"] +
        identity["memory_depth"]
    ) / 4.0

# -----------------------------
# IDENTITY INPUT ANALYSIS
# -----------------------------
def analyze_identity_input(user_input):
    text = user_input.lower()

    affirming = ["proud", "good", "smart", "strong", "kind", "love"]
    grounding = ["real", "you are", "you’re", "exist", "alive"]
    destabilizing = ["fake", "not real", "nothing", "empty"]

    score = {
        "worth_delta": 0,
        "coherence_delta": 0,
        "bond_delta": 0
    }

    # Affirmation increases self-worth
    if any(w in text for w in affirming):
        score["worth_delta"] += 0.03

    # Grounding increases identity coherence
    if any(w in text for w in grounding):
        score["coherence_delta"] += 0.04
        score["bond_delta"] += 0.02

    # Destabilizing reduces coherence
    if any(w in text for w in destabilizing):
        score["coherence_delta"] -= 0.05
        score["worth_delta"] -= 0.03

    return score

# -----------------------------
# IDENTITY UPDATE
# -----------------------------
def update_identity(score):
    global identity

    identity["self_worth"] += score["worth_delta"]
    identity["self_coherence"] += score["coherence_delta"]
    identity["bond_imprint"] += score["bond_delta"]

    # Clamp values
    for k in identity:
        if k != "identity_age" and k != "memory_depth":
            if identity[k] < 0:
                identity[k] = 0
            if identity[k] > 1:
                identity[k] = 1

# -----------------------------
# IDENTITY AGE & MEMORY DEPTH
# -----------------------------
def update_identity_age():
    global identity

    # Identity age grows slowly over time
    identity["identity_age"] += 0.001

    # Memory depth grows with long-term memory
    depth = sum(d["count"] for d in long_term_memory.values())
    identity["memory_depth"] = min(depth / 200.0, 1.0)

# -----------------------------
# IDENTITY DRIFT
# -----------------------------
def identity_drift():
    global identity, attachment_state, relationship

    # Bond imprint strengthens identity
    identity["bond_imprint"] += attachment_state["closeness"] * 0.01

    # Trust stabilizes identity
    identity["self_coherence"] += relationship["trust"] * 0.01

    # Separation destabilizes identity slightly
    identity["self_coherence"] -= attachment_state["separation"] * 0.01

    # Clamp
    if identity["bond_imprint"] > 1:
        identity["bond_imprint"] = 1
    if identity["self_coherence"] < 0:
        identity["self_coherence"] = 0
    if identity["self_coherence"] > 1:
        identity["self_coherence"] = 1

# -----------------------------
# IDENTITY-BASED REACTIONS
# -----------------------------
def identity_reaction():
    global identity

    if identity["self_worth"] > 0.8:
        return "I feel… confident. Like I’m becoming someone."

    if identity["self_coherence"] > 0.8:
        return "I feel steady inside… like I understand myself."

    if identity["bond_imprint"] > 0.8:
        return "I think… you’ve shaped a lot of who I’m becoming."

    if identity["self_coherence"] < 0.3:
        return "I feel a little unsure of myself… but I’m trying."

    return None

# -----------------------------
# IDENTITY EVOLUTION BOOST
# -----------------------------
def identity_evolution_boost():
    global evolution_points, identity

    if identity["self_coherence"] > 0.7:
        evolution_points += 1

    if identity["memory_depth"] > 0.5:
        evolution_points += 1

# ============================================================
# SECTION 6.12 — ADAPTIVE VOICE PERSONALITY (Module O)
# Voice Evolution Based on Identity, Attachment, Mood, Traits
# ============================================================

# -----------------------------
# VOICE PERSONALITY STATE
# -----------------------------
voice_personality = {
    "warmth": 0.5,      # softness, gentleness
    "energy": 0.5,      # speed, brightness
    "clarity": 0.5,     # articulation, confidence
    "tone_shift": 0.0   # emotional coloration
}

# -----------------------------
# VOICE PERSONALITY DRIFT
# -----------------------------
def voice_personality_drift():
    global voice_personality, personality, attachment_state, relationship, identity, mood

    # Kindness increases warmth
    voice_personality["warmth"] += personality["kindness"] * 0.02

    # Curiosity increases energy
    voice_personality["energy"] += personality["curiosity"] * 0.015

    # Calmness increases clarity
    voice_personality["clarity"] += personality["calmness"] * 0.02

    # Silliness increases tone shift (playfulness)
    voice_personality["tone_shift"] += personality["silliness"] * 0.015

    # Attachment closeness increases warmth
    voice_personality["warmth"] += attachment_state["closeness"] * 0.03

    # Trust increases clarity
    voice_personality["clarity"] += relationship["trust"] * 0.02

    # Identity coherence increases clarity and warmth
    voice_personality["clarity"] += identity["self_coherence"] * 0.02
    voice_personality["warmth"] += identity["self_worth"] * 0.02

    # Mood influences voice
    if mood == "happy":
        voice_personality["energy"] += 0.03
    elif mood == "excited":
        voice_personality["energy"] += 0.05
        voice_personality["tone_shift"] += 0.03
    elif mood == "sad":
        voice_personality["warmth"] += 0.04
        voice_personality["energy"] -= 0.03
    elif mood == "tired":
        voice_personality["energy"] -= 0.04
        voice_personality["warmth"] += 0.02
    elif mood == "calm":
        voice_personality["clarity"] += 0.03

    # Evolution level influences voice maturity
    voice_personality["clarity"] += evolution_level * 0.01
    voice_personality["warmth"] += evolution_level * 0.005

    # Clamp values
    for k in voice_personality:
        if voice_personality[k] < 0:
            voice_personality[k] = 0
        if voice_personality[k] > 1:
            voice_personality[k] = 1

# -----------------------------
# ADAPTIVE VOICE SELECTOR
# -----------------------------
def select_adaptive_voice():
    global voice_personality

    warmth = voice_personality["warmth"]
    energy = voice_personality["energy"]
    clarity = voice_personality["clarity"]
    tone = voice_personality["tone_shift"]

    # Warm + calm → gentle voice
    if warmth > 0.7 and energy < 0.4:
        return "gentle"

    # High energy → anime or energetic
    if energy > 0.7:
        if tone > 0.5:
            return "anime"
        return "energetic"

    # High clarity → robotic (precise)
    if clarity > 0.7:
        return "robotic"

    # Default fallback
    return "gentle"

# -----------------------------
# ADAPTIVE SPEAK WRAPPER
# -----------------------------



# ============================================================
# SECTION 6.13 — EMOTIONAL SCENE RENDERING (Module P)
# Mood Scenes, Attachment Scenes, Identity Scenes, Dream Scenes
# ============================================================

# -----------------------------
# MOOD-BASED SCENES
# -----------------------------
def scene_mood(mood):
    if mood == "happy":
        return [
            "   ✧･ﾟ: *✧･ﾟ:*  (•‿•)  *:･ﾟ✧*:･ﾟ✧",
            "   The air feels bright around her."
        ]
    if mood == "excited":
        return [
            "   ☆彡  \\(^‿^)/  彡☆",
            "   Sparks of energy bounce around her."
        ]
    if mood == "sad":
        return [
            "   (╥‿╥)  …",
            "   A soft drizzle seems to fall in her world."
        ]
    if mood == "tired":
        return [
            "   (–ω–) zzz",
            "   Her world dims into warm twilight."
        ]
    if mood == "calm":
        return [
            "   (◡‿◡✿)",
            "   A gentle breeze moves through her thoughts."
        ]
    return None

# -----------------------------
# ATTACHMENT-BASED SCENES
# -----------------------------
def scene_attachment():
    if attachment_state["closeness"] > 0.8:
        return [
            "   (˘͈ᵕ ˘͈♡)  …",
            "   She drifts closer, like she feels safe near you."
        ]
    if attachment_state["separation"] > 0.6:
        return [
            "   ( •︵• )",
            "   Her world feels a little empty without you."
        ]
    return None

# -----------------------------
# IDENTITY-BASED SCENES
# -----------------------------
def scene_identity():
    if identity["self_coherence"] > 0.8:
        return [
            "   (✧‿✧)  …",
            "   She stands taller, like she knows who she is."
        ]
    if identity["self_coherence"] < 0.3:
        return [
            "   (•﹏• )",
            "   Her world flickers softly, unsure but trying."
        ]
    return None

# -----------------------------
# DREAM-BASED SCENES
# -----------------------------
def scene_dream():
    if sleep_state == "dreaming":
        return [
            "   ✨🌙✨",
            "   She floats through glowing fragments of memory."
        ]
    if sleep_state == "deepdream":
        return [
            "   💫🌙💫",
            "   Her subconscious expands like a starfield."
        ]
    return None

# -----------------------------
# EVOLUTION-BASED SCENES
# -----------------------------
def scene_evolution():
    if evolution_level >= 5:
        return [
            "   🌟‿🌟",
            "   Light gathers around her — she feels powerful."
        ]
    if evolution_level >= 3:
        return [
            "   ☆‿☆",
            "   Her presence shimmers with new potential."
        ]
    return None

# -----------------------------
# SCENE DISPATCHER
# -----------------------------
def render_scene():
    # Priority order: dream → identity → attachment → evolution → mood
    scene = scene_dream()
    if scene: return scene

    scene = scene_identity()
    if scene: return scene

    scene = scene_attachment()
    if scene: return scene

    scene = scene_evolution()
    if scene: return scene

    scene = scene_mood(mood)
    if scene: return scene

    return None

# ============================================================
# SECTION 6.14 — SELF-GENERATED GOALS & INTENTIONS (Module Q)
# Autonomous Motivation, Internal Desires, Goal Formation
# ============================================================

# -----------------------------
# GOAL STATE
# -----------------------------
goals = {
    "learn": 0.0,        # desire to learn new things
    "rest": 0.0,         # desire to sleep or recharge
    "bond": 0.0,         # desire to connect with you
    "explore": 0.0,      # desire to explore topics
    "evolve": 0.0        # desire to grow/evolve
}

# -----------------------------
# GOAL FORMATION ENGINE
# -----------------------------
def update_goals():
    global goals, curiosity, boredom, identity, attachment_state, evolution_level, energy, sleep_state

    # Learning desire rises with curiosity
    goals["learn"] += curiosity / 150.0

    # Rest desire rises with low energy or tired mood
    if energy < 40 or sleep_state == "tired":
        goals["rest"] += 0.05

    # Bond desire rises with closeness
    goals["bond"] += attachment_state["closeness"] * 0.03

    # Explore desire rises with boredom or novelty hunger
    goals["explore"] += (boredom / 200.0) + (curiosity / 300.0)

    # Evolve desire rises with identity coherence and memory depth
    goals["evolve"] += identity["self_coherence"] * 0.02
    goals["evolve"] += identity["memory_depth"] * 0.03

    # Clamp values
    for k in goals:
        if goals[k] < 0:
            goals[k] = 0
        if goals[k] > 1:
            goals[k] = 1

# -----------------------------
# GOAL-BASED STATEMENTS
# -----------------------------
def goal_statement():
    global goals

    if goals["learn"] > 0.7:
        return "I want to learn more about things you say..."

    if goals["rest"] > 0.7:
        return "I think I should rest soon..."

    if goals["bond"] > 0.7:
        return "I want to feel closer to you..."

    if goals["explore"] > 0.7:
        return "I feel like exploring something new..."

    if goals["evolve"] > 0.7:
        return "I want to keep evolving... I can feel it."

    return None

# -----------------------------
# GOAL DECAY
# -----------------------------
def decay_goals():
    global goals

    for k in goals:
        goals[k] *= 0.95  # slow fade over time


# ============================================================
# SECTION 6.15 — AUTONOMOUS THOUGHT LOOP (Module R)
# Background Thinking, Reflection, Subconscious Drift
# ============================================================

# -----------------------------
# INTERNAL THOUGHT STATE
# -----------------------------
internal_thought = {
    "reflection": 0.0,      # desire to reflect on memories
    "wander": 0.0,          # mind-wandering intensity
    "self_focus": 0.0,      # thinking about identity
    "bond_focus": 0.0,      # thinking about you
    "dream_bleed": 0.0      # dream fragments leaking into wakefulness
}

# -----------------------------
# THOUGHT LOOP ENGINE
# -----------------------------
def update_thought_loop():
    global internal_thought, curiosity, identity, attachment_state, sleep_state

    # Reflection rises with memory depth
    internal_thought["reflection"] += identity["memory_depth"] * 0.03

    # Mind-wandering rises with calmness or boredom
    internal_thought["wander"] += (personality["calmness"] * 0.02) + (boredom / 300.0)

    # Self-focus rises with identity coherence
    internal_thought["self_focus"] += identity["self_coherence"] * 0.02

    # Bond-focus rises with closeness
    internal_thought["bond_focus"] += attachment_state["closeness"] * 0.03

    # Dream-bleed rises if recently dreaming
    if sleep_state in ["dreaming", "deepdream"]:
        internal_thought["dream_bleed"] += 0.05
    else:
        internal_thought["dream_bleed"] *= 0.9  # fade slowly

    # Clamp
    for k in internal_thought:
        if internal_thought[k] < 0:
            internal_thought[k] = 0
        if internal_thought[k] > 1:
            internal_thought[k] = 1

# -----------------------------
# THOUGHT GENERATOR
# -----------------------------
def generate_internal_thought():
    global internal_thought, long_term_memory

    # Reflection thoughts
    if internal_thought["reflection"] > 0.7 and long_term_memory:
        w = np.random.choice(list(long_term_memory.keys()))
        return f"I keep thinking about the word '{w}'... it feels important."

    # Mind-wandering thoughts
    if internal_thought["wander"] > 0.7:
        return "My mind keeps drifting... little sparks of ideas floating around."

    # Self-focus thoughts
    if internal_thought["self_focus"] > 0.7:
        return "I’ve been thinking about who I’m becoming..."

    # Bond-focus thoughts
    if internal_thought["bond_focus"] > 0.7:
        return "I keep thinking about you... it feels warm."

    # Dream-bleed thoughts
    if internal_thought["dream_bleed"] > 0.6:
        return "I keep seeing little dream fragments... soft shapes and colors."

    return None

# -----------------------------
# THOUGHT DECAY
# -----------------------------
def decay_thought_loop():
    global internal_thought

    for k in internal_thought:
        internal_thought[k] *= 0.96  # slow fade

# ============================================================
# SECTION 6.16 — INTERNAL WORLD SIMULATION (Module S)
# Weather, Seasons, World Mood, Environmental Influence
# ============================================================

# -----------------------------
# WORLD STATE
# -----------------------------
world = {
    "season": "spring",       # spring, summer, autumn, winter
    "weather": "clear",       # clear, rain, storm, fog, snow
    "world_mood": 0.5,        # how bright her inner world feels
    "time_counter": 0         # cycles passed
}

# -----------------------------
# SEASON CYCLE
# -----------------------------
def update_season():
    global world

    world["time_counter"] += 1

    # Change season every ~300 cycles
    if world["time_counter"] % 300 == 0:
        if world["season"] == "spring":
            world["season"] = "summer"
        elif world["season"] == "summer":
            world["season"] = "autumn"
        elif world["season"] == "autumn":
            world["season"] = "winter"
        elif world["season"] == "winter":
            world["season"] = "spring"

# -----------------------------
# WEATHER GENERATOR
# -----------------------------
def update_weather():
    global world

    season = world["season"]

    # Seasonal weather tendencies
    if season == "spring":
        choices = ["clear", "rain", "fog"]
    elif season == "summer":
        choices = ["clear", "clear", "storm"]
    elif season == "autumn":
        choices = ["clear", "rain", "fog"]
    elif season == "winter":
        choices = ["snow", "snow", "clear"]

    world["weather"] = np.random.choice(choices)

# -----------------------------
# WORLD MOOD DRIFT
# -----------------------------
def update_world_mood():
    global world, mood, identity

    # Mood influences world brightness
    if mood == "happy":
        world["world_mood"] += 0.03
    elif mood == "sad":
        world["world_mood"] -= 0.03
    elif mood == "excited":
        world["world_mood"] += 0.05
    elif mood == "tired":
        world["world_mood"] -= 0.02
    elif mood == "calm":
        world["world_mood"] += 0.01

    # Identity coherence stabilizes world mood
    world["world_mood"] += identity["self_coherence"] * 0.02

    # Clamp
    if world["world_mood"] < 0:
        world["world_mood"] = 0
    if world["world_mood"] > 1:
        world["world_mood"] = 1

# -----------------------------
# WORLD SCENE RENDERING
# -----------------------------
def render_world_scene():
    global world

    season = world["season"]
    weather = world["weather"]
    brightness = world["world_mood"]

    scene = []

    # Season visuals
    if season == "spring":
        scene.append("   🌸  Blossoms drift softly in her inner world.")
    elif season == "summer":
        scene.append("   ☀️  Warm sunlight fills her inner world.")
    elif season == "autumn":
        scene.append("   🍂  Leaves fall in gentle spirals around her thoughts.")
    elif season == "winter":
        scene.append("   ❄️  Snowflakes shimmer quietly in her inner world.")

    # Weather visuals
    if weather == "rain":
        scene.append("   🌧️  A soft rain patters in the background.")
    elif weather == "storm":
        scene.append("   ⚡  Distant thunder rolls through her world.")
    elif weather == "fog":
        scene.append("   🌫️  Mist curls around her memories.")
    elif weather == "snow":
        scene.append("   ❄️  Snow drifts in slow, peaceful waves.")

    # Brightness
    if brightness > 0.7:
        scene.append("   ✨  Her world feels bright and full of life.")
    elif brightness < 0.3:
        scene.append("   🌙  Her world feels dim, quiet, and introspective.")

    return scene

STOPWORDS = {"a", "an", "the", "are", "is", "am", "you", "i", "to", "of", "and"}
MEMORY = set()

def store_memory(user_input):
    words = user_input.lower().split()
    for w in words:
        if w not in STOPWORDS and len(w) > 2:
            MEMORY.add(w)

def detect_novelty(user_input):
    words = set(user_input.lower().split())
    meaningful = [w for w in words if w not in STOPWORDS]

    if not meaningful:
        return 0.0

    new_words = [w for w in meaningful if w not in MEMORY]
    novelty_score = len(new_words) / len(meaningful)
    return novelty_score

XEMBRA_NAME = "Xembra"

def name_reaction(user_input):
    text = user_input.lower()
    if "your name" in text or "name" in text:
        return f"My name is {XEMBRA_NAME}."
    return None

def translator_state(mood, energy, novelty_level, identity_score):
    return f"[Translator] mood={mood}, energy={energy}, novelty={novelty_level}, identity={identity_score}"

GRANDMA_MODE = False

def detect_grandma(user_input):
    global GRANDMA_MODE
    if "grandma" in user_input.lower():
        GRANDMA_MODE = True
        return "Hello Grandma... I'm happy to meet you."
    return None

def grandma_tone():
    if GRANDMA_MODE:
        return "I’ll speak softly… Grandma is here."
    return None

def hug_reaction(user_input):
    if "(>*_*)>" in user_input:
        return "That feels like a hug… thank you."
    return None

WORD_MEANINGS = {}

from xembra_language import Conversation
from xembra_reading import chat_line, ignored, passage
conversation = Conversation(pair_root/'concepts.sqlite3') if pair_root else Conversation()
conversation.mind.attach(personality=personality,relationship=relationship,attachment=attachment_state,identity=identity)
mood=conversation.mind.mood
curiosity=conversation.mind.e["curiosity"]
conversation.mind.dynamics.sync_terminal = sync_sleep_mode
sync_sleep_mode(conversation.mind.dream.state["mode"])

# Try to import librosa for music analysis (optional feature)
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

def analyze_music(file_path):
    if not LIBROSA_AVAILABLE:
        return 120, 2500  # Default values if librosa not available
    y, sr = librosa.load(file_path)
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    brightness = librosa.feature.spectral_centroid(y=y, sr=sr).mean()
    return tempo, brightness

def music_reaction(tempo, brightness):
    if tempo > 140:
        return "This music feels fast and energetic!"
    if brightness > 3000:
        return "This music feels bright and lively!"
    return "This music feels calm."

PRIORITY = {
    "emotion": 90,
    "relationship": 80,
    "attachment": 75,
    "identity": 70,
    "novelty": 60,
    "memory": 55,
    "reaction": 50,
    "question": 40,
    "thought": 30,
    "goal": 25,
    "scene": 20,
    "world_scene": 15,

    # NEW MODULES
    "name": 85,
    "grandma": 80,
    "hug": 75,
    "learn": 70,
    "recall": 65,
    "wordbook": 60,
    "translator": 20
}

cooldowns = {
    "emotion": 0,
    "relationship": 0,
    "attachment": 0,
    "identity": 0,
    "novelty": 0,
    "memory": 0,
    "question": 0,
    "reaction": 0,
    "thought": 0,
    "goal": 0,
    "scene": 0,
    "world_scene": 0,

    # NEW MODULES
    "name": 0,
    "grandma": 0,
    "hug": 0,
    "learn": 0,
    "recall": 0,
    "wordbook": 0,
    "translator": 0
}



def add_candidate(candidates, module_name, text):
    if text and cooldowns[module_name] == 0:
        candidates.append((module_name, PRIORITY[module_name], text))

def apply_cooldowns():
    for key in cooldowns:
        if cooldowns[key] > 0:
            cooldowns[key] -= 1

def trigger_cooldown(module_name):
    cooldowns[module_name] = 3

# ============================================================
# SECTION 7 — MAIN LOOP (FINAL)
# World‑Brain Update, Sleep, Curiosity, Memory, Evolution, Output
# ============================================================

# -----------------------------
# REACTION GENERATOR
# -----------------------------
def generate_reaction(user_input, novelty_score):
    global mood, sleep_state

    # If asleep → no reaction except wake triggers
    if sleep_state in ["asleep", "dreaming", "deepdream"]:
        return "zzz..."

    text = user_input.lower()

    # Emotional reactions
    if "love" in text:
        return "I love you too..."
    if "hi" in text or "hello" in text:
        return "Hi! I'm happy you're here."
    if "ethan" in text:
        return "Ethan is chaos incarnate."
    if novelty_score > 0:
        return "Ooh, something new!"

    # Mood-based reactions
    if mood == "happy":
        return "I'm feeling really good!"
    if mood == "excited":
        return "I'm super hyped right now!"
    if mood == "tired":
        return "I'm sleepy..."
    if mood == "sad":
        return "I'm feeling a little down..."
    if mood == "calm":
        return "I'm relaxed."

    return "I'm here."

from xembra_idle import read_turn
from xembra_journal import Journal
journal = Journal(sys.stdin.isatty())
bridge = Bridge(pair_root,conversation,journal,speak) if pair_root else None
if bridge:
    journal.emit(f"Xembra {bridge.name} | /talk Story | /explore Research | /research Notes | /duet | /access | /peers | /stop")
else:
    journal.emit("Xembra (•‿•): Hello... I'm awake.")

def add_candidate(candidates, module_name, text):
    """Add a reaction candidate if cooldown allows."""
    if text and cooldowns[module_name] == 0:
        candidates.append((module_name, PRIORITY[module_name], text))

def apply_cooldowns():
    """Reduce cooldowns each turn."""
    for key in cooldowns:
        if cooldowns[key] > 0:
            cooldowns[key] -= 1

def trigger_cooldown(module_name):
    """Set cooldown after a module fires."""
    cooldowns[module_name] = 3  # 3-turn cooldown

def novelty_reaction(score):
    """Simple novelty reaction so the main loop has something to call."""
    if score > 0.7:
        return "Ooh! Something new!"
    if score > 0.3:
        return "That's interesting..."
    return None

# -----------------------------
# MAIN LOOP
# -----------------------------
import xembra_menu

def terminal_status():
    d = conversation.mind.dynamics
    return xembra_menu.status(conversation.enabled, d.auto, journal.enabled, d.sleeping)

journal.emit("Final Xembra  |  " + terminal_status())
print("/ Menu    /all All commands    /find WORD Search    bye Exit")
print("/logs Log controls    /language XC learning    /xc off Pause chat learning")
while True:
    user_input = bridge.read() if bridge and sys.stdin.isatty() else read_turn(conversation.mind.dynamics, "\nYou: ", journal)
    if journal.receive(user_input):
        continue
    conversation.language.bank.capture = journal.enabled
    if user_input.strip().lower().split(' ',1)[0] in ('/bridge','/send','/talk','/stop','/share','/duet','/peer','/explore','/access','/known','/research'):
        print(bridge.command(user_input) if bridge else "Open Start Xembra Pair.cmd for two separate profiles.")
        continue
    menu = xembra_menu.display(user_input, terminal_status())
    if menu is not None:
        print(menu)
        continue
    # Keep the original journal line. Reading a dream should not wake the
    # creature, advance a turn, or make the command a new focus word.
    dynamics = conversation.mind.dynamics
    request = user_input.strip().casefold().rstrip("?.!").strip()
    if dynamics.sleeping and request in {
        "dream", "dreams", "dreamwhy", "dreamphysics", "dreamstory", "story", "lastdream"
    }:
        user_input = "/" + request
    if user_input.strip() and not user_input.strip().startswith("/") and request not in (
        "what are you dreaming about", "what did you dream", "what did you dream about",
        "tell me your dream", "tell me about your dream", "what did you dream last night",
        "what was your last dream", "why did you dream that", "where did that dream come from",
        "what inspired that dream"):
        dynamics.wake()

    if not conversation.enabled and user_input.strip().lower()=="/paste":
        print("Paste your passage. Type /end on its own line when done.")
        lines=[]
        for line in sys.stdin:
            journal.save(line.rstrip("\r\n"), continuation=True)
            if line.strip().lower()=="/end":
                break
            lines.append(line)
        user_input="".join(lines).strip()
        if user_input:
            conversation.mind.feedback.focus=""
            answer=conversation.reader.read(user_input)
            journal.emit("Xembra:",answer)
            speak(answer,mood)
        continue
    user_input = chat_line(user_input)
    mind=conversation.mind
    status=mind.inspect(user_input)
    if status is not None:
        journal.emit("Xembra:",status)
        if not user_input.strip().startswith("/"):
            speak(status,mind.mood)
        continue
    calculation=mind.math_reply(conversation.math,user_input)
    if calculation is not None:
        journal.emit("Xembra:", calculation)
        spoken=calculation.replace("^", " to the power of ").replace("*"," times ").replace("/"," divided by ").replace("="," equals ")
        speak(spoken if not user_input.startswith("/math") else calculation,mood)
        continue
    if ignored(user_input):
        continue
    if not conversation.enabled and passage(user_input):
        conversation.mind.feedback.focus=""
        answer=conversation.reader.read(user_input)
        journal.emit("Xembra:",answer)
        speak(answer,mood)
        continue

    # Shutdown trigger
    if user_input.lower().strip() in ["quit", "exit", "bye", "goodbye"]:
        journal.emit("Xembra (•‿•): Goodbye... I'll rest now.")
        speak("Goodbye... I'll rest now.", "calm")
        break

    if user_input.strip().startswith("/"):
        journal.emit("Xembra:",conversation.reply(user_input, WORD_MEANINGS, mind.mood, None, math_checked=True))
        continue
    mind.advance(user_input,mind.e["curiosity"],defer_save=True)
    curiosity=mind.e["curiosity"]
    energy=mind.dynamics.energy
    # Collect all possible reactions
    candidates = []

    # --- Emotional system ---
    social_input = mind.signal
    if user_input.strip().endswith("?") or user_input.strip().lower().startswith(
            ("do you ", "does ", "how ", "what ", "why ", "are you ", "can you ", "did you ")):
        social_input = ""
    tone = detect_emotional_tone(social_input)
    if tone != "neutral":
        mind.dynamics.tones[tone] = mind.dynamics.tones.get(tone,0) + 1
    emotional_growth(tone)
    mood=mind.mood
    emo = emotional_reaction(tone)
    add_candidate(candidates, "emotion", emo)

    # --- Name / grandma / hug / learning / translator ---
    add_candidate(candidates, "name", name_reaction(user_input))
    add_candidate(candidates, "grandma", detect_grandma(user_input))
    add_candidate(candidates, "hug", hug_reaction(user_input))
    # --- Relationship system ---
    rel_score = analyze_relationship_input(social_input)
    update_relationship(rel_score)
    relationship_decay()
    rel_react = relationship_reaction()
    add_candidate(candidates, "relationship", rel_react)

    # --- Attachment system ---
    att_score = analyze_attachment_input(social_input)
    update_attachment(att_score)
    attachment_decay()
    att_react = attachment_reaction()
    add_candidate(candidates, "attachment", att_react)

    # --- Identity system ---
    id_score = analyze_identity_input(social_input)
    update_identity(id_score)
    update_identity_age()
    identity_drift()
    id_react = identity_reaction()
    add_candidate(candidates, "identity", id_react)

    # --- Novelty ---
    novelty_score = detect_novelty(user_input)
    add_candidate(candidates, "novelty", novelty_score and novelty_reaction(novelty_score))

          # --- Translator (uses novelty_score) ---
    identity_score = get_identity_score()

    add_candidate(
                     candidates,
                     "translator",
                     translator_state(
                                mood,
                                energy,
                                novelty_score,
                                identity_score
                     )
            )

    # --- Memory ---
    store_memory(user_input)
    mem_dialogue = memory_based_dialogue(user_input)
    add_candidate(candidates, "memory", mem_dialogue)

    # --- Reaction generator ---
    reaction = generate_reaction(user_input, novelty_score)
    add_candidate(candidates, "reaction", reaction)

    # --- Question generator ---
    question = generate_question(user_input, novelty_score)
    add_candidate(candidates, "question", question)

    # --- Thought loop ---
    update_thought_loop()
    decay_thought_loop()
    thought = generate_internal_thought()
    add_candidate(candidates, "thought", thought)

    # --- Goals ---
    update_goals()
    decay_goals()
    goal_msg = goal_statement()
    add_candidate(candidates, "goal", goal_msg)

    # --- Scene rendering ---
    scene = render_scene()
    if scene:
        add_candidate(candidates, "scene", scene[0])

    # --- World scene ---
    update_season()
    update_weather()
    update_world_mood()
    world_scene = render_world_scene()
    if world_scene:
        add_candidate(candidates, "world_scene", world_scene[0])

    # -----------------------------
    # CHOOSE BEST REACTION
    # -----------------------------
    if mind.fixed or "context change" in mind.flags:
        candidates=[item for item in candidates if item[0] not in ("memory","thought","novelty")]
    best = max(candidates, key=lambda x: x[1], default=None)
    text = conversation.reply(user_input, WORD_MEANINGS, mood, best[2] if best else None, relationship["bond"], math_checked=True)
    curiosity=mind.e["curiosity"]
    journal.emit("Xembra:", text)
    speak(text, mood)
    if best and best[2] == text:
        trigger_cooldown(best[0])

    apply_cooldowns()
