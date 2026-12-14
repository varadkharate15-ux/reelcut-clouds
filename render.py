import os, sys, re, json, math, time, random, datetime, wave, array, base64, asyncio, subprocess, urllib.request, urllib.error
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

OUT_DIR = "exports"
WORK_DIR = "ai_work"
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

EDUCATIONAL_TOPIC_SEEDS = [
    "Why Jet Engine Blades Don't Melt Inside 2,000C Fire (Film Cooling Secret)",
    "Why Indian Train Passengers Don't Get Electrocuted by 25,000V Wires in Heavy Rain",
    "How Deep-Sea Submarines Survive Crushing 400-Bar Ocean Pressure Without Imploding",
    "Why Birds Sitting on 4,00,000V Live Power Lines Don't Get Shocked (Until They Spread Wings)",
    "How 100-Floor Skyscraper Elevators Stop Automatically Even If Every Cable Snaps",
    "Why Airplane Tires Don't Burst When 400 Tons Slam Into Runway at 280 km/h",
    "How Burj Khalifa Survives 150 km/h Desert Wind Without Cracking or Swaying",
    "Why Giant Container Ships Don't Flip Over in 20-Meter Ocean Storm Waves",
    "Why Railway Tracks Don't Buckle or Snap in 50C Indian Summer Heat",
    "How Space Rocket Nozzles Survive 3,300C Exhaust Without Vaporizing",
    "Why Airplane Windows Always Have a Tiny Hole at the Bottom (Cabin Pressure Secret)",
    "How Giant Concrete Dam Gates Hold Back Billions of Liters of Water Effortlessly",
    "Why Your Phone Battery Heats Up & How Lithium-Ion Thermal Runaway Actually Works",
    "Why We See Lightning First and Hear Thunder Seconds Later (Physics Explained Simply)",
    "How Noise-Cancelling Headphones Erase Outside Sound Using Anti-Sound Waves",
    "Why Bridges Have Small Metal Gaps That Make a Thump Sound When Cars Drive Over",
]

STICKMAN_SCENES = [
    "hook_shocked",
    "myth_wrong",
    "teacher_board",
    "machine_explainer",
    "micro_magnifier",
    "analogy_prop",
    "brain_eureka",
    "versus_split",
    "danger_panic",
    "shield_safe",
    "mind_blown",
    "cta_subscribe",
]

