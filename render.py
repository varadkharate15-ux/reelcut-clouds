import os, sys, re, json, math, time, random, datetime, wave, array, base64, asyncio, subprocess, urllib.request, urllib.error
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

OUT_DIR = "exports"
WORK_DIR = "ai_work"
FLOW_CLIPS_DIR = "flow_clips"
HISTORY_FILE = "posted_history.json"
CUSTOM_BGM_FILES = ("bgm.mp3", "bgm.wav", "bgm.m4a", "music.mp3", "sound.mp3")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

W, H, FPS = 720, 1280, 24

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
VIRAL_SLOTS_IST = [
    (9, 2, "Morning Scroll Peak (9:02 AM IST)"),
    (13, 2, "Afternoon Lunch Peak (1:02 PM IST)"),
    (18, 2, "Evening Break Peak (6:02 PM IST)"),
    (20, 2, "Prime Viral Peak #1 (8:02 PM IST)"),
    (21, 32, "Dinner & Night Binge Peak (9:32 PM IST)"),
]

ENGINEERING_TOPIC_SEEDS = [
    "Why Jet Engine Turbine Blades Don't Melt Inside 2,000C Fire (Single-Crystal Film Cooling)",
    "How 500-Ton Commercial Airplanes Survive Direct Lightning Strikes at 35,000 Feet",
    "Why Indian Railways 25,000V Overhead Wires Don't Electrocute Passengers in Heavy Monsoon Rain",
    "How Deep-Sea Submarines Survive Crushing 400-Bar Ocean Pressure Without Imploding",
    "How Giant Concrete Dam Tainter Radial Gates Hold Back Billions of Liters of Water Without Breaking",
    "Why Train Wheels Have Zero Tires Yet Grip Smooth Steel Rails While Pulling 5,000 Tons",
    "How High-Speed Elevators in 100-Floor Skyscrapers Stop Automatically If Every Steel Cable Snaps",
    "How Burj Khalifa Survives 150 km/h Desert Wind Without Swaying or Cracking",
    "Why Giant Container Ships Don't Flip Over in 20-Meter Ocean Storm Waves (Ballast & Metacentric Height)",
    "How Space Rocket Nozzles Survive 3,300C Exhaust Without Vaporizing (Regenerative Fuel Cooling)",
    "Why Railway Tracks Don't Snap or Buckle in 50C Indian Summer Heat (Continuous Welded Rail Stress)",
    "How Underwater Tunnels Are Dug Below Deep Rivers Without Flooding (Earth Pressure Balance TBM)",
    "How 4,00,000V High-Voltage Transmission Lines Are Repaired Live By Helicopter Engineers Without Getting Shocked",
    "Why Airplane Tires Don't Burst When 400 Tons Slam Into Concrete Runway at 280 km/h",
    "How Nuclear Reactor Cooling Towers & Control Rods Prevent Meltdown Even During Total Blackout",
    "How Suspension Bridge Steel Cables Carry Thousands of Trucks Without Snapping in Storms",
]

CUTAWAY_TEMPLATES = [
    "split_vs_comparison",
    "micro_atomic_zoom",
    "force_stress_heatmap",
    "analog_gauge_dashboard",
    "train_ohe_cutaway",
    "ceramic_insulator_arc",
    "jet_turbine_cross_section",
    "submarine_pressure_hull",
    "dam_radial_spillway",
    "high_voltage_tower_grid",
    "aircraft_wing_airflow",
    "gearbox_hydraulic_cutaway",
    "suspension_bridge_vectors",
    "reactor_cooling_loop",
    "tunnel_shield_cutter",
    "electric_transformer_coil",
    "ship_propeller_hull",
    "water_tank_pipe_analogy",
    "pressure_cooker_valve",
    "bird_single_wire",
    "bird_wing_short_circuit",
    "failsafe_circuit_breaker",
]

NICHE_PROFILES = {
    "viral_engineering_hindi": {
        "label": "Mega-Engineering & Impossible Machine Mysteries (Hindi)",
        "prompt_focus": "Mind-blowing real-world mega-engineering paradoxes in Trains, Airplanes, Submarines, Mega Dams, Rockets, Skyscrapers, Power Grids, and Bridges.",
        "tags": "#shorts #engineering #science #hindifacts #technology #reels",
        "tone": "enthusiastic, curious friend revealing mind-blowing real engineering secrets in crisp conversational Hindi",
    },
    "dark_psychology_hindi": {
        "label": "Dark Psychology & Mind Tricks (Hindi)",
        "prompt_focus": "Jaw-dropping Hindi dark psychology tricks: spotting fake friends, reading body language, triangle gaze, silent dominance, manipulation defense, or making someone miss you.",
        "tags": "#shorts #psychology #darkpsychology #mindfacts #reels",
        "tone": "cinematic, suspenseful, sharp conversational Hindi",
    },
    "human_mind_facts_hindi": {
        "label": "Relatable Human Brain & Daily Psychology (Hindi)",
        "prompt_focus": "Addictive everyday brain mysteries: why we laugh in serious moments, why 3 AM thoughts hit harder, deja vu secrets, or why people mirror body language.",
        "tags": "#shorts #mindfacts #psychologyfacts #hindifacts #viral",
        "tone": "curious, relatable, crystal-clear conversational Hindi",
    },
    "scary_mysteries_hindi": {
        "label": "Creepy Science & Unsolved Mysteries (Hindi)",
        "prompt_focus": "Chilling real scientific experiments, eerie engineering glitches, deep-sea mysteries, or dark true mysteries.",
        "tags": "#shorts #mystery #science #hindifacts #viral",
        "tone": "goosebumps-inducing, intense thriller storytelling",
    },
}

_CACHED_TEXT_MODELS = None
_CACHED_TTS_MODELS = None
_YT_ACCESS_TOKEN = None
_FONT_CACHE = {}

UA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
}

def log(msg):
    print(msg, flush=True)

def load_history():
    if os.path.isfile(HISTORY_FILE):
        try:
            d = json.loads(open(HISTORY_FILE, "r", encoding="utf-8").read())
            if isinstance(d, dict):
                d.setdefault("topics", [])
                return d
        except Exception:
            pass
    return {"topics": []}

def save_history(hist):
    hist["topics"] = hist.get("topics", [])[-120:]
    open(HISTORY_FILE, "w", encoding="utf-8").write(json.dumps(hist, indent=2, ensure_ascii=False))

def pick_fresh_engineering_seed(past_topics):
    past_low = " ".join(str(x).lower() for x in (past_topics or []))
    fresh = []
    for seed in ENGINEERING_TOPIC_SEEDS:
        kws = [w for w in re.sub(r"[^a-z0-9\s]", " ", seed.lower()).split() if len(w) >= 5 and w not in ("giant", "heavy", "without", "inside", "survive", "steel", "indian", "water", "power")]
        overlap = sum(1 for k in kws[:4] if k in past_low)
        if overlap == 0:
            fresh.append(seed)
    pool = fresh if fresh else ENGINEERING_TOPIC_SEEDS
    return random.choice(pool)

def get_font(size, mono=False):
    key = (size, mono)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"]
        if mono else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
    )
    for p in paths:
        if os.path.isfile(p):
            f = ImageFont.truetype(p, size)
            _FONT_CACHE[key] = f
            return f
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f

_DEV_CONS = {
    "क":"k","ख":"kh","ग":"g","घ":"gh","ङ":"ng","च":"ch","छ":"chh","ज":"j","झ":"jh","ञ":"ny",
    "ट":"t","ठ":"th","ड":"d","ढ":"dh","ण":"n","त":"t","थ":"th","द":"d","ध":"dh","न":"n",
    "प":"p","फ":"ph","ब":"b","भ":"bh","म":"m","य":"y","र":"r","ल":"l","व":"v","श":"sh",
    "ष":"sh","स":"s","ह":"h","क़":"q","ख़":"kh","ग़":"gh","ज़":"z","ड़":"r","ढ़":"rh","फ़":"f",
}
_DEV_VOW = {
    "अ":"a","आ":"aa","इ":"i","ई":"ee","उ":"u","ऊ":"oo","ऋ":"ri","ए":"e","ऐ":"ai","ओ":"o","औ":"au",
    "ऑ":"o","ॲ":"a",
}
_DEV_MATRA = {
    "ा":"a","ि":"i","ी":"ee","ु":"u","ू":"oo","ृ":"ri","े":"e","ै":"ai","ो":"o","ौ":"au",
    "ॉ":"o","ॅ":"a","ं":"n","ँ":"n","ः":"h","्":"",
}
_DEV_DIGITS = str.maketrans("०१२३४५६७८९।", "0123456789.")

def sanitize_ascii(text):
    if not text:
        return ""
    s = str(text).translate(_DEV_DIGITS)
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch in _DEV_CONS:
            base = _DEV_CONS[ch]
            nxt = s[i + 1] if i + 1 < n else ""
            if nxt in _DEV_MATRA:
                out.append(base + _DEV_MATRA[nxt])
                i += 2
            elif nxt == "़" and (ch + nxt) in _DEV_CONS:
                base2 = _DEV_CONS[ch + nxt]
                nxt2 = s[i + 2] if i + 2 < n else ""
                if nxt2 in _DEV_MATRA:
                    out.append(base2 + _DEV_MATRA[nxt2])
                    i += 3
                else:
                    out.append(base2 + ("a" if nxt2 in _DEV_CONS else ""))
                    i += 2
            else:
                out.append(base + ("a" if nxt in _DEV_CONS else ""))
                i += 1
        elif ch in _DEV_VOW:
            out.append(_DEV_VOW[ch])
            i += 1
        elif ch in _DEV_MATRA:
            out.append(_DEV_MATRA[ch])
            i += 1
        elif 32 <= ord(ch) <= 126:
            out.append(ch)
            i += 1
        else:
            out.append(" ")
            i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()

# ================= STEP 1: GEMINI SCRIPT & UNIQUE MULTI-VIEW CUTAWAY DIRECTOR =================

def discover_gemini_models(api_key):
    global _CACHED_TEXT_MODELS, _CACHED_TTS_MODELS
    if _CACHED_TEXT_MODELS is not None:
        return _CACHED_TEXT_MODELS

    preferred = [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.8-flash",
        "gemini-3.0-flash-lite",
        "gemini-3.0-flash",
    ]
    lite_found, normal_found, tts_found = [], [], []
    try:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            nl = name.lower()
            if "generateContent" not in methods:
                continue
            if "tts" in nl and "pro" not in nl:
                tts_found.append(name)
                continue
            if "flash" not in nl:
                continue
            if any(bad in nl for bad in ("tts", "audio", "embedding", "live", "image", "omni", "2.5", "2.0", "1.5", "1.0")):
                continue
            (lite_found if "lite" in nl else normal_found).append(name)
        lite_found.sort(reverse=True)
        normal_found.sort(reverse=True)
        tts_found.sort(reverse=True)
    except Exception as e:
        log(f"Model discovery note: {e}")

    ordered = []
    for m in preferred + lite_found + normal_found:
        if m not in ordered:
            ordered.append(m)
    _CACHED_TEXT_MODELS = ordered[:8]
    _CACHED_TTS_MODELS = tts_found[:3]
    log(f"Gemini Script Models: {_CACHED_TEXT_MODELS}")
    if _CACHED_TTS_MODELS:
        log(f"Gemini TTS Models: {_CACHED_TTS_MODELS}")
    return _CACHED_TEXT_MODELS