NICHE_PROFILES = {
    "viral_engineering_hindi": {
        "label": "Stickman Educational Engineering & Science Explainer (Hindi)",
        "prompt_focus": "Fun, crystal-clear stickman educational explainers on real-world engineering, everyday physics, trains, airplanes, submarines, electricity, space, and awesome machines.",
        "tags": "#shorts #science #engineering #education #hindifacts #stickman",
        "tone": "friendly, funny, super-clear smart friend explaining mind-blowing science in crisp conversational Hindi",
    },
    "dark_psychology_hindi": {
        "label": "Stickman Dark Psychology & Human Behavior (Hindi)",
        "prompt_focus": "Sharp educational psychology lessons: spotting manipulation, reading body language, cognitive biases, silent confidence, and social intelligence.",
        "tags": "#shorts #psychology #mindfacts #education #hindifacts #stickman",
        "tone": "sharp, intriguing, relatable conversational Hindi",
    },
    "human_mind_facts_hindi": {
        "label": "Stickman Brain Science & Daily Life Psychology (Hindi)",
        "prompt_focus": "Relatable brain science: why we forget names, why 3 AM thoughts feel intense, how memory tricks us, procrastination science, and dopamine loops.",
        "tags": "#shorts #brainfacts #science #psychology #hindifacts #stickman",
        "tone": "curious, fun, relatable conversational Hindi",
    },
    "scary_mysteries_hindi": {
        "label": "Stickman Creepy Science & Weird Mysteries (Hindi)",
        "prompt_focus": "Spine-tingling real science mysteries: deep-sea creatures, sleep paralysis science, bizarre space phenomena, and eerie engineering glitches.",
        "tags": "#shorts #mystery #science #education #hindifacts #stickman",
        "tone": "suspenseful, curious, gripping storytelling in Hindi",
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

def pick_fresh_edu_seed(past_topics):
    past_low = " ".join(str(x).lower() for x in (past_topics or []))
    fresh = []
    for seed in EDUCATIONAL_TOPIC_SEEDS:
        kws = [w for w in re.sub(r"[^a-z0-9\s]", " ", seed.lower()).split() if len(w) >= 5 and w not in ("giant", "heavy", "without", "inside", "survive", "steel", "indian", "water", "power", "small")]
        if sum(1 for k in kws[:4] if k in past_low) == 0:
            fresh.append(seed)
    return random.choice(fresh if fresh else EDUCATIONAL_TOPIC_SEEDS)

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

# ================= STEP 1: GEMINI EDUCATIONAL STICKMAN STORYBOARD DIRECTOR =================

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
    is_edu = (niche_key == "viral_engineering_hindi")

    num_scenes = max(8, min(10, int(round(target_sec / 12.0))))
    total_words_min = int(target_sec * 2.30)
    total_words_max = int(target_sec * 2.60)
    words_per_scene = max(20, int(round((total_words_min + total_words_max) / (2.0 * num_scenes))))

    if custom_topic:
        topic_rule = f'Use this exact educational topic: "{custom_topic}"'
    elif is_edu:
        seed = pick_fresh_edu_seed(past_topics)
        log(f"  -> Auto-Selected Fresh Educational Topic: {seed}")
        topic_rule = f'Create an engaging stickman educational explainer on this FRESH topic: "{seed}". NEVER repeat past topics: [{avoid_list}].'
    else:
        topic_rule = f"Invent 1 FRESH, super-engaging stickman educational/explainer topic in: {prof['prompt_focus']}. NEVER repeat: [{avoid_list}]."

    scene_guide = """STICKMAN EDUCATIONAL SCENE GUIDE (Pick the BEST scene for each beat — NEVER repeat the same scene back-to-back!):
   - "hook_shocked": Stickman wide-eyed hands on head with big glowing question marks & bold stat bubble. Best for Scene 1 Hook!
   - "myth_wrong": Stickman pointing at a giant red crossed-out MYTH chalkboard card with sweat drops. Best for Scene 2 Myth Buster!
   - "teacher_board": Stickman professor with pointer stick teaching beside a glowing Chalkboard Card (uses "board_heading", "board_line_1", "board_line_2"). Best for crisp Science/Fact breakdowns!
   - "machine_explainer": Stickman in yellow safety helmet pointing at an animated educational sketch (fire, electric, water, air, gear, or brain via "prop_type").
   - "micro_magnifier": Stickman holding a giant magnifying glass zooming into moving atoms/electrons/waves! Best for hidden micro-physics!
   - "analogy_prop": Stickman demonstrating a relatable Desi everyday analogy.
   - "brain_eureka": Stickman with a giant glowing golden Lightbulb popping above his head with rays! Best for revealing the secret genius idea!
   - "versus_split": Two stickmen side-by-side comparing Left ("WRONG WAY") vs Right ("SCIENCE WAY")!
   - "danger_panic": Stickman running in funny panic with warning signs chasing him! Best for scary twist / what-if danger!
   - "shield_safe": Cool stickman with sunglasses standing calmly behind a glowing green/cyan protective force-field deflecting danger! Best for Backup Failsafe!
   - "mind_blown": Stickman with mind-blown glowing cosmic star burst! Best for the wow realization!
   - "cta_subscribe": Friendly smiling stickman waving and pointing down at a pulsing SUBSCRIBE button! Best for Final Scene!"""

    arch_rules = f"""STRICT {target_sec}-SECOND EDUCATIONAL STICKMAN STORYTELLING RULES:
1. Write EXACTLY {num_scenes} fun, punchy educational scenes totaling **{total_words_min} to {total_words_max} Hindi words** (~{words_per_scene} spoken words per scene).
2. Scene 1 (Hook): Start immediately with `"सोचो यार..."` or `"क्या आपने कभी सोचा है यार..."` + a crazy real number + curiosity question (`hook_shocked`).
3. Scene 2 (Myth Buster): Bust what 99% people wrongly guess (`myth_wrong`).
4. Scenes 3-4 (Real Science + Genius Secret): Explain the real hidden physics/science simply (`teacher_board`, `brain_eureka`, or `micro_magnifier`).
5. Scenes 5-6 (Desi Analogy + Step-by-Step): Explain using an everyday Indian example (tawa, pressure cooker, pani ki tanki, chhata, rubber chappal) (`analogy_prop`, `versus_split`, or `machine_explainer`).
6. Scene 7-8 (The Scary Twist + Smart Failsafe): Drop a surprising edge case (`danger_panic`) and how smart science/engineering solves it (`shield_safe`).
7. Final Scene (Wow Payoff + CTA): Wrap up the lesson in 1 crisp memorable line + `"ऐसी ही मज़ेदार साइंस और नॉलेज के लिए सब्सक्राइब ज़रूर करें!"` (`cta_subscribe`).
8. STRICT ASCII RULE: "top_title", "subtitle_hinglish", "board_heading", "board_line_1", "board_line_2", and "stat_badge" MUST use **ASCII English/Roman letters & digits ONLY** (zero Devanagari, zero emojis)! Keep "board_heading" <= 18 chars and each "board_line" <= 24 chars!"""

    example_json = """{
  "topic_slug": "Why Jet Engine Blades Dont Melt",
  "top_title": "2,000C JET SECRET",
  "yt_title": "2,000°C आग में Jet Engine पिघलता क्यों नहीं? ✈️🤯 #shorts",
  "ig_caption": "लोहा 1,500°C पर पानी बन जाता है, फिर 2,000°C की आग में जेट इंजन कैसे चलता है? आसान भाषा में समझो! 👇",
  "hashtags": "#shorts #science #engineering #education #hindifacts",
  "scenes": [
    {
      "stickman_scene": "hook_shocked",
      "prop_type": "fire",
      "stat_badge": "2,000 C FIRE",
      "board_heading": "IMPOSSIBLE HEAT",
      "board_line_1": "STEEL MELTS: 1,500 C",
      "board_line_2": "JET CORE: 2,000 C!",
      "theme": "alert",
      "impact_sfx": true,
      "narration_hindi": "सोचो यार, हवाई जहाज़ के जेट इंजन के अंदर दो हज़ार डिग्री की आग जल रही होती है। सीधा साइंस तो यही कहेगा कि इतनी गर्मी में इंजन के पंखे एक सेकंड में पिघल जाने चाहिए!",
      "subtitle_hinglish": "Socho yaar, jet engine ke andar 2,000 degree ki aag jal rahi hoti hai!"
    }
  ]
}"""

    prompt = f"""You are India's #1 Educational Stickman Shorts & Reels creator (Sam O'Nella + Kurzgesagt + Hindi Science Explainer style, 98% retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{topic_rule}

{arch_rules}

{scene_guide}
Also set for each scene:
- "prop_type": one of "electric", "fire", "water", "air", "gear", "brain" (matches the topic).
- "theme": "chalkboard" (dark slate + cyan/gold), "alert" (dark crimson + red/amber on myth/danger), or "eureka" (deep teal + emerald/gold on secret/failsafe/CTA).
- "stat_badge": crisp bold badge text (e.g. "2,000 C", "25,000 V", "MYTH BUSTED", "100% SAFE").
- "board_heading", "board_line_1", "board_line_2": ultra-short educational points shown on the chalkboard/cards in the scene!
- "impact_sfx": true on 3-4 key punch scenes, false otherwise.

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
                        log(f"=== STEP 1: STICKMAN EDU STORYBOARD ({model_name}) -> {obj.get('topic_slug')} ({len(obj['scenes'])} scenes, ~{w_cnt} words) ===")
                        return obj
        except urllib.error.HTTPError as e:
            log(f"Gemini script ({model_name}) HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:180]}")
            if e.code == 429:
                time.sleep(2)
        except Exception as e:
            log(f"Gemini script ({model_name}) error: {e}")

    raise RuntimeError("Gemini script generation failed on all models. Check GEMINI_API_KEY.")

# ================= STEP 2: ORIGINAL GEMINI CHARON VOICE (3-BATCH SMART SYNTHESIS -> ZERO VOICE SHIFT!) =================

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

    log(f"  -> VOICE LOCK VERIFIED: 100% ORIGINAL GEMINI CHARON across all {n} scenes!")
    return scene_wavs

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
    except Exception:
        pass
    return False

def synth_all_scenes_consistent_voice(scenes, voice_style):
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
            w_len = int(0.20 * sr)
            w_start = max(0, start_i - int(0.10 * sr))
            lp = 0.0
            for k in range(w_len):
                pos = w_start + k
                if pos >= total_s:
                    break
                u = k / w_len
                env = math.sin(u * math.pi) ** 1.4
                lp = lp + (0.06 + 0.24 * env) * (rng.uniform(-1.0, 1.0) - lp)
                sfx[pos] += lp * env * 2000.0
        if idx == 0 or (idx < len(impact_flags) and impact_flags[idx]):
            b_len = int(0.42 * sr)
            phase = 0.0
            for k in range(b_len):
                pos = start_i + k
                if pos >= total_s:
                    break
                u = k / b_len
                freq = 105.0 * (0.42 ** u)
                phase += 2.0 * math.pi * freq / sr
                env = math.exp(-5.2 * u) * min(1.0, k / 150.0)
                sfx[pos] += math.sin(phase) * env * 3200.0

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
            (261.63, 329.63, 392.00, 523.25),
            (220.00, 261.63, 329.63, 440.00),
            (174.61, 220.00, 261.63, 349.23),
            (196.00, 246.94, 293.66, 392.00),
        ]
        note_dur = 0.42
        fade_out_s = int(1.6 * sr)
        for i in range(total_s):
            t = i / sr
            fi = min(n_frames - 1, int(i / spf))
            c_idx = int(t / 3.36) % len(prog)
            chord = prog[c_idx]
            n_idx = int(t / note_dur) % 4
            nt = t % note_dur
            n_freq = chord[n_idx]
            pluck_env = math.exp(-6.2 * nt) * min(1.0, nt / 0.01)
            pluck = (math.sin(two_pi * n_freq * t) * 0.75 + math.sin(two_pi * n_freq * 2.0 * t) * 0.25) * pluck_env * 1650.0
            pad = (math.sin(two_pi * (chord[0] * 0.5) * t) * 850.0 + math.sin(two_pi * chord[1] * t) * 380.0) * (0.7 + 0.3 * math.sin(two_pi * 0.3 * t))
            duck = 1.0 - 0.38 * lip_env[fi]
            if i > total_s - fade_out_s:
                duck *= max(0.0, (total_s - i) / fade_out_s)
            v = full_voice[i] + (pluck + pad) * duck + sfx[i]
            out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))

    write_pcm_wav(out_pcm, out_wav, sr=sr)
    return timings, total_dur, lip_env

# ================= STEP 3: EXPRESSIVE LIP-SYNCED EDUCATIONAL STICKMAN ENGINE =================

def get_edu_theme(theme_name):
    tm = str(theme_name or "chalkboard").lower()
    if tm == "alert":
        return {
            "top": (32, 13, 18), "bot": (11, 8, 13),
            "grid": (56, 24, 32, 85),
            "accent": (255, 88, 78, 255),
            "glow": (255, 70, 60, 175),
            "card_bg": (28, 14, 20, 242),
            "badge_bg": (195, 42, 42, 255),
        }
    if tm == "eureka":
        return {
            "top": (10, 30, 30), "bot": (7, 13, 17),
            "grid": (22, 56, 54, 85),
            "accent": (54, 232, 172, 255),
            "glow": (44, 215, 160, 170),
            "card_bg": (11, 28, 30, 242),
            "badge_bg": (22, 138, 102, 255),
        }
    return {
        "top": (15, 23, 38), "bot": (8, 12, 20),
        "grid": (28, 44, 68, 85),
        "accent": (66, 218, 255, 255),
        "glow": (52, 198, 255, 170),
        "card_bg": (14, 22, 36, 242),
        "badge_bg": (24, 118, 175, 255),
    }

def make_edu_chalkboard_bg(theme_name="chalkboard"):
    pal = get_edu_theme(theme_name)
    bg = Image.new("RGBA", (W, H), (10, 14, 22, 255))
    d = ImageDraw.Draw(bg)
    top_rgb, bot_rgb = pal["top"], pal["bot"]
    for y in range(0, H, 6):
        u = y / H
        r = int(top_rgb[0] * (1 - u) + bot_rgb[0] * u)
        g = int(top_rgb[1] * (1 - u) + bot_rgb[1] * u)
        b = int(top_rgb[2] * (1 - u) + bot_rgb[2] * u)
        d.rectangle((0, y, W, y + 6), fill=(r, g, b, 255))

    gc = pal["grid"]
    for x in range(24, W, 36):
        for y in range(24, H, 36):
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=gc)

    d.line([(45, 932), (W - 45, 932)], fill=(pal["accent"][0], pal["accent"][1], pal["accent"][2], 145), width=4)
    return bg

def draw_thick_limb(draw, p1, p2, col, width=13):
    draw.line([p1, p2], fill=col, width=width)
    r = width // 2
    draw.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), fill=col)
    draw.ellipse((p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r), fill=col)

def draw_stickman(draw, cx, ground_y, scale=1.0, pose="explain", mood="happy", lip=0.0, t=0.0,
                  body_col=(246, 250, 255, 255), accent=(66, 218, 255, 255), helmet=False, sunglasses=False, facing=1):
    s = scale
    lw = max(8, int(13 * s))
    bob = math.sin(t * 4.2) * 6 * s
    if pose == "panic":
        bob = abs(math.sin(t * 14.0)) * -18 * s
    elif pose == "eureka":
        bob = abs(math.sin(t * 6.5)) * -14 * s

    sh_w = int(68 * s * (1.0 - max(0.0, -bob) / 120.0))
    draw.ellipse((cx - sh_w, ground_y - 8, cx + sh_w, ground_y + 10), fill=(0, 0, 0, 125))

    hip_y = ground_y - int(112 * s) + bob
    neck_y = hip_y - int(116 * s)
    head_r = int(52 * s)
    head_y = neck_y - head_r - int(4 * s)
    lean = int(14 * s * facing) if pose in ("point_right", "magnify") else (int(-18 * s) if pose == "panic" else 0)
    hx = cx + lean

    if pose == "panic":
        stride = math.sin(t * 15.0) * 52 * s
        l_foot = (cx - 20 * s + stride, ground_y - max(0.0, math.sin(t * 15.0) * 28 * s))
        r_foot = (cx + 20 * s - stride, ground_y - max(0.0, -math.sin(t * 15.0) * 28 * s))
    else:
        l_foot = (cx - 42 * s, ground_y)
        r_foot = (cx + 42 * s, ground_y)
    l_knee = ((cx + l_foot[0]) * 0.5 - 8 * s, (hip_y + l_foot[1]) * 0.5)
    r_knee = ((cx + r_foot[0]) * 0.5 + 8 * s, (hip_y + r_foot[1]) * 0.5)
    draw_thick_limb(draw, (cx, hip_y), l_knee, body_col, lw)
    draw_thick_limb(draw, l_knee, l_foot, body_col, lw)
    draw_thick_limb(draw, (cx, hip_y), r_knee, body_col, lw)
    draw_thick_limb(draw, r_knee, r_foot, body_col, lw)

    draw_thick_limb(draw, (cx, hip_y), (hx, neck_y), body_col, int(lw * 1.15))
    if pose in ("explain", "point_right", "eureka", "wave"):
        tie_y = neck_y + 12 * s
        draw.polygon([
            (hx, neck_y + 4 * s),
            (hx - 10 * s, tie_y + 42 * s),
            (hx, tie_y + 58 * s),
            (hx + 10 * s, tie_y + 42 * s),
        ], fill=accent)

    sh_y = neck_y + int(16 * s)
    sh_pt = (hx, sh_y)
    wave_ang = math.sin(t * 8.0) * 24 * s

    if pose == "shocked":
        l_elb = (hx - 78 * s, sh_y - 12 * s)
        l_hand = (hx - head_r - 4 * s, head_y + 4 * s)
        r_elb = (hx + 78 * s, sh_y - 12 * s)
        r_hand = (hx + head_r + 4 * s, head_y + 4 * s)
    elif pose == "point_right":
        l_elb = (hx - 54 * s, sh_y + 38 * s)
        l_hand = (cx - 12 * s, hip_y - 10 * s)
        r_elb = (hx + 58 * s, sh_y - 10 * s)
        r_hand = (hx + 106 * s, sh_y - 42 * s + math.sin(t * 5.0) * 10 * s)
        p_tip = (r_hand[0] + 92 * s, r_hand[1] - 58 * s)
        draw.line([r_hand, p_tip], fill=(255, 212, 62, 255), width=max(4, int(6 * s)))
        draw.ellipse((p_tip[0] - 6, p_tip[1] - 6, p_tip[0] + 6, p_tip[1] + 6), fill=(255, 88, 78, 255))
    elif pose == "eureka":
        l_elb = (hx - 58 * s, sh_y + 18 * s)
        l_hand = (hx - 92 * s, sh_y - 24 * s + wave_ang * 0.4)
        r_elb = (hx + 58 * s, sh_y - 18 * s)
        r_hand = (hx + 76 * s, head_y - 34 * s + math.sin(t * 7.0) * 8 * s)
    elif pose == "panic":
        l_elb = (hx - 64 * s, sh_y - 34 * s + wave_ang)
        l_hand = (hx - 96 * s, sh_y - 82 * s - wave_ang)
        r_elb = (hx + 64 * s, sh_y - 34 * s - wave_ang)
        r_hand = (hx + 96 * s, sh_y - 82 * s + wave_ang)
    elif pose == "cool":
        l_elb = (hx - 54 * s, sh_y + 34 * s)
        l_hand = (hx + 22 * s, sh_y + 32 * s)
        r_elb = (hx + 54 * s, sh_y + 34 * s)
        r_hand = (hx - 22 * s, sh_y + 32 * s)
    elif pose == "magnify":
        l_elb = (hx - 48 * s, sh_y + 42 * s)
        l_hand = (hx - 30 * s, hip_y)
        r_elb = (hx + 58 * s, sh_y + 14 * s)
        r_hand = (hx + 104 * s, sh_y - 18 * s + math.sin(t * 3.8) * 10 * s)
    elif pose == "wave":
        l_elb = (hx - 54 * s, sh_y + 34 * s)
        l_hand = (hx - 78 * s, sh_y + 72 * s)
        r_elb = (hx + 62 * s, sh_y - 12 * s)
        r_hand = (hx + 94 * s + wave_ang, sh_y - 68 * s)
    else:
        g_lift = lip * 24 * s
        l_elb = (hx - 58 * s, sh_y + 28 * s)
        l_hand = (hx - 88 * s, sh_y + 12 * s - g_lift + math.sin(t * 4.5) * 10 * s)
        r_elb = (hx + 58 * s, sh_y + 24 * s)
        r_hand = (hx + 92 * s, sh_y + 6 * s - g_lift + math.cos(t * 4.5) * 10 * s)

    draw_thick_limb(draw, sh_pt, l_elb, body_col, lw)
    draw_thick_limb(draw, l_elb, l_hand, body_col, lw)
    draw_thick_limb(draw, sh_pt, r_elb, body_col, lw)
    draw_thick_limb(draw, r_elb, r_hand, body_col, lw)

    draw.ellipse((hx - head_r, head_y - head_r, hx + head_r, head_y + head_r),
                 fill=(18, 24, 36, 255), outline=body_col, width=max(6, int(9 * s)))

    if helmet:
        draw.chord((hx - head_r - 4 * s, head_y - head_r - 22 * s, hx + head_r + 4 * s, head_y + 6 * s),
                   180, 360, fill=(255, 204, 36, 255), outline=(255, 242, 165, 255), width=3)
        draw.rounded_rectangle((hx - head_r - 14 * s, head_y - head_r * 0.25, hx + head_r + 14 * s, head_y - head_r * 0.25 + 12 * s),
                               radius=5, fill=(245, 185, 22, 255))

    ex_off = int(17 * s)
    ey = head_y - int(8 * s)
    eye_shift = int(5 * s * facing)
    blink = ((t % 3.6) > 3.45) and mood not in ("shocked", "panic")

    if sunglasses:
        draw.rounded_rectangle((hx - ex_off - 16 * s, ey - 10 * s, hx - 2 * s, ey + 12 * s), radius=5, fill=(10, 14, 22, 255), outline=accent, width=3)
        draw.rounded_rectangle((hx + 2 * s, ey - 10 * s, hx + ex_off + 16 * s, ey + 12 * s), radius=5, fill=(10, 14, 22, 255), outline=accent, width=3)
        draw.line([(hx - 3 * s, ey - 2 * s), (hx + 3 * s, ey - 2 * s)], fill=accent, width=3)
    elif blink:
        for sx in (-ex_off, ex_off):
            draw.line([(hx + sx - 8 * s, ey), (hx + sx + 8 * s, ey)], fill=body_col, width=4)
    elif mood in ("shocked", "panic"):
        er = int(13 * s)
        for sx in (-ex_off, ex_off):
            draw.ellipse((hx + sx - er, ey - er, hx + sx + er, ey + er), fill=(255, 255, 255, 255), outline=accent, width=2)
            draw.ellipse((hx + sx - 4 * s, ey - 4 * s, hx + sx + 4 * s, ey + 4 * s), fill=(12, 16, 24, 255))
        draw.line([(hx - ex_off - 10 * s, ey - 22 * s), (hx - ex_off + 10 * s, ey - 16 * s)], fill=body_col, width=4)
        draw.line([(hx + ex_off - 10 * s, ey - 16 * s), (hx + ex_off + 10 * s, ey - 22 * s)], fill=body_col, width=4)
    else:
        er = int(7 * s)
        for sx in (-ex_off, ex_off):
            draw.ellipse((hx + sx + eye_shift - er, ey - er, hx + sx + eye_shift + er, ey + er), fill=body_col)
        if mood == "skeptical":
            draw.line([(hx - ex_off - 9 * s, ey - 14 * s), (hx - ex_off + 9 * s, ey - 18 * s)], fill=accent, width=4)
            draw.line([(hx + ex_off - 9 * s, ey - 18 * s), (hx + ex_off + 9 * s, ey - 14 * s)], fill=accent, width=4)
        elif mood == "happy":
            draw.arc((hx - ex_off - 10 * s, ey - 22 * s, hx - ex_off + 10 * s, ey - 10 * s), 190, 350, fill=accent, width=3)
            draw.arc((hx + ex_off - 10 * s, ey - 22 * s, hx + ex_off + 10 * s, ey - 10 * s), 190, 350, fill=accent, width=3)

    my = head_y + int(20 * s)
    if mood in ("shocked", "panic"):
        mr_x = int(12 * s)
        mr_y = int((10 + lip * 10) * s)
        draw.ellipse((hx - mr_x, my - mr_y, hx + mr_x, my + mr_y), fill=(255, 92, 86, 255), outline=body_col, width=3)
    elif lip > 0.14:
        mh = int((6 + lip * 18) * s)
        mw = int((14 + lip * 6) * s)
        draw.chord((hx - mw, my - mh, hx + mw, my + mh), 0, 180, fill=(255, 115, 110, 255), outline=body_col, width=3)
        draw.line([(hx - mw, my), (hx + mw, my)], fill=body_col, width=3)
    elif mood == "skeptical":
        draw.line([(hx - 14 * s, my + 2 * s), (hx + 14 * s, my - 4 * s)], fill=body_col, width=4)
    else:
        draw.arc((hx - 18 * s, my - 12 * s, hx + 18 * s, my + 12 * s), 10, 170, fill=body_col, width=4)

    return {"head": (hx, head_y), "r_hand": r_hand, "l_hand": l_hand}

def draw_edu_card(draw, rect, heading, line1, line2, accent, bg_col, badge_txt=None, crossed=False):
    x0, y0, x1, y1 = rect
    draw.rounded_rectangle(rect, radius=20, fill=bg_col, outline=accent, width=3)
    draw.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + 54), radius=18, fill=(accent[0], accent[1], accent[2], 45))
    htxt = sanitize_ascii(heading).upper()[:20]
    fh = get_font(24, mono=True)
    while draw.textbbox((0, 0), htxt, font=fh)[2] > (x1 - x0 - 28) and fh.size > 16:
        fh = get_font(fh.size - 2, mono=True)
    hbb = draw.textbbox((0, 0), htxt, font=fh)
    draw.text((x0 + ((x1 - x0) - (hbb[2] - hbb[0])) // 2, y0 + 14), htxt, font=fh, fill=(255, 220, 82, 255))

    for idx, raw_l in enumerate((line1, line2)):
        ltxt = sanitize_ascii(raw_l).upper()[:26]
        if not ltxt:
            continue
        fl = get_font(22)
        while draw.textbbox((0, 0), ltxt, font=fl)[2] > (x1 - x0 - 52) and fl.size > 15:
            fl = get_font(fl.size - 2)
        ly = y0 + 78 + idx * 54
        draw.ellipse((x0 + 20, ly + 8, x0 + 32, ly + 20), fill=accent)
        draw.text((x0 + 42, ly), ltxt, font=fl, fill=(242, 248, 255, 255))

    if badge_txt:
        btxt = sanitize_ascii(badge_txt).upper()[:16]
        fb = get_font(20, mono=True)
        bbb = draw.textbbox((0, 0), btxt, font=fb)
        bw = (bbb[2] - bbb[0]) + 28
        bx0 = x0 + ((x1 - x0) - bw) // 2
        draw.rounded_rectangle((bx0, y1 - 46, bx0 + bw, y1 - 12), radius=10, fill=accent)
        draw.text((bx0 + 14, y1 - 40), btxt, font=fb, fill=(10, 14, 22, 255))

    if crossed:
        draw.line([(x0 + 24, y0 + 24), (x1 - 24, y1 - 24)], fill=(255, 68, 68, 235), width=10)
        draw.line([(x1 - 24, y0 + 24), (x0 + 24, y1 - 24)], fill=(255, 68, 68, 235), width=10)

def draw_topic_prop(draw, gd, cx, cy, prop_type, t, accent):
    gold = (255, 212, 62, 255)
    cyan = (62, 222, 255, 255)
    red = (255, 84, 72, 255)
    pt = str(prop_type or "gear").lower()

    if pt == "fire":
        gd.ellipse(((cx - 95)//4, (cy - 95)//4, (cx + 95)//4, (cy + 95)//4), fill=(255, 105, 35, 185))
        for k, sc, col in ((0, 1.0, red), (1, 0.72, (255, 145, 42, 255)), (2, 0.45, gold)):
            wob = math.sin(t * 10.0 + k * 1.4) * 14
            draw.polygon([
                (cx + wob, cy - 105 * sc),
                (cx + 68 * sc, cy + 25 * sc),
                (cx + 32 * sc, cy + 80 * sc),
                (cx - 32 * sc, cy + 80 * sc),
                (cx - 68 * sc, cy + 25 * sc),
            ], fill=col)
    elif pt == "electric":
        gd.ellipse(((cx - 90)//4, (cy - 90)//4, (cx + 90)//4, (cy + 90)//4), fill=(255, 210, 45, 180))
        pulse = 1.0 + math.sin(t * 14.0) * 0.08
        bolt = [
            (cx + 18 * pulse, cy - 105 * pulse),
            (cx - 48 * pulse, cy + 5 * pulse),
            (cx + 6 * pulse, cy + 5 * pulse),
            (cx - 24 * pulse, cy + 105 * pulse),
            (cx + 52 * pulse, cy - 12 * pulse),
            (cx - 4 * pulse, cy - 12 * pulse),
        ]
        draw.polygon(bolt, fill=gold, outline=(255, 252, 215, 255))
    elif pt == "water":
        gd.ellipse(((cx - 95)//4, (cy - 95)//4, (cx + 95)//4, (cy + 95)//4), fill=(40, 195, 255, 175))
        draw.polygon([(cx, cy - 95), (cx + 68, cy + 12), (cx, cy + 88), (cx - 68, cy + 12)], fill=cyan)
        draw.ellipse((cx - 68, cy - 12, cx + 68, cy + 88), fill=cyan, outline=(210, 248, 255, 255), width=4)
        for wi in range(3):
            rr = 28 + ((t * 65 + wi * 30) % 75)
            draw.arc((cx - rr, cy + 65 - rr * 0.3, cx + rr, cy + 65 + rr * 0.3), 0, 360, fill=cyan, width=3)
    elif pt == "air":
        gd.ellipse(((cx - 90)//4, (cy - 75)//4, (cx + 90)//4, (cy + 75)//4), fill=(62, 222, 255, 160))
        for ri in (-42, 0, 42):
            pts = [(cx - 95 + k * 22, cy + ri + math.sin(k * 0.9 - t * 8.0) * 14) for k in range(10)]
            draw.line(pts, fill=cyan if ri == 0 else gold, width=6)
    elif pt == "brain":
        gd.ellipse(((cx - 95)//4, (cy - 85)//4, (cx + 95)//4, (cy + 85)//4), fill=(255, 115, 195, 175))
        r_p = 1.0 + math.sin(t * 5.0) * 0.05
        draw.ellipse((cx - 82 * r_p, cy - 58 * r_p, cx + 8 * r_p, cy + 52 * r_p), fill=(255, 115, 165, 235), outline=(255, 225, 240, 255), width=4)
        draw.ellipse((cx - 8 * r_p, cy - 58 * r_p, cx + 82 * r_p, cy + 52 * r_p), fill=(255, 115, 165, 235), outline=(255, 225, 240, 255), width=4)
        draw.line([(cx, cy - 52 * r_p), (cx, cy + 48 * r_p)], fill=(40, 16, 30, 220), width=4)
    else:
        gd.ellipse(((cx - 95)//4, (cy - 95)//4, (cx + 95)//4, (cy + 95)//4), fill=(62, 215, 255, 165))
        pts = []
        for i in range(40):
            a = t * 2.2 + (2.0 * math.pi * i / 40.0)
            rad = 86 if (i % 4 in (0, 1)) else 64
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        draw.polygon(pts, fill=(32, 46, 68, 255), outline=gold)
        draw.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=(14, 20, 32, 255), outline=cyan, width=4)

def render_stickman_edu_frame(bg_img, sc, scene_type, top_title, local_t, scene_dur, global_t, lip_val, s_idx, total_scenes, impact=False):
    theme = str(sc.get("theme", "chalkboard")).lower()
    pal = get_edu_theme(theme)
    accent = pal["accent"]
    gold = (255, 212, 62, 255)
    red = (255, 84, 76, 255)
    green = (54, 232, 172, 255)
    white = (248, 250, 255, 255)

    gw, gh = W // 4, H // 4
    glow_low = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_low)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)

    t_txt = sanitize_ascii(top_title).upper()[:24]
    fs = 40
    ft = get_font(fs)
    while fd.textbbox((0, 0), t_txt, font=ft)[2] > W - 64 and fs > 24:
        fs -= 2
        ft = get_font(fs)
    tbb = fd.textbbox((0, 0), t_txt, font=ft)
    fd.text(((W - (tbb[2] - tbb[0])) // 2, 34), t_txt, font=ft, fill=white)

    gap = 8
    seg_w = min(56, (W - 140 - gap * (total_scenes - 1)) // max(1, total_scenes))
    tot_w = total_scenes * seg_w + (total_scenes - 1) * gap
    sx0 = (W - tot_w) // 2
    for di in range(total_scenes):
        xa = sx0 + di * (seg_w + gap)
        col = accent if di == s_idx else (gold if di < s_idx else (48, 62, 86, 220))
        fd.rounded_rectangle((xa, 88, xa + seg_w, 95), radius=3, fill=col)

    badge = sanitize_ascii(sc.get("stat_badge") or f"FACT #{s_idx+1}").upper()[:18]
    fb = get_font(22, mono=True)
    bbb = fd.textbbox((0, 0), badge, font=fb)
    bw = (bbb[2] - bbb[0]) + 34
    fd.rounded_rectangle(((W - bw) // 2, 114, (W + bw) // 2, 154), radius=14, fill=pal["badge_bg"], outline=gold, width=2)
    fd.text(((W - (bbb[2] - bbb[0])) // 2, 121), badge, font=fb, fill=white)

    b_head = sc.get("board_heading", "SCIENCE FACT")
    b_l1 = sc.get("board_line_1", "")
    b_l2 = sc.get("board_line_2", "")
    prop_t = sc.get("prop_type", "gear")
    ground_y = 930

    if scene_type == "hook_shocked":
        draw_topic_prop(fd, gd, W // 2, 345, prop_t, global_t, accent)
        draw_stickman(fd, W // 2, ground_y, scale=1.22, pose="shocked", mood="shocked", lip=lip_val, t=global_t, accent=accent)
        fq = get_font(86)
        for qx, qy, ph in ((125, 480, 0.0), (545, 460, 1.8), (150, 680, 3.1)):
            oy = math.sin(global_t * 5.0 + ph) * 16
            fd.text((qx, qy + oy), "?", font=fq, fill=gold if ph == 0 else accent)

    elif scene_type == "myth_wrong":
        draw_edu_card(fd, (285, 260, W - 36, 545), f"MYTH: {b_head}", b_l1, b_l2, red, pal["card_bg"], badge_txt="WRONG!", crossed=True)
        draw_stickman(fd, 175, ground_y, scale=1.08, pose="explain", mood="skeptical", lip=lip_val, t=global_t, accent=red)
        sy = 575 + ((global_t * 55) % 45)
        fd.ellipse((242, sy, 256, sy + 20), fill=(92, 215, 255, 230))

    elif scene_type == "teacher_board":
        draw_edu_card(fd, (260, 215, W - 34, 535), b_head, b_l1, b_l2, accent, pal["card_bg"], badge_txt=badge)
        draw_stickman(fd, 165, ground_y, scale=1.08, pose="point_right", mood="happy", lip=lip_val, t=global_t, accent=accent)

    elif scene_type == "machine_explainer":
        draw_edu_card(fd, (44, 185, W - 44, 385), b_head, b_l1, b_l2, gold, pal["card_bg"])
        draw_topic_prop(fd, gd, 515, 675, prop_t, global_t, accent)
        draw_stickman(fd, 215, ground_y, scale=1.10, pose="point_right", mood="happy", lip=lip_val, t=global_t, accent=gold, helmet=True)

    elif scene_type == "micro_magnifier":
        draw_stickman(fd, 185, ground_y, scale=1.06, pose="magnify", mood="happy", lip=lip_val, t=global_t, accent=accent)
        lx, ly, lr = 485, 515, 165
        gd.ellipse(((lx - lr)//4, (ly - lr)//4, (lx + lr)//4, (ly + lr)//4), fill=pal["glow"])
        fd.line([(295, 680), (lx - 105, ly + 105)], fill=gold, width=18)
        fd.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=(10, 18, 30, 255), outline=gold, width=10)
        for k in range(14):
            a = global_t * (1.8 + (k % 3) * 0.7) + k * 0.9
            rad = 32 + (k % 4) * 32
            px, py = lx + math.cos(a) * rad, ly + math.sin(a) * rad
            fd.ellipse((px - 10, py - 10, px + 10, py + 10), fill=accent if k % 2 == 0 else gold)
        fd.text((lx - 85, ly + lr + 20), sanitize_ascii(b_head).upper()[:16], font=get_font(22, mono=True), fill=gold)

    elif scene_type == "analogy_prop":
        draw_edu_card(fd, (44, 190, W - 44, 410), f"ANALOGY: {b_head}", b_l1, b_l2, gold, pal["card_bg"])
        draw_topic_prop(fd, gd, 200, 675, prop_t, global_t, gold)
        draw_stickman(fd, 505, ground_y, scale=1.10, pose="explain", mood="happy", lip=lip_val, t=global_t, accent=gold, facing=-1)

    elif scene_type == "brain_eureka":
        bx, by = W // 2, 330 + math.sin(global_t * 5.0) * 8
        gd.ellipse(((bx - 135)//4, (by - 135)//4, (bx + 135)//4, (by + 135)//4), fill=(255, 215, 45, 205))
        for deg in range(0, 360, 30):
            a = math.radians(deg) + global_t * 0.9
            fd.line([(bx + math.cos(a) * 82, by + math.sin(a) * 82), (bx + math.cos(a) * 118, by + math.sin(a) * 118)], fill=gold, width=6)
        fd.ellipse((bx - 64, by - 64, bx + 64, by + 64), fill=(255, 232, 95, 255), outline=white, width=4)
        fd.rounded_rectangle((bx - 26, by + 56, bx + 26, by + 84), radius=6, fill=(135, 152, 175, 255))
        draw_stickman(fd, W // 2, ground_y, scale=1.12, pose="eureka", mood="happy", lip=lip_val, t=global_t, accent=gold)
        itxt = sanitize_ascii(b_head).upper()[:22]
        fi = get_font(24)
        ibb = fd.textbbox((0, 0), itxt, font=fi)
        iw = (ibb[2] - ibb[0]) + 34
        fd.rounded_rectangle(((W - iw) // 2, 442, (W + iw) // 2, 488), radius=12, fill=pal["card_bg"], outline=gold, width=2)
        fd.text(((W - (ibb[2] - ibb[0])) // 2, 451), itxt, font=fi, fill=gold)

    elif scene_type == "versus_split":
        fd.line([(W // 2, 210), (W // 2, 920)], fill=(70, 92, 122, 190), width=3)
        draw_edu_card(fd, (34, 215, 342, 420), "WRONG WAY", b_l1, "", red, (32, 14, 20, 235))
        draw_edu_card(fd, (378, 215, W - 34, 420), "SCIENCE WAY", b_l2, "", green, (12, 30, 28, 235))
        draw_stickman(fd, 185, ground_y, scale=0.95, pose="shocked", mood="shocked", lip=lip_val * 0.4, t=global_t, accent=red)
        draw_stickman(fd, 535, ground_y, scale=0.95, pose="cool", mood="happy", lip=lip_val, t=global_t, accent=green, sunglasses=True)
        fd.ellipse((W // 2 - 36, 515, W // 2 + 36, 587), fill=(18, 24, 38, 255), outline=gold, width=4)
        fd.text((W // 2 - 20, 535), "VS", font=get_font(28), fill=gold)

    elif scene_type == "danger_panic":
        tx, ty = 545, 340 + math.sin(global_t * 10.0) * 10
        gd.ellipse(((tx - 110)//4, (ty - 110)//4, (tx + 110)//4, (ty + 110)//4), fill=(255, 65, 55, 195))
        fd.polygon([(tx, ty - 82), (tx + 86, ty + 68), (tx - 86, ty + 68)], fill=(45, 12, 16, 255), outline=red, width=8)
        fd.text((tx - 13, ty - 34), "!", font=get_font(78), fill=gold)
        draw_edu_card(fd, (40, 200, 415, 395), f"DANGER: {b_head}", b_l1, b_l2, red, pal["card_bg"])
        run_x = 240 + int(math.sin(global_t * 3.5) * 45)
        draw_stickman(fd, run_x, ground_y, scale=1.10, pose="panic", mood="panic", lip=lip_val, t=global_t, accent=red)
        for li in range(5):
            ly = 620 + li * 48
            lx = run_x + 125 + ((int(global_t * 260) + li * 37) % 120)
            fd.line([(lx, ly), (lx + 55, ly)], fill=(255, 110, 95, 180), width=4)

    elif scene_type == "shield_safe":
        draw_edu_card(fd, (44, 185, W - 44, 385), f"SAFE: {b_head}", b_l1, b_l2, green, pal["card_bg"])
        gd.ellipse(((W//2 - 200)//4, 490//4, (W//2 + 200)//4, 920//4), fill=(42, 225, 165, 155))
        fd.arc((W // 2 - 195, 515, W // 2 + 195, 1080), 190, 350, fill=green, width=10)
        fd.arc((W // 2 - 182, 528, W // 2 + 182, 1068), 192, 348, fill=accent, width=4)
        for k in range(5):
            a = math.radians(215 + k * 28)
            r_in = 205 + ((global_t * 95 + k * 24) % 55)
            p1 = (W // 2 + math.cos(a) * (r_in + 36), 790 + math.sin(a) * (r_in + 36))
            p2 = (W // 2 + math.cos(a) * r_in, 790 + math.sin(a) * r_in)
            fd.line([p1, p2], fill=red, width=5)
        draw_stickman(fd, W // 2, ground_y, scale=1.10, pose="cool", mood="happy", lip=lip_val, t=global_t, accent=green, sunglasses=True)

    elif scene_type == "mind_blown":
        cx_m, cy_m = W // 2, 540
        gd.ellipse(((cx_m - 190)//4, (cy_m - 190)//4, (cx_m + 190)//4, (cy_m + 190)//4), fill=(255, 195, 55, 195))
        for k in range(16):
            a = global_t * 1.1 + k * (2.0 * math.pi / 16.0)
            r0 = 90 + (k % 3) * 28
            r1 = 175 + math.sin(global_t * 6.0 + k) * 32
            fd.line([(cx_m + math.cos(a) * r0, cy_m + math.sin(a) * r0), (cx_m + math.cos(a) * r1, cy_m + math.sin(a) * r1)],
                    fill=gold if k % 2 == 0 else accent, width=5)
            fd.ellipse((cx_m + math.cos(a) * r1 - 6, cy_m + math.sin(a) * r1 - 6,
                        cx_m + math.cos(a) * r1 + 6, cy_m + math.sin(a) * r1 + 6), fill=white)
        draw_edu_card(fd, (56, 188, W - 56, 355), b_head, b_l1, b_l2, gold, pal["card_bg"])
        draw_stickman(fd, W // 2, ground_y, scale=1.16, pose="shocked", mood="happy", lip=lip_val, t=global_t, accent=gold)

    else:
        draw_edu_card(fd, (52, 195, W - 52, 375), b_head, b_l1, b_l2, green, pal["card_bg"])
        draw_stickman(fd, W // 2, 825, scale=1.06, pose="wave", mood="happy", lip=lip_val, t=global_t, accent=gold)
        pulse = 1.0 + math.sin(global_t * 8.0) * 0.05
        bw_c = int(340 * pulse)
        bh_c = int(72 * pulse)
        bx0 = (W - bw_c) // 2
        by0 = 865 - bh_c // 2
        gd.ellipse(((bx0)//4, (by0)//4, (bx0 + bw_c)//4, (by0 + bh_c)//4), fill=(255, 55, 55, 190))
        fd.rounded_rectangle((bx0, by0, bx0 + bw_c, by0 + bh_c), radius=20, fill=(230, 36, 44, 255), outline=gold, width=4)
        fsb = get_font(34)
        sbb = fd.textbbox((0, 0), "SUBSCRIBE!", font=fsb)
        fd.text(((W - (sbb[2] - sbb[0])) // 2, by0 + (bh_c - (sbb[3] - sbb[1])) // 2 - 3), "SUBSCRIBE!", font=fsb, fill=white)

    glow_low = glow_low.filter(ImageFilter.GaussianBlur(radius=10))
    glow_hi = glow_low.resize((W, H), Image.BILINEAR)
    comp = Image.alpha_composite(bg_img, glow_hi)
    comp = Image.alpha_composite(comp, fg)

    if impact and local_t < 0.18:
        k = 1.0 - (local_t / 0.18)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (255, 232, 175, int(k * 55))))

    if local_t < 0.12:
        a = int((1.0 - local_t / 0.12) * 185)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (0, 0, 0, a)))
    elif (scene_dur - local_t) < 0.10:
        a = int((1.0 - max(0.0, scene_dur - local_t) / 0.10) * 185)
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
        radius=16, fill=(8, 12, 22, 238), outline=(66, 218, 255, 220), width=2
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
    d.rectangle((0, H - 8, bw, H), fill=(255, 212, 62, 255))

def assign_unique_stickman_scenes(scenes):
    chosen = []
    used = set()
    n = len(scenes)
    for idx, sc in enumerate(scenes):
        st = str(sc.get("stickman_scene", "")).strip().lower()
        if idx == n - 1:
            st = "cta_subscribe"
        elif st not in STICKMAN_SCENES or st in used:
            picked = None
            for cand in STICKMAN_SCENES:
                if cand != "cta_subscribe" and cand not in used:
                    picked = cand
                    break
            st = picked or STICKMAN_SCENES[idx % (len(STICKMAN_SCENES) - 1)]
        used.add(st)
        chosen.append(st)
    return chosen

def render_stickman_edu_reel(script_obj, voice_style, watermark, attempt_no=1):
    scenes = script_obj["scenes"][:15]
    scene_auds, voice_eng = synth_all_scenes_consistent_voice(scenes, voice_style)
    impact_flags = [bool(sc.get("impact_sfx", i in (1, 4, 8, len(scenes)))) for i, sc in enumerate(scenes, 1)]

    mix_wav = os.path.join(WORK_DIR, f"master_audio_{attempt_no}.wav")
    timings, total_dur, lip_env = build_cinematic_audio(scene_auds, impact_flags, mix_wav)
    subs = build_karaoke_subtitles(scenes, timings)
    log(f"Master Audio + BGM ready: {total_dur:.1f}s ({len(lip_env)} frames | Locked Voice: {voice_eng})")

    bgs = {
        "chalkboard": make_edu_chalkboard_bg("chalkboard"),
        "alert": make_edu_chalkboard_bg("alert"),
        "eureka": make_edu_chalkboard_bg("eureka"),
    }

    wm_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if watermark.strip():
        wf = get_font(24, mono=True)
        wd = ImageDraw.Draw(wm_layer)
        wtxt = sanitize_ascii(watermark.strip())
        wbb = wd.textbbox((0, 0), wtxt, font=wf)
        wd.text(((W - (wbb[2] - wbb[0])) // 2, 1180), wtxt, font=wf, fill=(165, 188, 216, 200))

    scene_types = assign_unique_stickman_scenes(scenes)
    top_title = str(script_obj.get("top_title") or script_obj.get("topic_slug") or "SCIENCE EXPLAINED").strip()
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", script_obj.get("topic_slug", "stickman_edu")).strip("_")[:32] or "stickman_edu"
    out_mp4 = os.path.join(OUT_DIR, f"{slug}_v{attempt_no}.mp4")

    log(f"=== STEP 3: RENDERING 24FPS EDUCATIONAL STICKMAN REEL (Attempt {attempt_no}) -> {out_mp4} ===")
    log(f"Stickman Flow ({len(scene_types)}): {' -> '.join(scene_types)}")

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

        tmode = str(sc.get("theme", "chalkboard")).strip().lower()
        if tmode not in bgs:
            tmode = "alert" if scene_types[s_idx] in ("hook_shocked", "myth_wrong", "danger_panic") else (
                "eureka" if scene_types[s_idx] in ("brain_eureka", "shield_safe", "cta_subscribe") else "chalkboard"
            )

        frame = render_stickman_edu_frame(
            bgs[tmode], sc, scene_types[s_idx], top_title,
            lt, sdur, gt, lip_env[fidx], s_idx, len(scenes), impact=impact_flags[s_idx]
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

    log(f"=== FINAL EDUCATIONAL STICKMAN REEL READY: {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.1f} MB, {total_dur:.1f}s) ===")
    return out_mp4

# ================= STEP 3.5: TELEGRAM BOT APPROVAL GATE (AUTO-UPLOAD ON TIMEOUT / REMAKE ON REJECT) =================

def tg_notify(bot_token, chat_id, text):
    if not (bot_token and chat_id):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": str(text)[:4000]},
            timeout=20,
        )
    except Exception:
        pass

def request_telegram_approval(mp4_path, script_obj, timeout_sec=10, attempt_no=1, max_attempts=3):
    bot_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if not (bot_token and chat_id):
        log("  -> TELEGRAM APPROVAL SKIPPED: TG_BOT_TOKEN or TG_CHAT_ID secret missing. Auto-approving...")
        return "approve"

    base = f"https://api.telegram.org/bot{bot_token}"
    req_id = f"{int(time.time())}_{attempt_no}"

    try:
        requests.post(f"{base}/deleteWebhook", json={"drop_pending_updates": False}, timeout=15)
    except Exception:
        pass

    offset = None
    try:
        r_old = requests.get(f"{base}/getUpdates", params={"offset": -1, "timeout": 0}, timeout=15)
        if r_old.status_code == 200:
            res_old = r_old.json().get("result", [])
            if res_old:
                offset = res_old[-1]["update_id"] + 1
    except Exception as e:
        log(f"  -> Telegram flush note: {e}")

    yt_title = str(script_obj.get("yt_title") or script_obj.get("topic_slug") or "Science Short").strip()
    ig_desc = str(script_obj.get("ig_caption") or "").strip()
    tags = str(script_obj.get("hashtags") or "").strip()
    full_desc = f"{ig_desc}\n\n{tags}".strip()

    caption_text = (
        f"🎬 APPROVAL NEEDED (Attempt {attempt_no}/{max_attempts})\n\n"
        f"📌 Title:\n{yt_title}\n\n"
        f"📝 Description:\n{full_desc}\n\n"
        f"⏱️ {timeout_sec}s madhe reply nahi aala tar AUTO-UPLOAD hoil!"
    )
    if len(caption_text) > 1000:
        caption_text = caption_text[:995] + "..."

    reply_markup = {
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload", "callback_data": f"approve:{req_id}"},
            {"text": "❌ Reject & Remake", "callback_data": f"reject:{req_id}"},
        ]]
    }

    log(f"=== STEP 3.5: SENDING VIDEO TO TELEGRAM FOR APPROVAL ({timeout_sec}s timer) ===")
    msg_id = None
    fsize_mb = os.path.getsize(mp4_path) / (1024 * 1024)
    try:
        if fsize_mb <= 48.0:
            with open(mp4_path, "rb") as vf:
                sr = requests.post(
                    f"{base}/sendVideo",
                    data={
                        "chat_id": chat_id,
                        "caption": caption_text,
                        "supports_streaming": "true",
                        "reply_markup": json.dumps(reply_markup),
                    },
                    files={"video": (os.path.basename(mp4_path), vf, "video/mp4")},
                    timeout=180,
                )
        else:
            sr = requests.post(
                f"{base}/sendMessage",
                json={"chat_id": chat_id, "text": f"(Video {fsize_mb:.1f} MB > 50MB TG limit)\n\n" + caption_text, "reply_markup": reply_markup},
                timeout=30,
            )

        if sr.status_code == 200 and sr.json().get("ok"):
            msg_id = sr.json()["result"]["message_id"]
            log(f"  -> Sent to Telegram (msg_id={msg_id})! Waiting {timeout_sec}s for Approve / Reject...")
        else:
            log(f"  -> Telegram send error ({sr.status_code}): {sr.text[:250]}. Proceeding with auto-upload.")
            return "approve"
    except Exception as e:
        log(f"  -> Telegram send exception: {e}. Proceeding with auto-upload.")
        return "approve"

    deadline = time.time() + max(1, int(timeout_sec))
    decision = None

    while time.time() < deadline:
        rem = deadline - time.time()
        if rem <= 0:
            break
        poll_t = min(2, max(1, int(math.ceil(rem))))
        params = {"timeout": poll_t, "allowed_updates": json.dumps(["callback_query", "message"])}
        if offset is not None:
            params["offset"] = offset
        try:
            ur = requests.get(f"{base}/getUpdates", params=params, timeout=poll_t + 8)
            if ur.status_code != 200:
                time.sleep(0.5)
                continue
            for upd in ur.json().get("result", []):
                offset = upd["update_id"] + 1

                cq = upd.get("callback_query")
                if cq:
                    cdata = str(cq.get("data") or "")
                    c_chat = str((cq.get("message") or {}).get("chat", {}).get("id", ""))
                    if c_chat == str(chat_id) and cdata.endswith(f":{req_id}"):
                        if cdata.startswith("approve:"):
                            decision = "approve"
                            ack = "✅ Approved! Uploading now..."
                        elif cdata.startswith("reject:"):
                            decision = "reject"
                            ack = "❌ Rejected! Navin video banavtoy..."
                        else:
                            ack = "Received"
                        try:
                            requests.post(f"{base}/answerCallbackQuery", json={"callback_query_id": cq["id"], "text": ack}, timeout=10)
                        except Exception:
                            pass
                        break

# ================= STEP 3.5: TELEGRAM BOT APPROVAL GATE (SEPARATE BUTTON CARD) =================

def tg_notify(bot_token, chat_id, text):
    if not (bot_token and chat_id):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": str(text)[:4000]},
            timeout=20,
        )
    except Exception:
        pass

def request_telegram_approval(mp4_path, script_obj, timeout_sec=60, attempt_no=1, max_attempts=3):
    bot_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if not (bot_token and chat_id):
        log("  -> TELEGRAM APPROVAL SKIPPED: TG_BOT_TOKEN or TG_CHAT_ID secret missing. Auto-approving...")
        return "approve"

    base = f"https://api.telegram.org/bot{bot_token}"
    req_id = f"{int(time.time())}_{attempt_no}"

    try:
        requests.post(f"{base}/deleteWebhook", json={"drop_pending_updates": False}, timeout=15)
    except Exception:
        pass

    offset = None
    try:
        r_old = requests.get(f"{base}/getUpdates", params={"offset": -1, "timeout": 0}, timeout=15)
        if r_old.status_code == 200:
            res_old = r_old.json().get("result", [])
            if res_old:
                offset = res_old[-1]["update_id"] + 1
    except Exception as e:
        log(f"  -> Telegram flush note: {e}")

    yt_title = str(script_obj.get("yt_title") or script_obj.get("topic_slug") or "Science Short").strip()
    ig_desc = str(script_obj.get("ig_caption") or "").strip()
    tags = str(script_obj.get("hashtags") or "").strip()
    full_desc = f"{ig_desc}\n\n{tags}".strip()

    video_caption = (
        f"🎬 VIDEO READY (Attempt {attempt_no}/{max_attempts})\n\n"
        f"📌 Title:\n{yt_title}\n\n"
        f"📝 Description:\n{full_desc}"
    )
    if len(video_caption) > 1000:
        video_caption = video_caption[:995] + "..."

    log(f"=== STEP 3.5: SENDING VIDEO + SEPARATE BUTTON CARD TO TELEGRAM ({timeout_sec}s timer) ===")
    fsize_mb = os.path.getsize(mp4_path) / (1024 * 1024)
    try:
        if fsize_mb <= 48.0:
            with open(mp4_path, "rb") as vf:
                vr = requests.post(
                    f"{base}/sendVideo",
                    data={
                        "chat_id": chat_id,
                        "caption": video_caption,
                        "supports_streaming": "true",
                    },
                    files={"video": (os.path.basename(mp4_path), vf, "video/mp4")},
                    timeout=180,
                )
            if vr.status_code != 200 or not vr.json().get("ok"):
                log(f"  -> Telegram sendVideo warning ({vr.status_code}): {vr.text[:220]}")
        else:
            tg_notify(bot_token, chat_id, f"(Video {fsize_mb:.1f} MB > 50MB TG limit)\n\n" + video_caption)
    except Exception as e:
        log(f"  -> Telegram sendVideo exception: {e}")

    # Separate pure-JSON button message right below the video (100% visible on Android!)
    btn_text = (
        f"👇 APPROVAL ACTION (Attempt {attempt_no}/{max_attempts})\n"
        f"⏱️ {timeout_sec}s madhe reply nahi aala tar AUTO-UPLOAD hoil!\n\n"
        f"Direct tap option: /approve  kinva  /reject"
    )
    reply_markup = {
        "inline_keyboard": [
            [{"text": "✅ Approve & Upload", "callback_data": f"approve:{req_id}"}],
            [{"text": "❌ Reject & Remake", "callback_data": f"reject:{req_id}"}],
        ]
    }

    msg_id = None
    try:
        sr = requests.post(
            f"{base}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": btn_text,
                "reply_markup": reply_markup,
            },
            timeout=30,
        )
        if sr.status_code == 200 and sr.json().get("ok"):
            msg_id = sr.json()["result"]["message_id"]
            log(f"  -> Approval buttons sent (msg_id={msg_id})! Waiting {timeout_sec}s...")
        else:
            log(f"  -> Telegram button message error ({sr.status_code}): {sr.text[:250]}. Auto-approving.")
            return "approve"
    except Exception as e:
        log(f"  -> Telegram button send exception: {e}. Auto-approving.")
        return "approve"

    deadline = time.time() + max(1, int(timeout_sec))
    decision = None

    while time.time() < deadline:
        rem = deadline - time.time()
        if rem <= 0:
            break
        poll_t = min(2, max(1, int(math.ceil(rem))))
        params = {"timeout": poll_t, "allowed_updates": json.dumps(["callback_query", "message"])}
        if offset is not None:
            params["offset"] = offset
        try:
            ur = requests.get(f"{base}/getUpdates", params=params, timeout=poll_t + 8)
            if ur.status_code != 200:
                time.sleep(0.5)
                continue
            for upd in ur.json().get("result", []):
                offset = upd["update_id"] + 1

                cq = upd.get("callback_query")
                if cq:
                    cdata = str(cq.get("data") or "")
                    c_chat = str((cq.get("message") or {}).get("chat", {}).get("id", ""))
                    if c_chat == str(chat_id) and cdata.endswith(f":{req_id}"):
                        if cdata.startswith("approve:"):
                            decision = "approve"
                            ack = "✅ Approved! Uploading now..."
                        elif cdata.startswith("reject:"):
                            decision = "reject"
                            ack = "❌ Rejected! Navin video banavtoy..."
                        else:
                            ack = "Received"
                        try:
                            requests.post(f"{base}/answerCallbackQuery", json={"callback_query_id": cq["id"], "text": ack}, timeout=10)
                        except Exception:
                            pass
                        break

                msg = upd.get("message")
                if msg and str((msg.get("chat") or {}).get("id", "")) == str(chat_id):
                    txt = str(msg.get("text") or "").strip().lower()
                    if any(w in txt for w in ("/reject", "reject", "no", "nahi", "nako", "remake", "cancel", "badal")):
                        decision = "reject"
                        break
                    if any(w in txt for w in ("/approve", "approve", "yes", "ok", "ho", "upload", "done")):
                        decision = "approve"
                        break
        except Exception as e:
            log(f"  -> Telegram poll note: {str(e)[:80]}")
            time.sleep(0.5)

        if decision:
            break

    if msg_id is not None:
        if decision == "reject":
            final_status = f"❌ REJECTED (Attempt {attempt_no}/{max_attempts}) — Navin video banavtoy..."
        elif decision == "approve":
            final_status = f"✅ APPROVED (Attempt {attempt_no}/{max_attempts}) — Uploading..."
        else:
            final_status = f"⏱️ AUTO-APPROVED ({timeout_sec}s timeout) — Uploading..."
        try:
            requests.post(
                f"{base}/editMessageText",
                json={"chat_id": chat_id, "message_id": msg_id, "text": final_status},
                timeout=10,
            )
        except Exception:
            pass

    if decision == "reject":
        log("  -> TELEGRAM DECISION: REJECTED by user! Remaking a fresh new video...")
        return "reject"
    elif decision == "approve":
        log("  -> TELEGRAM DECISION: APPROVED by user! Starting upload...")
        return "approve"
    else:
        log(f"  -> TELEGRAM TIMEOUT ({timeout_sec}s elapsed with no reply): AUTO-APPROVED! Starting upload...")
        return "approve"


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
        return None
    clean_t = (yt_title or "Science Explained 🤯").strip()
    title = f"{clean_t[:88].strip()} #shorts" if "#shorts" not in clean_t.lower() else clean_t[:98]
    tags_line = hashtags if "#shorts" in hashtags.lower() else f"#shorts {hashtags}"
    desc = f"{ig_caption.strip()}\n\n{tags_line}".strip()
    tag_list = [t.lstrip("#") for t in tags_line.split() if t.startswith("#")][:10] or ["shorts", "science", "education"]

    status_obj = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    sched_note = privacy
    if publish_at_ist is not None and privacy == "public":
        if (publish_at_ist - datetime.datetime.now(IST)).total_seconds() >= 1140:
            status_obj["privacyStatus"] = "private"
            status_obj["publishAt"] = publish_at_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            sched_note = f"scheduled {publish_at_ist.strftime('%d %b %I:%M %p IST')}"

    meta = {"snippet": {"title": title, "description": desc, "tags": tag_list, "categoryId": "27"}, "status": status_obj}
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
        return None
    with open(mp4_path, "rb") as fh:
        up_r = requests.put(
            init_r.headers.get("Location"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4", "Content-Length": str(fsize)},
            data=fh,
            timeout=300,
        )
    if up_r.status_code in (200, 201):
        j = up_r.json()
        yt_url = f"https://youtube.com/shorts/{j.get('id','')}"
        log(f"  -> YOUTUBE UPLOADED ({sched_note} | actual={j.get('status',{}).get('privacyStatus')}): {yt_url}")
        return yt_url
    log(f"  -> YOUTUBE UPLOAD ERROR ({up_r.status_code}): {up_r.text[:250]}")
    return None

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
                return txt
            if name == "uguu" and r.status_code == 200 and txt.startswith("{"):
                files_arr = r.json().get("files", [])
                if files_arr and files_arr[0].get("url"):
                    return files_arr[0]["url"].replace("\\/", "/")
            if name == "tmpfiles" and r.status_code == 200 and txt.startswith("{"):
                raw_u = r.json().get("data", {}).get("url", "")
                if raw_u:
                    return raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
        except Exception:
            pass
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
        with open(mp4_path, "rb") as fh:
            ur = requests.post(
                up_uri,
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(fsize), "Content-Type": "application/octet-stream"},
                data=fh,
                timeout=240,
            )
        if ur.status_code != 200:
            cid = None
    else:
        log(f"  -> Instagram resumable init note ({cr.status_code}): {cr_txt}")
        if any(k in cr_txt.lower() for k in ("oauthexception", "expired", "invalid oauth", "session has expired", "error validating access token", "api access blocked")):
            log("  -> INSTAGRAM AUTH/BLOCK ERROR: Meta Developer App / IG Account settings check kara.")
            return False

    if not cid:
        pub_url = host_temp_public_mp4(mp4_path)
        if not pub_url:
            return False
        cr2 = requests.post(
            f"{host}/{ig_id}/media",
            data={"media_type": "REELS", "video_url": pub_url, "caption": cap, "share_to_feed": "true", "access_token": token},
            timeout=60,
        )
        if cr2.status_code != 200 or "id" not in cr2.json():
            return False
        cid = cr2.json()["id"]

    status = "IN_PROGRESS"
    for _ in range(55):
        time.sleep(6)
        sr = requests.get(f"{host}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=30)
        if sr.status_code == 200:
            status = sr.json().get("status_code", "")
            if status == "FINISHED":
                break
            if status in ("ERROR", "EXPIRED"):
                return False
    if status != "FINISHED":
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
    yt_t = script_obj.get("yt_title", "Science Explained 🤯 #shorts")
    ig_c = script_obj.get("ig_caption", yt_t)
    tags = script_obj.get("hashtags", "#shorts #science #education #hindifacts")

    bot_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()

    if want_yt and not want_ig and yt_priv == "public" and target_ist is not None:
        if (target_ist - datetime.datetime.now(IST)).total_seconds() >= 1140:
            yt_url = upload_to_youtube(mp4_path, yt_t, ig_c, tags, privacy="public", publish_at_ist=target_ist)
            if yt_url:
                tg_notify(bot_token, chat_id, f"🚀 YouTube Scheduled!\n{yt_url}")
            return

    if target_ist is not None:
        wait_until_viral_slot(target_ist)

    results = []
    if want_yt:
        yt_url = upload_to_youtube(mp4_path, yt_t, ig_c, tags, privacy=yt_priv, publish_at_ist=None)
        if yt_url:
            results.append(f"▶️ YouTube: {yt_url}")
    if want_ig:
        ig_ok = upload_to_instagram(mp4_path, ig_c, tags)
        if ig_ok:
            results.append("📸 Instagram Reel: Published!")
    if results:
        tg_notify(bot_token, chat_id, "🎉 Upload Complete!\n" + "\n".join(results))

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
    try:
        tg_timeout = int(float(os.environ.get("TG_APPROVAL_TIMEOUT", "") or "10"))
    except Exception:
        tg_timeout = 10
    try:
        max_regen = max(1, min(5, int(float(os.environ.get("MAX_REGEN_ATTEMPTS", "") or "3"))))
    except Exception:
        max_regen = 3

    hist = load_history()
    avoid_topics = list(hist.get("topics", []))

    approved_mp4 = None
    approved_script = None
    for attempt in range(1, max_regen + 1):
        topic_for_run = custom_topic if attempt == 1 else ""
        script_obj = generate_viral_script(niche, topic_for_run, avoid_topics, target_sec=target_sec)
        out_mp4 = render_stickman_edu_reel(script_obj, voice_style, watermark, attempt_no=attempt)

        decision = request_telegram_approval(
            out_mp4, script_obj,
            timeout_sec=tg_timeout,
            attempt_no=attempt,
            max_attempts=max_regen,
        )
        if decision == "approve":
            approved_mp4 = out_mp4
            approved_script = script_obj
            break

        rej_slug = str(script_obj.get("topic_slug", "")).strip()
        if rej_slug and rej_slug not in avoid_topics:
            avoid_topics.append(rej_slug)
        try:
            if os.path.isfile(out_mp4):
                os.remove(out_mp4)
        except Exception:
            pass
        if attempt == max_regen:
            bot_token = os.environ.get("TG_BOT_TOKEN", "").strip()
            chat_id = os.environ.get("TG_CHAT_ID", "").strip()
            tg_notify(bot_token, chat_id, f"🛑 All {max_regen} videos rejected. Upload cancelled!")
            log(f"=== ALL {max_regen} ATTEMPTS REJECTED BY USER. UPLOAD CANCELLED! ===")
            return

    if approved_mp4 and approved_script:
        handle_auto_upload(approved_mp4, approved_script, upload_mode, upload_time_mode)
        slug = str(approved_script.get("topic_slug", "")).strip()
        if slug and slug not in hist["topics"]:
            hist["topics"].append(slug)
            save_history(hist)
            log(f"Saved '{slug}' to {HISTORY_FILE} (never repeats!).")

    log("=== 100% EDUCATIONAL STICKMAN + TELEGRAM APPROVAL AUTO-PILOT COMPLETE! ===")

if __name__ == "__main__":
    main()