def generate_viral_script(niche_key, custom_topic, past_topics, target_sec=120):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing! GitHub Secrets madhe GEMINI_API_KEY add kara.")

    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["viral_engineering_hindi"])
    avoid_list = ", ".join(past_topics[-25:]) if past_topics else "None"
    is_eng = (niche_key == "viral_engineering_hindi")

    num_scenes = max(8, min(10, int(round(target_sec / 12.0))))
    total_words_min = int(target_sec * 2.35)
    total_words_max = int(target_sec * 2.65)
    words_per_scene = max(22, int(round((total_words_min + total_words_max) / (2.0 * num_scenes))))

    if custom_topic:
        chosen_topic_rule = f'Use this exact topic: "{custom_topic}"'
    elif is_eng:
        seed_topic = pick_fresh_engineering_seed(past_topics)
        log(f"  -> Auto-Selected Fresh Engineering Topic: {seed_topic}")
        chosen_topic_rule = f'Build this entire video around this FRESH topic: "{seed_topic}". NEVER repeat past topics: [{avoid_list}].'
    else:
        chosen_topic_rule = f"Invent 1 FRESH, ultra-viral topic in: {prof['prompt_focus']}. NEVER repeat: [{avoid_list}]."

    template_guide = """EXACT VISUAL-TO-NARRATION MATCHING GUIDE — CRITICAL RULE: EVERY SCENE MUST USE A DIFFERENT "visual_template" (ZERO REPEATS IN THE SAME VIDEO!):
   - "split_vs_comparison": Side-by-side animated comparison meters (e.g. Myth vs Reality, High vs Low Resistance, Melting Point vs Core Heat).
   - "micro_atomic_zoom": Circular microscope / X-ray lens zoom showing flowing electrons, cooling micro-channels, or metal crystal atoms in motion.
   - "force_stress_heatmap": Live thermal/stress beam heatmap flexing under extreme pressure/temperature with animated color gradient bar.
   - "analog_gauge_dashboard": Dual industrial cockpit/substation dial gauges (Pressure/Temp/Voltage needles oscillating + live waveform).
   - "water_tank_pipe_analogy": Overhead water tank + valve + pipe flow analogy.
   - "pressure_cooker_valve": Indian steel pressure cooker + rising steam & whistle valve analogy.
   - "train_ohe_cutaway": Electric locomotive + pantograph + 25kV wire + rain + rail earthing.
   - "ceramic_insulator_arc": Ribbed porcelain insulator shedding rainwater & blocking arc.
   - "jet_turbine_cross_section": Cutaway turbofan jet engine + spinning blades + 2,000C combustion airflow.
   - "submarine_pressure_hull": Double-hull submarine cross-section + inward deep-sea pressure arrows + sonar.
   - "dam_radial_spillway": Concrete mega dam + surging water + curved Tainter radial gate.
   - "high_voltage_tower_grid": 4,00,000V transmission tower + 3-phase glowing lines.
   - "aircraft_wing_airflow": Airplane wing airfoil + laminar airflow + lift vectors.
   - "gearbox_hydraulic_cutaway": Interlocking precision gears + hydraulic actuator piston.
   - "suspension_bridge_vectors": Suspension bridge towers + parabolic cable + tension load arrows.
   - "reactor_cooling_loop": Thermal core + control rods + closed coolant loop.
   - "tunnel_shield_cutter": Tunnel Boring Machine rotating cutterhead + rock pressure vectors.
   - "electric_transformer_coil": Transformer iron core + copper windings + magnetic flux.
   - "ship_propeller_hull": Ship stern hull + spinning bronze propeller + cavitation bubbles.
   - "bird_single_wire": Bird perched safely on ONE live wire.
   - "bird_wing_short_circuit": Bird wings touching TWO wires with short-circuit arc.
   - "failsafe_circuit_breaker": Millisecond automatic failsafe breaker tripping + wave dropping to zero."""

    arch_rules = f"""STRICT 2-MINUTE ({target_sec} SECONDS) 8-BEAT VIRAL DOCUMENTARY SCRIPT RULES:
1. Write EXACTLY {num_scenes} gripping scenes totaling **{total_words_min} to {total_words_max} Hindi words** (~{words_per_scene} spoken words per scene = ~2 minutes runtime!).
2. Scene 1 (PARADOX HOOK): Start immediately with `"सोचो यार..."` or `"क्या आपने कभी गौर किया है यार..."` + concrete extreme numbers + `"सीधा साइंस तो यही कहेगा कि..."` + impossible question.
3. Scene 2 (MYTH BUSTER): Destroy the wrong guess (`"बहुत से लोग सोचते हैं कि... पर यकीन मानो..."` with disaster chain).
4. Scenes 3-4 (REAL VILLAIN + SECRET WEAPON): Name the real physics danger (`"यहां का असली विलेन है..."`) and reveal the authentic engineering part/mechanism!
5. Scenes 5-7 (DESI ANALOGY + STEP-BY-STEP MECHANISM): Explain using a relatable Indian everyday object (`"ठीक जैसे..."` -> `"ठीक इसी तरह..."`) and break down the internal physics clearly.
6. Scene 8 (MAUT KA TWIST): Drop a deadlier what-if edge case (`"लेकिन यहीं पर छुपा है सबसे खतरनाक मौत का ट्विस्ट... मान लो अगर..."`).
7. Scene 9 (BACKUP FAILSAFE): Reveal the secondary failsafe with crisp numbers.
8. Scene 10 (PAYOFF + CTA): Tie both engineering marvels together + `"ऐसी ही रोमांचक इंजीनियरिंग जानने के लिए सब्सक्राइब ज़रूर करें!"`.
9. STRICT ASCII RULE: "subtitle_hinglish", "top_title", "phase_tag", "metric_value", "metric_label", "callout_1", and "callout_2" MUST contain **ASCII English/Roman letters & digits ONLY** (zero Devanagari, zero emojis)! Keep "top_title" under 20 characters!"""

    visual_rules = f"""{template_guide}
For EVERY scene include crisp HUD fields matching the narration:
- "visual_template": Pick a DIFFERENT template from the 22 options above for EACH scene (mix machine cutaways + "split_vs_comparison" + "micro_atomic_zoom" + "force_stress_heatmap" + "analog_gauge_dashboard" so every single scene looks fresh!).
- "phase_tag": 2-word stage tag (e.g. "01 PARADOX", "02 MYTH", "03 PHYSICS", "04 SECRET", "05 ANALOGY", "08 TWIST", "09 FAILSAFE").
- "metric_value": Bold number (e.g. "2,000 C", "400 BAR", "10 MS TRIP", "100% SAFE").
- "metric_label": Short 2-word unit label (e.g. "CORE HEAT", "HULL LOAD", "CUTOFF TIME").
- "callout_1": Short 2-word CAD label for left/upper component.
- "callout_2": Short 2-word CAD label for right/lower component.
- "theme_mode": "danger" (Red/Amber alert on hook/myth/twist), "safe" (Emerald/Gold on failsafe/payoff), or "blueprint" (Cyan/Gold on physics/analogy).
- "impact_sfx": true on the 3-4 most dramatic scenes, false otherwise."""

    example_json = """{
  "topic_slug": "Jet Turbine 2000C Blade Cooling",
  "top_title": "2,000C JET TURBINE",
  "yt_title": "2,000°C आग में Jet Engine के Blades पिघलते क्यों नहीं? 🔥 #shorts",
  "ig_caption": "लोहा 1,500°C पर पानी बन जाता है, फिर 2,000°C की आग में जेट इंजन कैसे चलता है? 👇",
  "hashtags": "#shorts #engineering #aviation #science #hindifacts",
  "scenes": [
    {
      "visual_template": "jet_turbine_cross_section",
      "phase_tag": "01 PARADOX",
      "metric_value": "2,000 C",
      "metric_label": "CORE FIRE TEMP",
      "callout_1": "TURBINE BLADES",
      "callout_2": "COMBUSTION ZONE",
      "theme_mode": "danger",
      "impact_sfx": true,
      "narration_hindi": "सोचो यार, जेट इंजन के अंदर दो हज़ार डिग्री की आग जल रही है, जहाँ लोहा भी पानी बन जाता है। फिर भी इसके पंखे पिघलकर टूटते क्यों नहीं?",
      "subtitle_hinglish": "Socho yaar, 2,000 degree aag me jet engine ke blades pighalte kyun nahi?"
    }
  ]
}"""

    prompt = f"""You are India's #1 faceless technical cutaway engineering Shorts & Reels director (Real Engineering + Lesics style, 98% retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{chosen_topic_rule}

{arch_rules}

{visual_rules}

Also return:
- "topic_slug": Short unique English topic name (3-6 words).
- "top_title": Clean ALL-CAPS header (MAX 20 chars, e.g. "2,000C JET TURBINE", "400-BAR SUBMARINE").
- "yt_title": Scroll-stopping Hindi/Hinglish YouTube Shorts title (42-68 chars) + 1 emoji + #shorts.
- "ig_caption": 2-line engaging Hinglish caption with a comment-bait question.
- "hashtags": 5 focused hashtags starting with {prof['tags']}.

Return ONLY valid JSON matching this schema:
{example_json}"""

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.85, "responseMimeType": "application/json"},
    }).encode("utf-8")

    for model_name in discover_gemini_models(api_key):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"\{.*\}", txt, re.S)
                if m:
                    obj = json.loads(m.group(0))
                    if isinstance(obj.get("scenes"), list) and len(obj["scenes"]) >= 6:
                        w_cnt = sum(len(str(s.get("narration_hindi", "")).split()) for s in obj["scenes"])
                        log(f"=== STEP 1: MULTI-VIEW CUTAWAY STORYBOARD ({model_name}) -> {obj.get('topic_slug')} ({len(obj['scenes'])} scenes, ~{w_cnt} words) ===")
                        return obj
        except urllib.error.HTTPError as e:
            log(f"Gemini script ({model_name}) HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:180]}")
            if e.code == 429:
                time.sleep(2)
        except Exception as e:
            log(f"Gemini script ({model_name}) error: {e}")

    raise RuntimeError("Gemini script generation failed on all models. Check GEMINI_API_KEY.")

# ================= STEP 2: ORIGINAL GEMINI CHARON VOICE (3-BATCH SMART SYNTHESIS -> ZERO 429!) =================

def apply_studio_voice_fx(in_path, out_wav, voice_style, engine_used):
    is_female = ("female" in voice_style)
    if engine_used == "elevenlabs":
        af = "aresample=44100,highpass=f=75,acompressor=threshold=-16dB:ratio=2.5:attack=10:release=110"
    elif engine_used == "gemini_tts":
        af = (
            "aresample=44100,highpass=f=85,treble=g=2:f=4000,acompressor=threshold=-16dB:ratio=2.8:attack=10:release=110"
            if is_female else
            "aresample=44100,highpass=f=65,bass=g=4:f=115,equalizer=f=420:t=q:w=1.4:g=-2,treble=g=2.5:f=3800,acompressor=threshold=-16dB:ratio=3:attack=8:release=100"
        )
    elif engine_used == "edge_tts":
        if is_female:
            af = "aresample=44100,highpass=f=85,treble=g=2:f=4000,acompressor=threshold=-16dB:ratio=2.8:attack=8:release=110"
        else:
            af = "aresample=44100,asetrate=44100*0.93,aresample=44100,atempo=1.08,highpass=f=65,bass=g=4.5:f=115,equalizer=f=420:t=q:w=1.4:g=-2.5,treble=g=3:f=3800,acompressor=threshold=-16dB:ratio=3:attack=8:release=100"
    else:
        af = "aresample=44100,highpass=f=65,bass=g=5:f=115,treble=g=3:f=3600,acompressor=threshold=-16dB:ratio=3:attack=8:release=100"

    p = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", in_path,
        "-vn", "-ac", "1", "-ar", "44100", "-af", af, out_wav
    ], capture_output=True)
    if p.returncode == 0 and os.path.isfile(out_wav) and os.path.getsize(out_wav) > 1000:
        return out_wav
    return in_path

def read_pcm_mono(path, sr=44100):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    buf = array.array("h")
    if p.returncode == 0 and p.stdout:
        buf.frombytes(p.stdout[:len(p.stdout) - (len(p.stdout) % 2)])
    return buf

def write_pcm_wav(pcm, out_wav, sr=44100):
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

def split_batch_pcm_by_silence(pcm, scene_texts, sr=44100):
    n_sc = len(scene_texts)
    if n_sc <= 1 or len(pcm) < sr:
        return [pcm]

    s0 = 0
    while s0 < len(pcm) and abs(pcm[s0]) < 240:
        s0 += 1
    s1 = len(pcm) - 1
    while s1 > s0 and abs(pcm[s1]) < 240:
        s1 -= 1
    core = pcm[max(0, s0 - 800):min(len(pcm), s1 + 1600)]
    if len(core) < sr * n_sc:
        core = pcm

    weights = [max(5, len(re.sub(r"\s+", "", str(t or "")))) for t in scene_texts]
    total_w = float(sum(weights))

    step = int(sr * 0.04)
    n_bins = max(1, len(core) // step)
    rms_bins = []
    for bi in range(n_bins):
        seg = core[bi * step:(bi + 1) * step:8]
        rms_bins.append(math.sqrt(sum(x * x for x in seg) / len(seg)) if seg else 0.0)

    cuts = [0]
    cum_w = 0.0
    for idx in range(n_sc - 1):
        cum_w += weights[idx]
        target_bin = int((cum_w / total_w) * n_bins)
        win = int(2.0 / 0.04)
        lo = max(cuts[-1] // step + 15, target_bin - win)
        hi = min(n_bins - 15, target_bin + win)
        best_bin = target_bin
        best_score = 1e18
        if hi > lo:
            for b in range(lo, hi):
                local_e = (rms_bins[max(0, b - 1)] + rms_bins[b] + rms_bins[min(n_bins - 1, b + 1)]) / 3.0
                score = local_e + abs(b - target_bin) * 18.0
                if score < best_score:
                    best_score = score
                    best_bin = b
        cuts.append(best_bin * step)
    cuts.append(len(core))

    return [core[cuts[i]:cuts[i + 1]] for i in range(n_sc)]

def synth_one_gemini_tts(text_hindi, voice_style, out_wav):
    if not _CACHED_TTS_MODELS:
        return False
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False
    vname = "Aoede" if "female" in voice_style else "Charon"
    clean_text = str(text_hindi or "").strip()
    if not clean_text:
        return False

    payload = json.dumps({
        "contents": [{"parts": [{"text": clean_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vname}}},
        },
    }).encode("utf-8")

    for attempt in range(3):
        got_429 = False
        for m in _CACHED_TTS_MODELS:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
                    idata = part.get("inlineData") or part.get("inline_data")
                    if idata and idata.get("data"):
                        raw = base64.b64decode(idata["data"])
                        mime = str(idata.get("mimeType") or idata.get("mime_type") or "").lower()
                        if raw[:4] == b"RIFF" or "wav" in mime or "mpeg" in mime or "mp3" in mime:
                            open(out_wav, "wb").write(raw)
                        else:
                            sr_m = re.search(r"rate=(\d+)", mime)
                            pcm_sr = int(sr_m.group(1)) if sr_m else 24000
                            with wave.open(out_wav, "wb") as wf:
                                wf.setnchannels(1)
                                wf.setsampwidth(2)
                                wf.setframerate(pcm_sr)
                                wf.writeframes(raw[:len(raw) - (len(raw) % 2)])
                        if os.path.isfile(out_wav) and os.path.getsize(out_wav) > 2000:
                            return True
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    got_429 = True
                log(f"  -> Gemini TTS ({m}) HTTP {e.code}")
            except Exception as e:
                log(f"  -> Gemini TTS ({m}) note: {str(e)[:80]}")
        if got_429 and attempt < 2:
            wait_s = 25 * (attempt + 1)
            log(f"  -> Gemini TTS RPM cooldown ({wait_s}s) to lock ORIGINAL Charon voice...")
            time.sleep(wait_s)
        else:
            break
    return False

def try_gemini_batched_voice(scenes, voice_style):
    if not _CACHED_TTS_MODELS:
        return None
    n = len(scenes)
    b1 = max(1, n // 3)
    b2 = max(b1 + 1, (2 * n) // 3)
    groups = [g for g in (scenes[:b1], scenes[b1:b2], scenes[b2:]) if g]

    log(f"=== STEP 2: GENERATING ORIGINAL GEMINI CHARON VOICE IN ONLY {len(groups)} SMART BATCHES ===")
    scene_wavs = []
    sc_num = 0
    for gi, grp in enumerate(groups, 1):
        texts = [str(s.get("narration_hindi") or "").strip() for s in grp]
        combined_text = "\n\n... \n\n".join(texts)
        raw_p = os.path.join(WORK_DIR, f"gemini_batch_{gi}.raw.wav")
        fx_p = os.path.join(WORK_DIR, f"gemini_batch_{gi}.fx.wav")
        if not synth_one_gemini_tts(combined_text, voice_style, raw_p):
            log(f"  -> Gemini batch {gi}/{len(groups)} failed.")
            return None
        apply_studio_voice_fx(raw_p, fx_p, voice_style, "gemini_tts")
        pcm = read_pcm_mono(fx_p, sr=44100)
        if len(pcm) < 44100 * len(grp):
            log(f"  -> Gemini batch {gi} audio too short ({len(pcm)/44100:.1f}s).")
            return None
        slices = split_batch_pcm_by_silence(pcm, texts, sr=44100)
        for sl in slices:
            sc_num += 1
            out_w = os.path.join(WORK_DIR, f"voice_charon_{sc_num}.wav")
            write_pcm_wav(sl, out_w, sr=44100)
            scene_wavs.append(out_w)
            log(f"  -> Scene {sc_num:02d}/{n} OK [ORIGINAL GEMINI CHARON | {len(sl)/44100:.1f}s]")
        if gi < len(groups):
            time.sleep(4.0)

    log(f"  -> VOICE LOCK VERIFIED: 100% ORIGINAL GEMINI CHARON across all {n} scenes (only {len(groups)} API calls!)")
    return scene_wavs

def synth_one_elevenlabs(text_hindi, voice_style, out_path):
    el_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not el_key:
        return False
    vid = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or (
        "21m00Tcm4TlvDq8ikWAM" if "female" in voice_style else "pNInz6obpgDQGcFmaJgB"
    )
    try:
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
            headers={"xi-api-key": el_key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={
                "text": text_hindi,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.42, "similarity_boost": 0.78, "style": 0.45, "use_speaker_boost": True},
            },
            timeout=45,
        )
        if r.status_code == 200 and len(r.content) > 1500:
            open(out_path, "wb").write(r.content)
            return True
    except Exception:
        pass
    return False

def synth_one_edge_tts(text_hindi, voice_style, out_path):
    candidates = (
        [("hi-IN-SwaraNeural", "+6%", "-1Hz")]
        if "female" in voice_style else
        [("hi-IN-MadhurNeural", "+8%", "-3Hz"), ("hi-IN-ArjunNeural", "+6%", "-3Hz")]
    )
    try:
        import edge_tts
        for v_id, v_rate, v_pitch in candidates:
            for _ in range(2):
                try:
                    async def _run():
                        comm = edge_tts.Communicate(text_hindi, v_id, rate=v_rate, pitch=v_pitch)
                        await comm.save(out_path)
                    asyncio.run(_run())
                    if os.path.isfile(out_path) and os.path.getsize(out_path) > 800:
                        return True
                except Exception:
                    time.sleep(1.5)
    except Exception as e:
        log(f"  -> edge-tts note: {str(e)[:90]}")
    return False

def synth_all_scenes_consistent_voice(scenes, voice_style):
    if os.environ.get("ELEVENLABS_API_KEY", "").strip():
        outs, ok_all = [], True
        for i, sc in enumerate(scenes, 1):
            rp = os.path.join(WORK_DIR, f"raw_el_{i}.mp3")
            wp = os.path.join(WORK_DIR, f"voice_el_{i}.wav")
            if not synth_one_elevenlabs(str(sc.get("narration_hindi") or ""), voice_style, rp):
                ok_all = False
                break
            outs.append(apply_studio_voice_fx(rp, wp, voice_style, "elevenlabs"))
        if ok_all:
            return outs, "elevenlabs"

    gem_outs = try_gemini_batched_voice(scenes, voice_style)
    if gem_outs and len(gem_outs) == len(scenes):
        return gem_outs, "gemini_charon_batched"

    log("=== STEP 2 FALLBACK: LOCKED EDGE-TTS ACROSS ALL SCENES ===")
    outs, ok_all = [], True
    for i, sc in enumerate(scenes, 1):
        rp = os.path.join(WORK_DIR, f"raw_edge_{i}.mp3")
        wp = os.path.join(WORK_DIR, f"voice_edge_{i}.wav")
        if not synth_one_edge_tts(str(sc.get("narration_hindi") or ""), voice_style, rp):
            ok_all = False
            break
        outs.append(apply_studio_voice_fx(rp, wp, voice_style, "edge_tts"))
    if ok_all and len(outs) == len(scenes):
        return outs, "edge_tts"

    from gtts import gTTS
    outs = []
    for i, sc in enumerate(scenes, 1):
        rp = os.path.join(WORK_DIR, f"raw_gtts_{i}.mp3")
        wp = os.path.join(WORK_DIR, f"voice_gtts_{i}.wav")
        gTTS(text=str(sc.get("narration_hindi") or ""), lang="hi", slow=False).save(rp)
        outs.append(apply_studio_voice_fx(rp, wp, voice_style, "gtts"))
    return outs, "gtts"

def find_custom_bgm():
    for fname in CUSTOM_BGM_FILES:
        if os.path.isfile(fname) and os.path.getsize(fname) > 5000:
            return fname
    return None

def build_cinematic_audio(scene_audios, impact_flags, out_wav):
    sr = 44100
    full_voice = array.array("h")
    timings = []
    cur_t = 0.0

    for wav_p in scene_audios:
        pcm = read_pcm_mono(wav_p, sr=sr)
        s0 = 0
        while s0 < len(pcm) and abs(pcm[s0]) < 220:
            s0 += 1
        s1 = len(pcm) - 1
        while s1 > s0 and abs(pcm[s1]) < 220:
            s1 -= 1
        trimmed = pcm[max(0, s0 - 800):min(len(pcm), s1 + 1800)]
        if len(trimmed) < sr // 2:
            trimmed = pcm
        peak = max((abs(x) for x in trimmed), default=1) or 1
        gain = min(2.4, 24800.0 / peak)
        norm = array.array("h", [max(-30000, min(30000, int(x * gain))) for x in trimmed])
        seg = norm + array.array("h", [0] * int(sr * 0.16))
        dur = len(seg) / sr
        timings.append((cur_t, cur_t + dur, dur))
        full_voice.extend(seg)
        cur_t += dur

    total_s = len(full_voice)
    total_dur = total_s / sr

    n_frames = max(1, int(math.ceil(total_dur * FPS)))
    spf = sr / FPS
    lip_env = []
    for f in range(n_frames):
        a = int(f * spf)
        b = min(total_s, int((f + 1) * spf))
        if b <= a:
            lip_env.append(0.0)
            continue
        chunk = full_voice[a:b:6]
        rms = math.sqrt(sum(x * x for x in chunk) / max(1, len(chunk)))
        lip_env.append(min(1.0, max(0.0, (rms - 650.0) / 6800.0)))

    sfx = array.array("f", [0.0] * total_s)
    rng = random.Random(42)
    for idx, (t0, _, _) in enumerate(timings):
        start_i = int(t0 * sr)
        if idx > 0:
            w_len = int(0.24 * sr)
            w_start = max(0, start_i - int(0.12 * sr))
            lp = 0.0
            for k in range(w_len):
                pos = w_start + k
                if pos >= total_s:
                    break
                u = k / w_len
                env = math.sin(u * math.pi) ** 1.5
                alpha = 0.04 + 0.22 * env
                lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
                sfx[pos] += lp * env * 2200.0
        if idx == 0 or (idx < len(impact_flags) and impact_flags[idx]):
            b_len = int(0.50 * sr)
            phase = 0.0
            for k in range(b_len):
                pos = start_i + k
                if pos >= total_s:
                    break
                u = k / b_len
                freq = 90.0 * (0.40 ** u)
                phase += 2.0 * math.pi * freq / sr
                env = math.exp(-5.0 * u) * min(1.0, k / 180.0)
                sfx[pos] += math.sin(phase) * env * 3600.0

    custom_bgm_path = find_custom_bgm()
    bgm_pcm = None
    if custom_bgm_path:
        raw_bgm = read_pcm_mono(custom_bgm_path, sr=sr)
        if len(raw_bgm) > sr:
            b_peak = max((abs(x) for x in raw_bgm), default=1) or 1
            b_norm = 20000.0 / b_peak
            bgm_pcm = array.array("h", [max(-30000, min(30000, int(x * b_norm))) for x in raw_bgm])
            log(f"  -> CUSTOM BGM LOADED: '{custom_bgm_path}' ({len(raw_bgm)/sr:.1f}s)")

    out_pcm = array.array("h", [0] * total_s)
    two_pi = 2.0 * math.pi

    if bgm_pcm is not None:
        blen = len(bgm_pcm)
        fade_out_s = int(1.8 * sr)
        for i in range(total_s):
            fi = min(n_frames - 1, int(i / spf))
            duck = 0.26 - 0.12 * lip_env[fi]
            if i > total_s - fade_out_s:
                duck *= max(0.0, (total_s - i) / fade_out_s)
            v = full_voice[i] + bgm_pcm[i % blen] * duck + sfx[i]
            out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))
    else:
        prog = [
            (220.00, 261.63, 329.63, 440.00),
            (174.61, 220.00, 261.63, 349.23),
            (130.81, 196.00, 261.63, 329.63),
            (196.00, 246.94, 293.66, 392.00),
        ]
        note_dur = 0.50
        fade_out_s = int(1.6 * sr)
        for i in range(total_s):
            t = i / sr
            fi = min(n_frames - 1, int(i / spf))
            c_idx = int(t / 4.0) % len(prog)
            chord = prog[c_idx]
            n_idx = int(t / note_dur) % 4
            nt = t % note_dur
            n_freq = chord[n_idx]
            pluck_env = math.exp(-5.5 * nt) * min(1.0, nt / 0.012)
            pluck = (math.sin(two_pi * n_freq * t) * 0.72 + math.sin(two_pi * n_freq * 2.0 * t) * 0.28) * pluck_env * 1700.0
            pad = (
                math.sin(two_pi * (chord[0] * 0.5) * t) * 950.0
                + math.sin(two_pi * chord[1] * t) * 420.0
                + math.sin(two_pi * chord[2] * t) * 340.0
            ) * (0.65 + 0.35 * math.sin(two_pi * 0.25 * t))
            duck = 1.0 - 0.35 * lip_env[fi]
            if i > total_s - fade_out_s:
                duck *= max(0.0, (total_s - i) / fade_out_s)
            v = full_voice[i] + (pluck + pad) * duck + sfx[i]
            out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))

    write_pcm_wav(out_pcm, out_wav, sr=sr)
    return timings, total_dur, lip_env

# ================= STEP 3: HIGH-DETAIL 22-TEMPLATE CUTAWAY + OPTIONAL GOOGLE FLOW PRO CLIPS =================

def find_flow_pro_clips():
    if not os.path.isdir(FLOW_CLIPS_DIR):
        return []
    return sorted([
        os.path.join(FLOW_CLIPS_DIR, f)
        for f in os.listdir(FLOW_CLIPS_DIR)
        if f.lower().endswith((".mp4", ".mov", ".webm"))
    ])

def decode_video_clip_frames(mp4_path, target_frames):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
    p = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", mp4_path,
        "-vf", vf, "-frames:v", str(target_frames), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < W * H * 3:
        return None
    raw = p.stdout
    fb = W * H * 3
    return [Image.frombytes("RGB", (W, H), raw[i * fb:(i + 1) * fb]) for i in range(len(raw) // fb)]

def get_theme_palette(theme_mode):
    tm = str(theme_mode or "blueprint").lower()
    if tm == "danger":
        return {
            "top_rgb": (28, 10, 14),
            "grid_min": (38, 16, 20, 95),
            "grid_maj": (68, 26, 32, 140),
            "accent": (255, 82, 72, 255),
            "glow": (255, 65, 55, 195),
            "pill_bg": (58, 18, 22, 255),
            "metric_col": (255, 118, 96, 255),
        }
    if tm == "safe":
        return {
            "top_rgb": (8, 26, 24),
            "grid_min": (14, 42, 38, 95),
            "grid_maj": (24, 72, 62, 140),
            "accent": (46, 232, 168, 255),
            "glow": (36, 215, 150, 185),
            "pill_bg": (14, 52, 42, 255),
            "metric_col": (72, 245, 185, 255),
        }
    return {
        "top_rgb": (10, 20, 38),
        "grid_min": (18, 34, 56, 95),
        "grid_maj": (28, 56, 92, 140),
        "accent": (52, 218, 255, 255),
        "glow": (38, 205, 255, 185),
        "pill_bg": (14, 42, 66, 255),
        "metric_col": (255, 214, 62, 255),
    }

def make_cad_blueprint_bg(theme_mode="blueprint"):
    pal = get_theme_palette(theme_mode)
    bg = Image.new("RGBA", (W, H), (6, 9, 15, 255))
    d = ImageDraw.Draw(bg)
    top_rgb = pal["top_rgb"]
    bot_rgb = (5, 7, 12)
    for y in range(0, H, 6):
        u = y / H
        r = int(top_rgb[0] * (1 - u) + bot_rgb[0] * u)
        g = int(top_rgb[1] * (1 - u) + bot_rgb[1] * u)
        b = int(top_rgb[2] * (1 - u) + bot_rgb[2] * u)
        d.rectangle((0, y, W, y + 6), fill=(r, g, b, 255))

    for x in range(0, W, 30):
        d.line([(x, 0), (x, H)], fill=pal["grid_maj"] if x % 120 == 0 else pal["grid_min"], width=1)
    for y in range(0, H, 30):
        d.line([(0, y), (W, y)], fill=pal["grid_maj"] if y % 120 == 0 else pal["grid_min"], width=1)

    vx0, vy0, vx1, vy1 = 28, 300, W - 28, 968
    d.rounded_rectangle((vx0, vy0, vx1, vy1), radius=22, fill=(8, 13, 22, 240), outline=(48, 70, 98, 255), width=2)
    for tx in range(vx0 + 40, vx1 - 30, 40):
        d.line([(tx, vy0), (tx, vy0 + 8)], fill=(70, 96, 128, 180), width=2)
        d.line([(tx, vy1 - 8), (tx, vy1)], fill=(70, 96, 128, 180), width=2)
    for ty in range(vy0 + 40, vy1 - 30, 40):
        d.line([(vx0, ty), (vx0 + 8, ty)], fill=(70, 96, 128, 180), width=2)
        d.line([(vx1 - 8, ty), (vx1, ty)], fill=(70, 96, 128, 180), width=2)

    accent = pal["accent"]
    cl = 28
    for (cx, cy, dx, dy) in ((vx0, vy0, 1, 1), (vx1, vy0, -1, 1), (vx0, vy1, 1, -1), (vx1, vy1, -1, -1)):
        d.line([(cx, cy), (cx + dx * cl, cy)], fill=accent, width=4)
        d.line([(cx, cy), (cx, cy + dy * cl)], fill=accent, width=4)

    if theme_mode == "danger":
        for hx in range(vx0 + 36, vx1 - 44, 24):
            d.polygon([(hx, vy0 + 2), (hx + 12, vy0 + 2), (hx + 4, vy0 + 10), (hx - 8, vy0 + 10)], fill=(255, 82, 72, 130))
    return bg

def draw_arrow(draw, p1, p2, col, width=4, head_len=14):
    draw.line([p1, p2], fill=col, width=width)
    ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    left = (p2[0] - head_len * math.cos(ang - 0.52), p2[1] - head_len * math.sin(ang - 0.52))
    right = (p2[0] - head_len * math.cos(ang + 0.52), p2[1] - head_len * math.sin(ang + 0.52))
    draw.polygon([p2, left, right], fill=col)

def draw_rivets(draw, rect, col=(145, 172, 204, 210)):
    x0, y0, x1, y1 = rect
    for rx, ry in ((x0 + 14, y0 + 14), (x1 - 14, y0 + 14), (x0 + 14, y1 - 14), (x1 - 14, y1 - 14)):
        draw.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=col)

def draw_gear(draw, cx, cy, r_out, r_in, teeth, angle, fill_c, stroke_c):
    pts = []
    steps = teeth * 4
    for i in range(steps):
        a = angle + (2.0 * math.pi * i / steps)
        rad = r_out if (i % 4 in (0, 1)) else r_in
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    draw.polygon(pts, fill=fill_c, outline=stroke_c)
    hr = r_in * 0.45
    draw.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=(9, 14, 24, 255), outline=stroke_c, width=3)
    for s in range(4):
        sa = angle + s * (math.pi / 2.0)
        draw.line([(cx + math.cos(sa) * (hr * 0.3), cy + math.sin(sa) * (hr * 0.3)),
                   (cx + math.cos(sa) * hr, cy + math.sin(sa) * hr)], fill=stroke_c, width=3)

def draw_cad_callout(draw, target_pt, box_pt, text, col):
    txt = sanitize_ascii(text).upper()[:18]
    if not txt:
        return
    f = get_font(19, mono=True)
    bb = draw.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    bx, by = box_pt
    pad_x, pad_y = 12, 6
    x0 = max(44, min(W - 44 - (tw + pad_x * 2), bx - (tw + pad_x * 2) // 2))
    y0 = max(318, min(916, by - (th + pad_y * 2) // 2))
    anchor_x = x0 + (tw + pad_x * 2) // 2
    anchor_y = y0 + (th + pad_y * 2) if y0 < target_pt[1] else y0

    mid_x = (target_pt[0] + anchor_x) * 0.5
    draw.line([target_pt, (mid_x, target_pt[1]), (anchor_x, anchor_y)], fill=col, width=2)
    draw.ellipse((target_pt[0] - 6, target_pt[1] - 6, target_pt[0] + 6, target_pt[1] + 6), fill=col, outline=(255, 255, 255, 255), width=1)
    draw.rounded_rectangle((x0, y0, x0 + tw + pad_x * 2, y0 + th + pad_y * 2), radius=8,
                           fill=(10, 16, 28, 255), outline=col, width=2)
    draw.text((x0 + pad_x, y0 + pad_y - 1), txt, font=f, fill=(242, 248, 255, 255))

def draw_hud_header(img, top_title, phase_tag, metric_val, metric_lbl, theme_mode, local_t, lip_val, scene_idx, total_scenes):
    d = ImageDraw.Draw(img)
    pal = get_theme_palette(theme_mode)
    accent = pal["accent"]
    gold = (255, 210, 62, 255)

    t_txt = sanitize_ascii(top_title).upper()[:28]
    fs = 38
    ft = get_font(fs)
    while d.textbbox((0, 0), t_txt, font=ft)[2] > W - 64 and fs > 24:
        fs -= 2
        ft = get_font(fs)
    bb = d.textbbox((0, 0), t_txt, font=ft)
    tw = bb[2] - bb[0]
    d.text(((W - tw) // 2, 34), t_txt, font=ft, fill=(245, 250, 255, 255))

    n_dots = max(1, total_scenes)
    gap = 8
    seg_w = min(54, (W - 140 - gap * (n_dots - 1)) // n_dots)
    tot_w = n_dots * seg_w + (n_dots - 1) * gap
    sx0 = (W - tot_w) // 2
    for di in range(n_dots):
        x_a = sx0 + di * (seg_w + gap)
        col = accent if di == scene_idx else (gold if di < scene_idx else (42, 58, 82, 220))
        d.rounded_rectangle((x_a, 86, x_a + seg_w, 93), radius=3, fill=col)

    ease = min(1.0, local_t / 0.22)
    slide = int((1.0 - ease) * -16)
    cy0, cy1 = 114 + slide, 272 + slide

    d.rounded_rectangle((28, cy0, 348, cy1), radius=16, fill=(13, 20, 34, 255), outline=(48, 70, 98, 255), width=2)
    ptag = sanitize_ascii(phase_tag or "SYSTEM ANALYSIS").upper()[:16]
    fp = get_font(19, mono=True)
    pbb = d.textbbox((0, 0), ptag, font=fp)
    pw = min(286, (pbb[2] - pbb[0]) + 24)
    d.rounded_rectangle((44, cy0 + 16, 44 + pw, cy0 + 48), radius=8, fill=pal["pill_bg"], outline=accent, width=2)
    d.text((56, cy0 + 21), ptag, font=fp, fill=(255, 248, 238, 255))
    d.text((46, cy0 + 62), "LIVE TELEMETRY", font=get_font(15, mono=True), fill=(150, 178, 208, 255))
    for bi in range(14):
        bx = 46 + bi * 19
        bh = int(12 + 44 * (0.22 + 0.78 * lip_val) * abs(math.sin(local_t * 8.0 + bi * 0.62)))
        bcol = accent if bi % 2 == 0 else gold
        d.rounded_rectangle((bx, cy1 - 16 - bh, bx + 12, cy1 - 16), radius=4, fill=bcol)

    d.rounded_rectangle((366, cy0, W - 28, cy1), radius=16, fill=(13, 20, 34, 255), outline=accent, width=2)
    mval = sanitize_ascii(metric_val or "100% SAFE").upper()[:14]
    mlbl = sanitize_ascii(metric_lbl or "SPEC VALUE").upper()[:18]
    fsize = 44
    fm = get_font(fsize)
    while d.textbbox((0, 0), mval, font=fm)[2] > 296 and fsize > 24:
        fsize -= 4
        fm = get_font(fsize)
    mbb = d.textbbox((0, 0), mval, font=fm)
    mw, mh = mbb[2] - mbb[0], mbb[3] - mbb[1]
    d.text((366 + (326 - mw) // 2, cy0 + 28 + (48 - mh) // 2), mval, font=fm, fill=pal["metric_col"])
    fl = get_font(18, mono=True)
    lbb = d.textbbox((0, 0), mlbl, font=fl)
    lw = lbb[2] - lbb[0]
    d.text((366 + (326 - lw) // 2, cy0 + 102), mlbl, font=fl, fill=(195, 218, 240, 255))

def render_cutaway_diagram(bg_img, template_name, callout_1, callout_2, theme_mode, local_t, scene_dur, global_t, impact=False):
    pal = get_theme_palette(theme_mode)
    gw, gh = W // 4, H // 4
    glow_low = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_low)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)

    cyan = (52, 222, 255, 255)
    gold = (255, 208, 60, 255)
    red = (255, 76, 72, 255)
    green = (46, 232, 168, 255)
    steel = (28, 40, 60, 255)
    steel_dk = (14, 22, 36, 255)
    steel_lt = (128, 158, 192, 255)
    accent = pal["accent"]
    glow_acc = pal["glow"]
    cx, cy = W // 2, 635
    pt1, pt2 = (cx, 495), (cx, 775)

    scan_y = 315 + int(((global_t * 68) % 635))
    fd.line([(36, scan_y), (W - 36, scan_y)], fill=(accent[0], accent[1], accent[2], 32), width=2)

    for pi in range(16):
        px = 55 + ((pi * 89 + int(global_t * (18 + (pi % 3) * 10))) % (W - 110))
        py = 330 + ((pi * 73 - int(global_t * (14 + (pi % 4) * 8))) % 610)
        fd.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(accent[0], accent[1], accent[2], 95))

    if template_name == "split_vs_comparison":
        fd.line([(cx, 365), (cx, 885)], fill=(65, 90, 120, 180), width=2)
        fd.rounded_rectangle((64, 425, cx - 24, 835), radius=18, fill=(28, 14, 20, 235), outline=red, width=3)
        fd.rounded_rectangle((cx + 24, 425, W - 64, 835), radius=18, fill=(12, 28, 36, 235), outline=green, width=3)
        draw_rivets(fd, (64, 425, cx - 24, 835), red)
        draw_rivets(fd, (cx + 24, 425, W - 64, 835), green)
        e = min(1.0, local_t / 1.4)
        h_left = int(260 * e + math.sin(global_t * 6.0) * 12)
        h_right = int(95 * e + math.sin(global_t * 4.0) * 8)
        fd.rounded_rectangle((115, 790 - h_left, cx - 75, 790), radius=10, fill=red)
        fd.rounded_rectangle((cx + 75, 790 - h_right, W - 115, 790), radius=10, fill=green)
        gd.ellipse((120//4, 540//4, 300//4, 780//4), fill=(255, 65, 55, 130))
        gd.ellipse((420//4, 620//4, 600//4, 780//4), fill=(40, 225, 165, 130))
        r_vs = 36 + int(math.sin(global_t * 5.0) * 3)
        fd.ellipse((cx - r_vs, cy - r_vs, cx + r_vs, cy + r_vs), fill=(16, 22, 34, 255), outline=gold, width=4)
        fd.text((cx - 20, cy - 16), "VS", font=get_font(28), fill=gold)
        pt1, pt2 = (185, 790 - h_left), (535, 790 - h_right)

    elif template_name == "micro_atomic_zoom":
        gd.ellipse(((cx - 210)//4, (cy - 210)//4, (cx + 210)//4, (cy + 210)//4), fill=glow_acc)
        fd.ellipse((cx - 215, cy - 215, cx + 215, cy + 215), fill=(10, 18, 30, 255), outline=steel_lt, width=8)
        fd.ellipse((cx - 196, cy - 196, cx + 196, cy + 196), outline=accent, width=3)
        for deg in range(0, 360, 15):
            a = math.radians(deg) + global_t * 0.25
            r0 = 178 if deg % 45 == 0 else 186
            fd.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * 195, cy + math.sin(a) * 195)], fill=gold, width=2)
        for gx in range(-120, 121, 60):
            for gy in range(-120, 121, 60):
                if gx * gx + gy * gy <= 145 * 145:
                    nx, ny = cx + gx + math.sin(global_t * 7.0 + gx) * 3, cy + gy + math.cos(global_t * 7.0 + gy) * 3
                    fd.ellipse((nx - 12, ny - 12, nx + 12, ny + 12), fill=steel, outline=gold, width=3)
                    fd.ellipse((nx - 4, ny - 4, nx + 4, ny + 4), fill=accent)
        for row_y in (-90, -30, 30, 90):
            for k in range(3):
                ex = cx - 150 + ((global_t * 240 + k * 100 + abs(row_y) * 2) % 300)
                ey = cy + row_y + math.sin(ex * 0.04 + global_t * 6) * 8
                if (ex - cx) ** 2 + (ey - cy) ** 2 <= 165 * 165:
                    fd.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=cyan)
        pt1, pt2 = (cx - 60, cy - 60), (cx + 80, cy + 90)

    elif template_name == "force_stress_heatmap":
        flex = math.sin(global_t * 3.8) * 24
        n_seg = 18
        for si in range(n_seg):
            u = si / float(n_seg - 1)
            x0 = 80 + si * 31
            y_bend = cy + math.sin(u * math.pi) * flex
            heat = math.sin(u * math.pi)
            fd.rounded_rectangle((x0, y_bend - 48, x0 + 28, y_bend + 48), radius=6,
                                 fill=(int(40 + 215 * heat), int(190 - 110 * (heat ** 1.5)), int(240 * (1.0 - heat)), 235),
                                 outline=(255, 240, 200, 140), width=1)
        gd.ellipse(((cx - 150)//4, (cy - 90)//4, (cx + 150)//4, (cy + 110)//4), fill=(255, 95, 45, 175))
        for lx in (cx - 120, cx, cx + 120):
            off_y = int(math.sin(global_t * 5.0) * 14)
            draw_arrow(fd, (lx, 415 + off_y), (lx, 540 + off_y), red, width=6, head_len=16)
        for sx in (96, W - 96):
            fd.polygon([(sx, cy + 52), (sx - 34, 835), (sx + 34, 835)], fill=steel, outline=steel_lt, width=4)
        for k in range(20):
            u = k / 19.0
            fd.rectangle((140 + k * 22, 855, 160 + k * 22, 875), fill=(int(40 + 215 * u), int(200 - 130 * u), int(245 * (1 - u)), 255))
        pt1, pt2 = (cx, 480), (cx, int(cy + flex))

    elif template_name == "analog_gauge_dashboard":
        for gi, gcx, col_g, speed in ((0, 215, gold, 3.2), (1, 505, accent, 5.4)):
            gcy, gr = 535, 118
            gd.ellipse(((gcx - gr)//4, (gcy - gr)//4, (gcx + gr)//4, (gcy + gr)//4), fill=glow_acc if gi == 1 else (255, 185, 35, 130))
            fd.ellipse((gcx - gr, gcy - gr, gcx + gr, gcy + gr), fill=steel_dk, outline=steel_lt, width=6)
            fd.arc((gcx - gr + 16, gcy - gr + 16, gcx + gr - 16, gcy + gr - 16), 140, 400, fill=(45, 70, 98, 220), width=8)
            fd.arc((gcx - gr + 16, gcy - gr + 16, gcx + gr - 16, gcy + gr - 16), 315, 400, fill=red, width=8)
            for td in range(140, 401, 26):
                a = math.radians(td)
                fd.line([(gcx + math.cos(a) * (gr - 28), gcy + math.sin(a) * (gr - 28)),
                         (gcx + math.cos(a) * (gr - 12), gcy + math.sin(a) * (gr - 12))], fill=steel_lt, width=3)
            na = math.radians(170 + 185 * (0.5 + 0.42 * math.sin(global_t * speed + gi * 1.4)))
            fd.line([(gcx, gcy), (gcx + math.cos(na) * (gr - 30), gcy + math.sin(na) * (gr - 30))], fill=col_g, width=6)
            fd.ellipse((gcx - 14, gcy - 14, gcx + 14, gcy + 14), fill=gold, outline=steel_dk, width=3)
        fd.rounded_rectangle((75, 700, W - 75, 865), radius=16, fill=steel_dk, outline=(60, 88, 122, 240), width=3)
        w1 = [(wx, 782 + math.sin(wx * 0.045 + global_t * 14.0) * 44) for wx in range(95, W - 95, 10)]
        w2 = [(wx, 782 + math.cos(wx * 0.030 - global_t * 9.0) * 28) for wx in range(95, W - 95, 10)]
        fd.line(w1, fill=accent, width=4)
        fd.line(w2, fill=gold, width=3)
        pt1, pt2 = (215, 535), (505, 782)

    elif template_name == "train_ohe_cutaway":
        fd.line([(50, 395), (W - 50, 395)], fill=accent, width=5)
        fd.line([(50, 365), (W - 50, 365)], fill=(80, 120, 160, 160), width=2)
        for dx in range(80, W - 70, 90):
            fd.line([(dx, 365), (dx, 395)], fill=(80, 120, 160, 150), width=2)
        for pi in range(6):
            px = 60 + ((global_t * 280 + pi * 110) % (W - 120))
            fd.ellipse((px - 7, 388, px + 7, 402), fill=gold)
        fd.rounded_rectangle((105, 618, W - 105, 828), radius=24, fill=steel, outline=steel_lt, width=4)
        draw_rivets(fd, (105, 618, W - 105, 828))
        fd.rounded_rectangle((145, 655, W - 145, 778), radius=12, fill=steel_dk, outline=(65, 92, 126, 220), width=2)
        fd.rounded_rectangle((285, 675, 435, 755), radius=10, fill=(26, 38, 58, 255), outline=gold, width=3)
        gd.ellipse((300//4, 670//4, 420//4, 760//4), fill=(255, 185, 40, 155))
        j_y = 505 + math.sin(global_t * 6.0) * 6
        fd.line([(360, 618), (275, j_y), (360, 402)], fill=gold, width=6)
        fd.line([(360, 618), (445, j_y), (360, 402)], fill=gold, width=6)
        fd.line([(295, 400), (425, 400)], fill=(255, 245, 195, 255), width=6)
        for ix in (305, 360, 415):
            for rib in range(4):
                ry = 590 + rib * 8
                fd.rounded_rectangle((ix - 18, ry, ix + 18, ry + 5), radius=2, fill=(195, 125, 75, 255))
        fd.line([(50, 875), (W - 50, 875)], fill=steel_lt, width=6)
        for wx in (200, 290, 430, 520):
            fd.ellipse((wx - 26, 825, wx + 26, 875), fill=steel_dk, outline=gold, width=4)
            wa = global_t * 9.0
            fd.line([(wx - math.cos(wa)*18, 850 - math.sin(wa)*18), (wx + math.cos(wa)*18, 850 + math.sin(wa)*18)], fill=cyan, width=3)
        draw_arrow(fd, (360, 755), (360, 868), accent, width=4)
        for ri in range(24):
            rx = 60 + (ri * 53 + int(global_t * 95)) % (W - 120)
            ry = 340 + (ri * 67 + int(global_t * 420)) % 520
            fd.line([(rx, ry), (rx - 6, ry + 18)], fill=(120, 200, 255, 105), width=2)
        pt1, pt2 = (360, 435), (360, 608)

    elif template_name == "ceramic_insulator_arc":
        fd.line([(cx, 350), (cx, 880)], fill=steel_lt, width=18)
        for i in range(6):
            sy = 435 + i * 68
            fd.rounded_rectangle((cx - 135, sy, cx + 135, sy + 28), radius=14, fill=(165, 98, 58, 255), outline=(245, 185, 125, 255), width=3)
            fd.rounded_rectangle((cx - 72, sy + 28, cx + 72, sy + 64), radius=6, fill=(118, 66, 38, 255))
            drop_y = sy + 26 + ((global_t * 140 + i * 29) % 52)
            fd.ellipse((cx - 148, drop_y, cx - 136, drop_y + 14), fill=cyan)
            fd.ellipse((cx + 136, drop_y, cx + 148, drop_y + 14), fill=cyan)
        gd.ellipse(((cx - 120)//4, 340//4, (cx + 120)//4, 445//4), fill=glow_acc)
        for side in (-1, 1):
            pts = [(cx, 375)] + [(cx + side * k * 28, 375 + k * 9 + math.sin(global_t * 36 + k * 2.1) * 14) for k in range(1, 7)]
            fd.line(pts, fill=accent, width=4)
        pt1, pt2 = (cx + 125, 450), (cx - 120, 725)

    elif template_name == "jet_turbine_cross_section":
        fd.rounded_rectangle((70, 440, W - 70, 820), radius=58, fill=(16, 24, 38, 255), outline=steel_lt, width=5)
        fd.rounded_rectangle((112, 482, W - 112, 778), radius=36, fill=steel_dk, outline=(55, 78, 108, 220), width=2)
        fd.rectangle((136, cy - 22, W - 136, cy + 22), fill=(52, 66, 88, 255), outline=gold, width=3)
        for bx, col_b, sp in ((190, cyan, 12.0), (280, cyan, 15.0), (440, (255, 145, 45, 255), 18.0), (530, red, 18.0)):
            for k in range(6):
                off = math.sin(global_t * sp + k * 1.05) * 102
                fd.rounded_rectangle((bx - 12, cy + off - 17, bx + 12, cy + off + 17), radius=4, fill=col_b)
        gd.ellipse(((cx - 105)//4, (cy - 105)//4, (cx + 105)//4, (cy + 105)//4), fill=(255, 110, 35, 195))
        for row_y in (525, 635, 745):
            ax = 125 + ((global_t * 380 + row_y) % 415)
            acol = cyan if ax < cx else (255, 120, 45, 255)
            draw_arrow(fd, (ax, row_y), (min(W - 120, ax + 72), row_y), acol, width=4)
        pt1, pt2 = (280, 530), (475, 725)

    elif template_name == "submarine_pressure_hull":
        gd.ellipse(((cx - 210)//4, (cy - 210)//4, (cx + 210)//4, (cy + 210)//4), fill=glow_acc)
        fd.ellipse((cx - 195, cy - 195, cx + 195, cy + 195), fill=(18, 32, 52, 255), outline=cyan, width=5)
        fd.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), fill=steel_dk, outline=gold, width=12)
        for ang_d in range(0, 360, 30):
            a = math.radians(ang_d)
            fd.line([(cx + math.cos(a)*152, cy + math.sin(a)*152), (cx + math.cos(a)*192, cy + math.sin(a)*192)], fill=steel_lt, width=4)
        for ang_d in range(0, 360, 45):
            a = math.radians(ang_d)
            pulse = 250 - ((global_t * 58) % 34)
            draw_arrow(fd, (cx + math.cos(a) * (pulse + 44), cy + math.sin(a) * (pulse + 44)), (cx + math.cos(a) * pulse, cy + math.sin(a) * pulse), accent, width=5)
        sw_a = global_t * 2.6
        fd.line([(cx, cy), (cx + math.cos(sw_a)*132, cy + math.sin(sw_a)*132)], fill=cyan, width=4)
        fd.ellipse((cx - 65, cy - 65, cx + 65, cy + 65), outline=(45, 110, 145, 180), width=2)
        pt1, pt2 = (cx + 150, cy - 110), (cx - 135, cy + 135)

    elif template_name == "dam_radial_spillway":
        fd.rectangle((60, 480, 330, 880), fill=(18, 66, 112, 185))
        for wi in range(5):
            wy = 515 + wi * 70 + math.sin(global_t * 4.5 + wi) * 6
            draw_arrow(fd, (90, wy), (285, wy), cyan, width=4)
        fd.polygon([(275, 880), (315, 430), (395, 430), (470, 880)], fill=steel, outline=steel_lt, width=4)
        pivot = (545, 625)
        gate_ang = math.sin(global_t * 1.4) * 0.16
        arc_pts = [(pivot[0] + math.cos(math.pi + gate_ang + k * 0.10) * 185,
                    pivot[1] + math.sin(math.pi + gate_ang + k * 0.10) * 185) for k in range(-4, 5)]
        fd.line(arc_pts, fill=gold, width=10)
        fd.line([pivot, arc_pts[0]], fill=gold, width=5)
        fd.line([pivot, arc_pts[-1]], fill=gold, width=5)
        fd.ellipse((pivot[0] - 18, pivot[1] - 18, pivot[0] + 18, pivot[1] + 18), fill=accent, outline=(255, 250, 220, 255), width=3)
        gd.ellipse(((pivot[0]-55)//4, (pivot[1]-55)//4, (pivot[0]+55)//4, (pivot[1]+55)//4), fill=glow_acc)
        pt1, pt2 = (365, 585), pivot

    elif template_name == "high_voltage_tower_grid":
        fd.line([(cx - 115, 885), (cx - 28, 365)], fill=steel_lt, width=5)
        fd.line([(cx + 115, 885), (cx + 28, 365)], fill=steel_lt, width=5)
        for y_cr in range(440, 840, 80):
            w_cr = 42 + int((y_cr - 365) * 0.16)
            fd.line([(cx - w_cr, y_cr), (cx + w_cr, y_cr + 60)], fill=(70, 92, 122, 210), width=3)
            fd.line([(cx + w_cr, y_cr), (cx - w_cr, y_cr + 60)], fill=(70, 92, 122, 210), width=3)
        for arm_y, arm_w in ((445, 185), (565, 235), (690, 200)):
            fd.line([(cx - arm_w, arm_y), (cx + arm_w, arm_y)], fill=gold, width=6)
            for side in (-1, 1):
                ix, iy = cx + side * arm_w, arm_y + 18
                gd.ellipse((ix/4 - 14, iy/4 - 14, ix/4 + 14, iy/4 + 14), fill=glow_acc)
                fd.ellipse((ix - 10, iy - 10, ix + 10, iy + 10), fill=accent)
                pts = [(ix, iy)] + [(ix + math.sin(global_t * 34 + k * 2.5 + arm_y) * 22, iy + k * 14) for k in range(1, 6)]
                fd.line(pts, fill=accent, width=3)
        pt1, pt2 = (cx + 185, 463), (cx - 180, 708)

    elif template_name == "aircraft_wing_airflow":
        foil = [(130, 650), (170, 575), (275, 535), (425, 555), (595, 625), (430, 650), (245, 665)]
        fd.polygon(foil, fill=steel, outline=gold, width=5)
        for sx in (245, 345, 445):
            fd.line([(sx, 550), (sx, 652)], fill=steel_lt, width=4)
        for si in range(5):
            off = (global_t * 320 + si * 115) % 540
            ux = 80 + off
            uy = 505 - math.sin(min(1.0, max(0.0, (ux - 120) / 480.0)) * math.pi) * 65
            draw_arrow(fd, (ux, uy), (ux + 62, uy), cyan, width=3)
            ly = 720 + math.sin(min(1.0, max(0.0, (ux - 120) / 480.0)) * math.pi) * 25
            draw_arrow(fd, (ux, ly), (ux + 55, ly), gold, width=3)
        gd.ellipse(((cx - 120)//4, 430//4, (cx + 120)//4, 560//4), fill=glow_acc)
        for lx in (255, 355, 455):
            draw_arrow(fd, (lx, 530), (lx, 425 - int(math.sin(global_t * 4) * 10)), accent, width=5)
        pt1, pt2 = (355, 460), (345, 625)

    elif template_name == "gearbox_hydraulic_cutaway":
        gd.ellipse(((cx - 170)//4, (cy - 170)//4, (cx + 170)//4, (cy + 170)//4), fill=glow_acc)
        draw_gear(fd, 285, 560, 128, 98, 12, global_t * 1.9, steel, gold)
        draw_gear(fd, 478, 675, 92, 68, 9, -global_t * 2.53 + 0.35, steel, cyan)
        stroke = math.sin(global_t * 4.0) * 58
        fd.rounded_rectangle((130, 775, 410, 845), radius=10, fill=steel_dk, outline=steel_lt, width=3)
        fd.rectangle((145, 785, 290 + stroke, 835), fill=(accent[0], accent[1], accent[2], 145))
        fd.rectangle((290 + stroke, 782, 316 + stroke, 838), fill=gold)
        fd.rectangle((316 + stroke, 800, 565 + stroke * 0.5, 820), fill=steel_lt)
        pt1, pt2 = (285, 560), (310, 810)

    elif template_name == "suspension_bridge_vectors":
        for tx in (190, 530):
            fd.rectangle((tx - 16, 405, tx + 16, 875), fill=steel, outline=steel_lt, width=3)
            fd.line([(tx - 32, 480), (tx + 32, 480)], fill=steel_lt, width=5)
        sag = math.sin(global_t * 2.8) * 14
        pts = [(x, 425 + (1.0 - ((x - cx) / 290.0) ** 2) * (255 + sag)) for x in range(70, W - 69, 20)]
        fd.line(pts, fill=gold, width=6)
        fd.line([(55, 745), (W - 55, 745)], fill=cyan, width=8)
        for px, py in pts[::2]:
            if py < 740:
                fd.line([(px, py), (px, 745)], fill=(100, 215, 255, 195), width=2)
        for lx in (270, 360, 450):
            draw_arrow(fd, (lx, 750), (lx, 830), accent, width=4)
        gd.ellipse(((cx - 110)//4, 640//4, (cx + 110)//4, 760//4), fill=glow_acc)
        pt1, pt2 = (360, 675), (360, 745)

    elif template_name == "reactor_cooling_loop":
        gd.ellipse(((cx - 150)//4, (cy - 150)//4, (cx + 150)//4, (cy + 150)//4), fill=glow_acc)
        fd.rounded_rectangle((115, 455, W - 115, 815), radius=48, fill=(14, 22, 36, 180), outline=cyan, width=5)
        fd.ellipse((cx - 115, cy - 115, cx + 115, cy + 115), fill=(26, 18, 24, 255), outline=gold, width=6)
        for rod_x in (-52, 0, 52):
            ry_off = int(math.sin(global_t * 2.2) * 26)
            fd.rounded_rectangle((cx + rod_x - 10, cy - 80 + ry_off, cx + rod_x + 10, cy + 65 + ry_off), radius=5, fill=accent)
        for ci in range(10):
            u = ((global_t * 0.28 + ci * 0.1) % 1.0)
            if u < 0.25:
                px, py = 115 + (u / 0.25) * (W - 230), 455
            elif u < 0.50:
                px, py = W - 115, 455 + ((u - 0.25) / 0.25) * 360
            elif u < 0.75:
                px, py = W - 115 - ((u - 0.50) / 0.25) * (W - 230), 815
            else:
                px, py = 115, 815 - ((u - 0.75) / 0.25) * 360
            fd.ellipse((px - 9, py - 9, px + 9, py + 9), fill=gold if u < 0.5 else cyan)
        pt1, pt2 = (cx, cy - 65), (W - 115, cy)

    elif template_name == "tunnel_shield_cutter":
        gd.ellipse(((cx - 185)//4, (cy - 185)//4, (cx + 185)//4, (cy + 185)//4), fill=glow_acc)
        draw_gear(fd, cx, cy, 188, 152, 16, global_t * 2.0, steel, gold)
        draw_gear(fd, cx, cy, 112, 84, 10, -global_t * 3.1, steel_dk, cyan)
        for bi in range(6):
            a = global_t * 2.0 + bi * math.pi / 3
            fd.line([(cx, cy), (cx + math.cos(a)*175, cy + math.sin(a)*175)], fill=gold, width=5)
        for ang_d in (210, 270, 330):
            a = math.radians(ang_d)
            draw_arrow(fd, (cx + math.cos(a)*265, cy + math.sin(a)*265), (cx + math.cos(a)*205, cy + math.sin(a)*205), accent, width=5)
        pt1, pt2 = (cx, cy - 165), (cx + 95, cy + 85)

    elif template_name == "electric_transformer_coil":
        fd.rounded_rectangle((175, 475, 545, 795), radius=22, fill=steel, outline=steel_lt, width=6)
        fd.rounded_rectangle((245, 545, 475, 725), radius=12, fill=steel_dk, outline=(65, 92, 126, 220), width=3)
        gd.ellipse(((cx - 160)//4, (cy - 120)//4, (cx + 160)//4, (cy + 120)//4), fill=glow_acc)
        for wi in range(6):
            wy = 520 + wi * 38
            fd.rounded_rectangle((148, wy, 268, wy + 20), radius=8, fill=(215, 132, 48, 255), outline=gold, width=2)
            fd.rounded_rectangle((452, wy, 572, wy + 20), radius=8, fill=(215, 132, 48, 255), outline=cyan, width=2)
        for fi in range(8):
            u = ((global_t * 0.42 + fi * 0.125) % 1.0)
            if u < 0.25:
                px, py = 210 + (u / 0.25) * 300, 510
            elif u < 0.50:
                px, py = 510, 510 + ((u - 0.25) / 0.25) * 250
            elif u < 0.75:
                px, py = 510 - ((u - 0.50) / 0.25) * 300, 760
            else:
                px, py = 210, 760 - ((u - 0.75) / 0.25) * 250
            fd.ellipse((px - 8, py - 8, px + 8, py + 8), fill=accent)
        pt1, pt2 = (205, 550), (512, 710)

    elif template_name == "ship_propeller_hull":
        fd.polygon([(65, 435), (410, 435), (365, 715), (65, 715)], fill=steel, outline=steel_lt, width=5)
        fd.rectangle((140, 610, 445, 650), fill=(60, 76, 102, 255), outline=gold, width=3)
        pcx, pcy = 460, 630
        gd.ellipse(((pcx - 135)//4, (pcy - 135)//4, (pcx + 135)//4, (pcy + 135)//4), fill=glow_acc)
        for bi in range(5):
            a = global_t * 4.5 + bi * (2.0 * math.pi / 5.0)
            bx = pcx + math.cos(a) * 115
            by = pcy + math.sin(a) * 115
            fd.line([(pcx, pcy), (bx, by)], fill=gold, width=22)
            fd.ellipse((bx - 16, by - 16, bx + 16, by + 16), fill=gold)
        fd.ellipse((pcx - 28, pcy - 28, pcx + 28, pcy + 28), fill=(255, 240, 170, 255), outline=steel, width=3)
        for k in range(6):
            ox = 510 + ((global_t * 210 + k * 34) % 145)
            oy = 530 + (k * 39) % 210
            fd.ellipse((ox - 9, oy - 9, ox + 9, oy + 9), outline=cyan, width=3)
        pt1, pt2 = (pcx, pcy - 95), (275, 630)

    elif template_name == "water_tank_pipe_analogy":
        fd.rounded_rectangle((115, 420, 325, 650), radius=18, fill=(18, 30, 48, 255), outline=steel_lt, width=5)
        w_lvl = 485 + math.sin(global_t * 2.5) * 10
        fd.rectangle((122, w_lvl, 318, 644), fill=(26, 138, 205, 185))
        fd.line([(122, w_lvl), (318, w_lvl)], fill=cyan, width=4)
        fd.rectangle((325, 585, 565, 625), fill=(18, 34, 54, 255), outline=steel_lt, width=4)
        fd.rectangle((525, 625, 565, 795), fill=(18, 34, 54, 255), outline=steel_lt, width=4)
        vx, vy = 435, 605
        is_open = (theme_mode != "danger")
        v_col = cyan if is_open else red
        gd.ellipse(((vx - 55)//4, (vy - 55)//4, (vx + 55)//4, (vy + 55)//4), fill=glow_acc)
        fd.ellipse((vx - 26, vy - 26, vx + 26, vy + 26), fill=steel_dk, outline=gold, width=5)
        fd.line([(vx, vy - 24), (vx, vy - 56)], fill=gold, width=6)
        fd.line([(vx - 30, vy - 56), (vx + 30, vy - 56)], fill=v_col, width=7)
        if is_open:
            for k in range(3):
                ax = 340 + ((global_t * 180 + k * 65) % 180)
                draw_arrow(fd, (ax, 605), (min(535, ax + 36), 605), cyan, width=4, head_len=10)
            for k in range(3):
                ay = 640 + ((global_t * 210 + k * 55) % 160)
                fd.ellipse((538, ay, 552, ay + 18), fill=cyan)
        else:
            fd.line([(vx, 585), (vx, 625)], fill=red, width=8)
            draw_arrow(fd, (335, 605), (402, 605), gold, width=4, head_len=10)
        pt1, pt2 = (220, 520), (vx, vy)

    elif template_name == "pressure_cooker_valve":
        gd.ellipse(((cx - 155)//4, (cy - 110)//4, (cx + 155)//4, (cy + 140)//4), fill=glow_acc)
        fd.rounded_rectangle((175, 575, 545, 855), radius=34, fill=steel, outline=steel_lt, width=6)
        fd.rounded_rectangle((198, 605, 522, 835), radius=20, fill=steel_dk, outline=(65, 92, 124, 220), width=2)
        fd.rounded_rectangle((545, 625, 650, 658), radius=10, fill=(28, 32, 42, 255), outline=steel_lt, width=3)
        fd.rectangle((202, 745, 518, 832), fill=(225, 115, 38, 175))
        for px in (260, 360, 460):
            py_s = 735 - ((global_t * 110 + px) % 90)
            draw_arrow(fd, (px, py_s + 36), (px, py_s), accent, width=4, head_len=11)
        lift = abs(math.sin(global_t * 6.5)) * 24
        fd.rounded_rectangle((165, 545, 555, 582), radius=14, fill=(45, 58, 80, 255), outline=gold, width=4)
        fd.rounded_rectangle((cx - 24, 480 - lift, cx + 24, 545 - lift), radius=8, fill=gold, outline=(255, 248, 210, 255), width=3)
        for st in range(5):
            su = (global_t * 1.4 + st * 0.2) % 1.0
            sy = 470 - lift - su * 130
            sr = 12 + su * 28
            sx = cx + math.sin(st * 1.9 + global_t * 4) * (16 + su * 45)
            fd.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), outline=cyan, width=3)
        pt1, pt2 = (cx, 505 - int(lift)), (360, 690)

    elif template_name == "bird_single_wire":
        wy = 695
        fd.line([(55, wy), (W - 55, wy)], fill=gold, width=8)
        for pi in range(6):
            px = 65 + ((global_t * 260 + pi * 105) % (W - 130))
            fd.ellipse((px - 7, wy - 7, px + 7, wy + 7), fill=accent)
        fd.line([(55, 845), (W - 55, 845)], fill=(65, 95, 130, 170), width=4)
        bob = math.sin(global_t * 3.5) * 4
        bx, by = cx, wy - 8 + bob
        gd.ellipse(((bx - 130)//4, (by - 155)//4, (bx + 130)//4, (by + 30)//4), fill=glow_acc)
        for fx in (bx - 24, bx + 24):
            fd.line([(fx, by - 40), (fx, wy)], fill=gold, width=6)
            fd.ellipse((fx - 10, wy - 6, fx + 10, wy + 10), fill=cyan, outline=gold, width=2)
        tail_w = math.sin(global_t * 4.2) * 8
        fd.polygon([(bx - 65, by - 75), (bx - 165, by - 35 + tail_w), (bx - 150, by - 12 + tail_w), (bx - 55, by - 48)],
                   fill=(24, 36, 56, 255), outline=cyan, width=4)
        fd.ellipse((bx - 88, by - 135, bx + 78, by - 35), fill=(32, 46, 70, 255), outline=gold, width=4)
        fd.arc((bx - 55, by - 115, bx + 55, by - 45), 10, 195, fill=cyan, width=4)
        hx, hy = bx + 64, by - 140 + math.sin(global_t * 2.5) * 4
        fd.ellipse((hx - 36, hy - 36, hx + 36, hy + 36), fill=(32, 46, 70, 255), outline=gold, width=4)
        fd.polygon([(hx + 32, hy - 10), (hx + 72, hy - 2), (hx + 32, hy + 12)], fill=gold)
        if (global_t % 3.4) < 3.25:
            fd.ellipse((hx + 6, hy - 14, hx + 20, hy), fill=cyan)
        pt1, pt2 = (hx, hy - 10), (bx - 24, wy)

    elif template_name == "bird_wing_short_circuit":
        y_top, y_bot = 545, 765
        fd.line([(55, y_top), (W - 55, y_top)], fill=red, width=7)
        fd.line([(55, y_bot), (W - 55, y_bot)], fill=gold, width=7)
        flap = math.sin(global_t * 9.0) * 18
        gd.ellipse(((cx - 210)//4, (cy - 140)//4, (cx + 210)//4, (cy + 140)//4), fill=(255, 65, 50, 195))
        fd.ellipse((cx - 42, cy - 55, cx + 42, cy + 55), fill=(36, 22, 28, 255), outline=gold, width=4)
        fd.ellipse((cx - 22, cy - 88, cx + 22, cy - 46), fill=(36, 22, 28, 255), outline=gold, width=3)
        lw_tip = (cx - 215, y_top + 4 + flap * 0.4)
        rw_tip = (cx + 215, y_bot - 4 - flap * 0.4)
        fd.polygon([(cx - 28, cy - 20), (cx - 120, cy - 85), lw_tip, (cx - 145, cy + 12), (cx - 32, cy + 25)],
                   fill=(42, 24, 30, 255), outline=red, width=4)
        fd.polygon([(cx + 28, cy - 20), (cx + 145, cy - 10), rw_tip, (cx + 120, cy + 85), (cx + 32, cy + 25)],
                   fill=(42, 24, 30, 255), outline=red, width=4)
        bolt = [lw_tip] + [
            (lw_tip[0] + (rw_tip[0] - lw_tip[0]) * (k / 9.0),
             lw_tip[1] + (rw_tip[1] - lw_tip[1]) * (k / 9.0) + math.sin(global_t * 42 + k * 2.7) * 20)
            for k in range(1, 9)
        ] + [rw_tip]
        fd.line(bolt, fill=(255, 245, 160, 255), width=6)
        pt1, pt2 = lw_tip, rw_tip

    else:
        fd.rounded_rectangle((110, 440, W - 110, 825), radius=24, fill=steel_dk, outline=steel_lt, width=4)
        draw_rivets(fd, (110, 440, W - 110, 825))
        fd.ellipse((185, 595, 235, 645), fill=gold)
        fd.ellipse((485, 595, 535, 645), fill=gold)
        trip_u = min(1.0, max(0.0, (local_t / max(0.5, scene_dur) - 0.25) * 2.2))
        arm_ang = -trip_u * 0.78
        end_x = 210 + math.cos(arm_ang) * 295
        end_y = 620 + math.sin(arm_ang) * 295
        fd.line([(210, 620), (end_x, end_y)], fill=accent, width=10)
        gd.ellipse((int(end_x)//4 - 18, int(end_y)//4 - 18, int(end_x)//4 + 18, int(end_y)//4 + 18), fill=glow_acc)
        wpts = [(wx, 760 + math.sin(wx * 0.06 + global_t * 18.0) * (32 if trip_u < 0.35 else 4)) for wx in range(140, W - 140, 12)]
        fd.line(wpts, fill=green if trip_u >= 0.35 else red, width=4)
        pt1, pt2 = (int(end_x), int(end_y)), (360, 760)

    if impact and local_t < 0.45:
        ru = local_t / 0.45
        rr = int(35 + ru * 280)
        ra = int((1.0 - ru) * 220)
        fd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(accent[0], accent[1], accent[2], ra), width=5)

    draw_cad_callout(fd, pt1, (205, 355), callout_1, gold)
    draw_cad_callout(fd, pt2, (515, 905), callout_2, accent)

    glow_low = glow_low.filter(ImageFilter.GaussianBlur(radius=10))
    glow_hi = glow_low.resize((W, H), Image.BILINEAR)
    comp = Image.alpha_composite(bg_img, glow_hi)
    comp = Image.alpha_composite(comp, fg)

    if impact and local_t < 0.20:
        k = 1.0 - (local_t / 0.20)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (255, 225, 165, int(k * 65))))

    if local_t < 0.14:
        a = int((1.0 - local_t / 0.14) * 185)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (0, 0, 0, a)))
    elif (scene_dur - local_t) < 0.12:
        a = int((1.0 - max(0.0, scene_dur - local_t) / 0.12) * 185)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (0, 0, 0, a)))

    return comp

def build_karaoke_subtitles(scenes, timings):
    blocks = []
    for sc, (t0, t1, dur) in zip(scenes, timings):
        txt = sanitize_ascii(str(sc.get("subtitle_hinglish") or "").strip().replace("\n", " "))
        words = txt.split()
        if not words:
            continue
        chunks = [words[i:i + 3] for i in range(0, len(words), 3)]
        step = dur / max(1, len(chunks))
        for ci, wlist in enumerate(chunks):
            bs = t0 + ci * step
            be = min(t1, t0 + (ci + 1) * step)
            blocks.append((bs, be, wlist))
    return blocks

def draw_karaoke_subtitle(img_rgba, wlist, bs, be, gt):
    if not wlist:
        return
    u = min(0.999, max(0.0, (gt - bs) / max(0.05, be - bs)))
    active_i = int(u * len(wlist))
    disp_words = [w.upper() for w in wlist]

    d = ImageDraw.Draw(img_rgba)
    base_sz = 42
    sp = 14
    while base_sz >= 26:
        f_norm = get_font(base_sz)
        f_pop = get_font(base_sz + 5)
        widths, heights = [], []
        for idx, w in enumerate(disp_words):
            f = f_pop if idx == active_i else f_norm
            bb = d.textbbox((0, 0), w, font=f)
            widths.append(bb[2] - bb[0])
            heights.append(bb[3] - bb[1])
        total_w = sum(widths) + sp * (len(disp_words) - 1)
        if total_w <= W - 88:
            break
        base_sz -= 3
        sp = max(8, sp - 1)

    max_h = max(heights) if heights else 40
    x0 = (W - total_w) // 2
    y_center = 1072

    pad_x, pad_y = 22, 12
    d.rounded_rectangle(
        (x0 - pad_x, y_center - max_h // 2 - pad_y, x0 + total_w + pad_x, y_center + max_h // 2 + pad_y),
        radius=16, fill=(8, 12, 22, 235), outline=(52, 218, 255, 220), width=2
    )

    cx = x0
    for idx, w in enumerate(disp_words):
        is_act = (idx == active_i)
        f = f_pop if is_act else f_norm
        wy = y_center - heights[idx] // 2 - (3 if is_act else 0)
        for ox, oy in ((-2,0),(2,0),(0,-2),(0,2)):
            d.text((cx + ox, wy + oy), w, font=f, fill=(0, 0, 0, 245))
        col = (255, 214, 58, 255) if is_act else (245, 248, 255, 255)
        d.text((cx, wy), w, font=f, fill=col)
        cx += widths[idx] + sp

def draw_progress_bar(img_rgba, progress):
    d = ImageDraw.Draw(img_rgba)
    d.rectangle((0, H - 8, W, H), fill=(18, 26, 40, 255))
    bw = int(W * min(1.0, max(0.0, progress)))
    d.rectangle((0, H - 8, bw, H), fill=(52, 218, 255, 255))

def pick_unique_templates(scenes):
    chosen = []
    used = set()
    generic_rotation = [
        "split_vs_comparison",
        "micro_atomic_zoom",
        "force_stress_heatmap",
        "analog_gauge_dashboard",
        "gearbox_hydraulic_cutaway",
        "failsafe_circuit_breaker",
    ]
    for idx, sc in enumerate(scenes):
        tpl = str(sc.get("visual_template", "")).strip().lower()
        if tpl not in CUTAWAY_TEMPLATES or tpl in used:
            picked = None
            for cand in generic_rotation + CUTAWAY_TEMPLATES:
                if cand not in used:
                    picked = cand
                    break
            tpl = picked or CUTAWAY_TEMPLATES[idx % len(CUTAWAY_TEMPLATES)]
        used.add(tpl)
        chosen.append(tpl)
    return chosen

def render_cutaway_reel(script_obj, voice_style, watermark):
    scenes = script_obj["scenes"][:15]
    scene_auds, voice_eng = synth_all_scenes_consistent_voice(scenes, voice_style)
    impact_flags = [bool(sc.get("impact_sfx", i in (1, 4, 8, len(scenes)))) for i, sc in enumerate(scenes, 1)]

    mix_wav = os.path.join(WORK_DIR, "master_audio.wav")
    timings, total_dur, lip_env = build_cinematic_audio(scene_auds, impact_flags, mix_wav)
    subs = build_karaoke_subtitles(scenes, timings)
    log(f"Master Audio + BGM ready: {total_dur:.1f}s ({len(lip_env)} frames | Locked Voice: {voice_eng})")

    flow_clips = find_flow_pro_clips()
    decoded_flow = {}
    if flow_clips:
        log(f"=== GOOGLE FLOW PRO CLIPS DETECTED ({len(flow_clips)} files in {FLOW_CLIPS_DIR}/)! Mixing real clips! ===")
        for idx, (t0, t1, sdur) in enumerate(timings):
            if idx < len(flow_clips):
                nf = max(1, int(math.ceil(sdur * FPS)) + 2)
                frames_f = decode_video_clip_frames(flow_clips[idx], nf)
                if frames_f:
                    decoded_flow[idx] = frames_f

    bgs = {
        "blueprint": make_cad_blueprint_bg("blueprint"),
        "danger": make_cad_blueprint_bg("danger"),
        "safe": make_cad_blueprint_bg("safe"),
    }

    wm_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if watermark.strip():
        wf = get_font(24, mono=True)
        wd = ImageDraw.Draw(wm_layer)
        wtxt = sanitize_ascii(watermark.strip())
        wbb = wd.textbbox((0, 0), wtxt, font=wf)
        wd.text(((W - (wbb[2] - wbb[0])) // 2, 1180), wtxt, font=wf, fill=(165, 188, 216, 200))

    templates = pick_unique_templates(scenes)
    top_title = str(script_obj.get("top_title") or script_obj.get("topic_slug") or "ENGINEERING").strip()
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", script_obj.get("topic_slug", "cad_reel")).strip("_")[:32] or "cad_reel"
    out_mp4 = os.path.join(OUT_DIR, f"{slug}.mp4")

    log(f"=== STEP 3: RENDERING 24FPS HIGH-DETAIL MULTI-VIEW REEL -> {out_mp4} ===")
    log(f"Unique Scenes ({len(templates)}): {' -> '.join(templates)}")

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", mix_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "128k",
        "-shortest", "-movflags", "+faststart", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n_frames = len(lip_env)
    sub_ptr = 0
    t_start = time.time()

    for fidx in range(n_frames):
        gt = fidx / FPS
        s_idx = len(timings) - 1
        for i, (t0, t1, _) in enumerate(timings):
            if gt < t1:
                s_idx = i
                break
        t0, t1, sdur = timings[s_idx]
        sc = scenes[s_idx]
        lt = max(0.0, gt - t0)

        tmode = str(sc.get("theme_mode", "")).strip().lower()
        if tmode not in ("danger", "safe", "blueprint"):
            tmode = "danger" if s_idx in (0, 1, 7) else ("safe" if s_idx >= len(scenes) - 2 else "blueprint")

        if s_idx in decoded_flow:
            flist = decoded_flow[s_idx]
            frame = flist[min(len(flist) - 1, int(lt * FPS))].convert("RGBA")
        else:
            frame = render_cutaway_diagram(
                bgs[tmode],
                templates[s_idx],
                sc.get("callout_1", "PRIMARY CORE"),
                sc.get("callout_2", "SAFETY LAYER"),
                tmode, lt, sdur, gt, impact=impact_flags[s_idx]
            )
            draw_hud_header(
                frame,
                top_title,
                sc.get("phase_tag", f"{s_idx+1:02d} ANALYSIS"),
                sc.get("metric_value", "100%"),
                sc.get("metric_label", "SYSTEM SPEC"),
                tmode, lt, lip_env[fidx], s_idx, len(scenes)
            )

        frame = Image.alpha_composite(frame, wm_layer)

        while sub_ptr < len(subs) and gt >= subs[sub_ptr][1]:
            sub_ptr += 1
        if sub_ptr < len(subs) and subs[sub_ptr][0] <= gt < subs[sub_ptr][1]:
            bs, be, wlist = subs[sub_ptr]
            draw_karaoke_subtitle(frame, wlist, bs, be, gt)

        draw_progress_bar(frame, gt / max(0.1, total_dur))
        proc.stdin.write(frame.convert("RGB").tobytes())
        if fidx > 0 and fidx % (FPS * 10) == 0:
            log(f"  -> Rendered {gt:.0f}s / {total_dur:.0f}s ({time.time() - t_start:.1f}s elapsed)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed (exit {rc})")

    log(f"=== FINAL HIGH-DETAIL REEL READY: {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.1f} MB, {total_dur:.1f}s) ===")
    return out_mp4

# ================= BEST VIRAL TIME SCHEDULER (IST) =================

def get_target_viral_time_ist(upload_time_mode):
    now_ist = datetime.datetime.now(IST)
    mode = (upload_time_mode or "immediate").strip().lower()
    if mode == "immediate":
        return None, "Immediate (Right Now)"
    fixed_map = {
        "morning_9am_ist": (9, 2, "Morning Scroll Peak (9:02 AM IST)"),
        "afternoon_1pm_ist": (13, 2, "Afternoon Lunch Peak (1:02 PM IST)"),
        "evening_6pm_ist": (18, 2, "Evening Break Peak (6:02 PM IST)"),
        "prime_8pm_ist": (20, 2, "Prime Viral Peak #1 (8:02 PM IST)"),
        "night_9_30pm_ist": (21, 32, "Dinner & Night Peak (9:32 PM IST)"),
    }
    if mode in fixed_map:
        hh, mm, label = fixed_map[mode]
        target = now_ist.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now_ist + datetime.timedelta(minutes=2):
            target += datetime.timedelta(days=1)
        return target, f"{label} -> {target.strftime('%d %b %I:%M %p IST')}"
    upcoming = []
    for day_offset in (0, 1):
        day_dt = now_ist + datetime.timedelta(days=day_offset)
        for hh, mm, label in VIRAL_SLOTS_IST:
            cand = day_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand > now_ist + datetime.timedelta(minutes=2):
                upcoming.append((cand, label))
    upcoming.sort(key=lambda x: x[0])
    target, label = upcoming[0]
    return target, f"Auto Viral Slot: {label} -> {target.strftime('%d %b %I:%M %p IST')}"

def wait_until_viral_slot(target_ist, max_wait_sec=9000):
    if target_ist is None:
        return
    wait_sec = (target_ist - datetime.datetime.now(IST)).total_seconds()
    if wait_sec <= 5:
        return
    if wait_sec > max_wait_sec:
        log(f"  -> SMART TIMEOUT GUARD: Slot ({target_ist.strftime('%I:%M %p IST')}) >2.5h away. Uploading now!")
        return
    log(f"  -> VIRAL TIME HOLD: Waiting {int(round(wait_sec/60))} min(s) until {target_ist.strftime('%I:%M %p IST')}...")
    deadline = time.time() + wait_sec
    while True:
        rem = deadline - time.time()
        if rem <= 0:
            break
        time.sleep(min(300, rem))
        rem_after = deadline - time.time()
        if rem_after > 20:
            log(f"     [Viral Timer] {datetime.datetime.now(IST).strftime('%I:%M %p IST')} | Uploading in {int(round(rem_after/60))} min(s)...")

# ================= AUTO UPLOAD ENGINE (YOUTUBE + DIRECT META INSTAGRAM) =================

def get_youtube_access_token():
    global _YT_ACCESS_TOKEN
    if _YT_ACCESS_TOKEN:
        return _YT_ACCESS_TOKEN
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    csec = os.environ.get("YT_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        log("  -> YOUTUBE SKIPPED: YT secrets missing.")
        return None
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={"client_id": cid, "client_secret": csec, "refresh_token": rtok, "grant_type": "refresh_token"},
        timeout=30,
    )
    if r.status_code != 200:
        log(f"  -> YOUTUBE AUTH ERROR ({r.status_code}): {r.text[:250]}")
        return None
    _YT_ACCESS_TOKEN = r.json().get("access_token")
    return _YT_ACCESS_TOKEN

def upload_to_youtube(mp4_path, yt_title, ig_caption, hashtags, privacy="public", publish_at_ist=None):
    token = get_youtube_access_token()
    if not token:
        return False
    clean_t = (yt_title or "Engineering Mystery ⚙️").strip()
    title = f"{clean_t[:88].strip()} #shorts" if "#shorts" not in clean_t.lower() else clean_t[:98]
    tags_line = hashtags if "#shorts" in hashtags.lower() else f"#shorts {hashtags}"
    desc = f"{ig_caption.strip()}\n\n{tags_line}".strip()
    tag_list = [t.lstrip("#") for t in tags_line.split() if t.startswith("#")][:10] or ["shorts", "engineering", "science"]

    status_obj = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    sched_note = privacy
    if publish_at_ist is not None and privacy == "public":
        if (publish_at_ist - datetime.datetime.now(IST)).total_seconds() >= 1140:
            status_obj["privacyStatus"] = "private"
            status_obj["publishAt"] = publish_at_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            sched_note = f"scheduled {publish_at_ist.strftime('%d %b %I:%M %p IST')}"

    meta = {"snippet": {"title": title, "description": desc, "tags": tag_list, "categoryId": "28"}, "status": status_obj}
    fsize = os.path.getsize(mp4_path)
    init_r = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(fsize),
            "X-Upload-Content-Type": "video/mp4",
        },
        data=json.dumps(meta),
        timeout=45,
    )
    if init_r.status_code not in (200, 201):
        log(f"  -> YOUTUBE INIT ERROR ({init_r.status_code}): {init_r.text[:250]}")
        return False
    with open(mp4_path, "rb") as fh:
        up_r = requests.put(
            init_r.headers.get("Location"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4", "Content-Length": str(fsize)},
            data=fh,
            timeout=300,
        )
    if up_r.status_code in (200, 201):
        j = up_r.json()
        log(f"  -> YOUTUBE UPLOADED ({sched_note} | actual={j.get('status',{}).get('privacyStatus')}): https://youtube.com/shorts/{j.get('id','')}")
        return True
    log(f"  -> YOUTUBE UPLOAD ERROR ({up_r.status_code}): {up_r.text[:250]}")
    return False

def host_temp_public_mp4(mp4_path):
    hosts = [
        ("catbox", "https://catbox.moe/user/api.php", {"reqtype": "fileupload"}, "fileToUpload"),
        ("litterbox", "https://litterbox.catbox.moe/resources/internals/api.php", {"reqtype": "fileupload", "time": "1h"}, "fileToUpload"),
        ("uguu", "https://uguu.se/upload", {}, "files[]"),
        ("0x0", "https://0x0.st", {}, "file"),
        ("tmpfiles", "https://tmpfiles.org/api/v1/upload", {}, "file"),
    ]
    for name, url, data, field in hosts:
        try:
            with open(mp4_path, "rb") as fh:
                r = requests.post(url, headers=UA_HEADERS, data=data, files={field: (os.path.basename(mp4_path), fh, "video/mp4")}, timeout=180)
            txt = (r.text or "").strip()
            if name in ("catbox", "litterbox", "0x0") and r.status_code == 200 and txt.startswith("https://"):
                log(f"  -> Temp host ({name}) OK: {txt}")
                return txt
            if name == "uguu" and r.status_code == 200 and txt.startswith("{"):
                files_arr = r.json().get("files", [])
                if files_arr and files_arr[0].get("url"):
                    u = files_arr[0]["url"].replace("\\/", "/")
                    log(f"  -> Temp host ({name}) OK: {u}")
                    return u
            if name == "tmpfiles" and r.status_code == 200 and txt.startswith("{"):
                raw_u = r.json().get("data", {}).get("url", "")
                if raw_u:
                    u = raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
                    log(f"  -> Temp host ({name}) OK: {u}")
                    return u
            log(f"  -> Temp host ({name}) HTTP {r.status_code}: {txt[:120]}")
        except Exception as e:
            log(f"  -> Temp host ({name}) note: {str(e)[:120]}")
    return None

def upload_to_instagram(mp4_path, ig_caption, hashtags):
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    if not (token and ig_id):
        log("  -> INSTAGRAM SKIPPED: IG secrets missing.")
        return False

    host = "https://graph.facebook.com/v22.0" if token.startswith("EAA") else "https://graph.instagram.com/v22.0"
    cap = f"{ig_caption.strip()}\n\n{hashtags}".strip()[:2100]
    fsize = os.path.getsize(mp4_path)
    cid = None

    cr = requests.post(
        f"{host}/{ig_id}/media",
        data={"media_type": "REELS", "upload_type": "resumable", "caption": cap, "share_to_feed": "true", "access_token": token},
        timeout=60,
    )
    cr_txt = (cr.text or "")[:300]
    if cr.status_code == 200 and cr_txt.startswith("{") and "id" in cr.json():
        cj = cr.json()
        cid = cj["id"]
        up_uri = cj.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v22.0/{cid}"
        log(f"  -> Instagram resumable container ({cid}). Uploading {fsize/(1024*1024):.1f} MB directly to Meta...")
        with open(mp4_path, "rb") as fh:
            ur = requests.post(
                up_uri,
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(fsize), "Content-Type": "application/octet-stream"},
                data=fh,
                timeout=240,
            )
        if ur.status_code != 200:
            log(f"  -> Direct Meta binary upload note ({ur.status_code}): {(ur.text or '')[:220]}")
            cid = None
        else:
            log("  -> Direct Meta upload complete! Processing Reel...")
    else:
        log(f"  -> Instagram resumable init note ({cr.status_code}): {cr_txt}")
        if any(k in cr_txt.lower() for k in ("oauthexception", "expired", "invalid oauth", "session has expired", "error validating access token", "api access blocked")):
            log("  -> INSTAGRAM AUTH/BLOCK ERROR: Meta Developer App / IG Account settings check kara.")
            return False

    if not cid:
        pub_url = host_temp_public_mp4(mp4_path)
        if not pub_url:
            log("  -> INSTAGRAM ERROR: All temp hosts failed.")
            return False
        cr2 = requests.post(
            f"{host}/{ig_id}/media",
            data={"media_type": "REELS", "video_url": pub_url, "caption": cap, "share_to_feed": "true", "access_token": token},
            timeout=60,
        )
        if cr2.status_code != 200 or "id" not in cr2.json():
            log(f"  -> INSTAGRAM CONTAINER ERROR ({cr2.status_code}): {cr2.text[:300]}")
            return False
        cid = cr2.json()["id"]
        log(f"  -> Instagram URL container ({cid}). Processing...")

    status = "IN_PROGRESS"
    for _ in range(55):
        time.sleep(6)
        sr = requests.get(f"{host}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=30)
        if sr.status_code == 200:
            sj = sr.json()
            status = sj.get("status_code", "")
            if status == "FINISHED":
                break
            if status in ("ERROR", "EXPIRED"):
                log(f"  -> INSTAGRAM PROCESSING FAILED: {sj}")
                return False
    if status != "FINISHED":
        log(f"  -> INSTAGRAM TIMEOUT: status={status}")
        return False

    pr = requests.post(f"{host}/{ig_id}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=60)
    if pr.status_code == 200 and "id" in pr.json():
        log(f"  -> INSTAGRAM REEL PUBLISHED AT {datetime.datetime.now(IST).strftime('%d %b %I:%M %p IST')}! Media ID: {pr.json()['id']}")
        return True
    log(f"  -> INSTAGRAM PUBLISH ERROR ({pr.status_code}): {pr.text[:300]}")
    return False

def handle_auto_upload(mp4_path, script_obj, mode, upload_time_mode):
    if mode == "off":
        return
    target_ist, slot_desc = get_target_viral_time_ist(upload_time_mode)
    log(f"=== STEP 4: UPLOAD PLAN -> {slot_desc} ===")
    want_yt = mode in ("youtube_public", "youtube_unlisted", "both_public", "both_yt_unlisted")
    want_ig = mode in ("instagram", "both_public", "both_yt_unlisted")
    yt_priv = "unlisted" if "unlisted" in mode else "public"
    yt_t = script_obj.get("yt_title", "Engineering Mystery ⚙️ #shorts")
    ig_c = script_obj.get("ig_caption", yt_t)
    tags = script_obj.get("hashtags", "#shorts #engineering #science #hindifacts")

    if want_yt and not want_ig and yt_priv == "public" and target_ist is not None:
        if (target_ist - datetime.datetime.now(IST)).total_seconds() >= 1140:
            upload_to_youtube(mp4_path, yt_t, ig_c, tags, privacy="public", publish_at_ist=target_ist)
            return

    if target_ist is not None:
        wait_until_viral_slot(target_ist)
    if want_yt:
        upload_to_youtube(mp4_path, yt_t, ig_c, tags, privacy=yt_priv, publish_at_ist=None)
    if want_ig:
        upload_to_instagram(mp4_path, ig_c, tags)

def main():
    is_sched = (os.environ.get("GITHUB_EVENT_NAME", "").strip() == "schedule")
    niche = (os.environ.get("NICHE", "") or "viral_engineering_hindi").strip().lower()
    custom_topic = os.environ.get("CUSTOM_TOPIC", "").strip()
    voice_style = (os.environ.get("VOICE_STYLE", "") or "male_deep_viral").strip().lower()
    watermark = os.environ.get("WATERMARK", "").strip()
    upload_mode = (os.environ.get("AUTO_UPLOAD", "") or "both_public").strip().lower()
    upload_time_mode = (os.environ.get("UPLOAD_TIME", "") or ("auto_viral_ist" if is_sched else "immediate")).strip().lower()
    try:
        target_sec = int(float(os.environ.get("DURATION_SEC", "") or "120"))
    except Exception:
        target_sec = 120

    hist = load_history()
    script_obj = generate_viral_script(niche, custom_topic, hist.get("topics", []), target_sec=target_sec)
    out_mp4 = render_cutaway_reel(script_obj, voice_style, watermark)
    handle_auto_upload(out_mp4, script_obj, upload_mode, upload_time_mode)

    slug = str(script_obj.get("topic_slug", "")).strip()
    if slug and slug not in hist["topics"]:
        hist["topics"].append(slug)
        save_history(hist)
        log(f"Saved '{slug}' to {HISTORY_FILE} (never repeats!).")

    log("=== 100% ORIGINAL VOICE & MULTI-VIEW ENGINEERING AUTO-PILOT COMPLETE! ===")

if __name__ == "__main__":
    main()
