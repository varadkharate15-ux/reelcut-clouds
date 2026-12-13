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

ENG_SCENE_TYPES = [
    "bullet_train_track",
    "jet_engine_turbine",
    "submarine_deep_sea",
    "high_voltage_grid",
    "mega_dam_hydro",
    "airplane_wing_sky",
    "blueprint_cutaway",
    "rocket_launch_thrust",
    "bridge_suspension_load",
    "reactor_core_energy",
    "tunnel_boring_shield",
    "clock_tension",
]

PSYCH_SCENE_TYPES = [
    "hook_spotlight",
    "street_rain_talk",
    "eye_contact_lock",
    "mask_reveal",
    "mind_spark_neural",
    "chess_mastermind",
    "puppet_strings",
    "clock_tension",
    "crowd_spotlight",
    "walk_away_echo",
    "deep_talk_orbs",
    "brain_storm_finale",
]

ALL_SCENE_TYPES = list(dict.fromkeys(ENG_SCENE_TYPES + PSYCH_SCENE_TYPES))

NICHE_PROFILES = {
    "viral_engineering_hindi": {
        "label": "Mega-Engineering & Impossible Machine Mysteries (Hindi)",
        "prompt_focus": "Mind-blowing real-world mega-engineering paradoxes in Trains & Indian Railways (25,000V OHE, wheels, couplings, brakes, tunnels), Airplanes & Helicopters (jet engines at 2,000°C, cabin pressure, wings, landing gear), Giant Ships & Submarines (deep-sea pressure, propellers, ballast), High-Voltage Transformers & Power Grids (4,00,000V live lines, substations), and Mega Dams.",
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
_GEMINI_TTS_DEAD = False
_YT_ACCESS_TOKEN = None
_FONT_CACHE = {}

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

def get_font(size, serif=False):
    key = (size, serif)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"]
        if serif else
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

# ================= STEP 1: GEMINI VIRAL DIRECTOR & 2-MINUTE 8-BEAT SCRIPTWRITER =================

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
    log(f"Gemini Script Models Queue: {_CACHED_TEXT_MODELS}")
    if _CACHED_TTS_MODELS:
        log(f"Gemini Native TTS Models Found: {_CACHED_TTS_MODELS}")
    return _CACHED_TEXT_MODELS

def generate_viral_script(niche_key, custom_topic, past_topics, target_sec=120):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing! GitHub Secrets madhe GEMINI_API_KEY add kara.")

    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["viral_engineering_hindi"])
    avoid_list = ", ".join(past_topics[-25:]) if past_topics else "None"
    is_eng = (niche_key == "viral_engineering_hindi")

    num_scenes = max(8, min(14, int(round(target_sec / 10.0))))
    total_words_min = int(target_sec * 3.45)
    total_words_max = int(target_sec * 3.70)
    words_per_scene = max(24, int(round((total_words_min + total_words_max) / (2.0 * num_scenes))))

    if is_eng:
        topic_rule = f'Use this exact engineering topic: "{custom_topic}"' if custom_topic else (
            f"Invent 1 FRESH, real-world 'Kya Sach Mein?!' mega-engineering paradox in: {prof['prompt_focus']}. "
            "Focus on an extreme real condition (e.g., 25,000V wire, 2,000°C jet turbine, 500-ton airplane landing, "
            "deep-sea submarine pressure, 5,000-ton freight train coupling, or mega dam gates) where common sense says "
            "it should melt, explode, sink, or snap—yet real engineering saves it!"
        )
        scene_guide = """Choose a DIFFERENT cinematic "scene_type" for EVERY scene (never repeat!) strictly from these 12 engineering visuals:
   - "bullet_train_track": High-speed aerodynamic train racing on glowing steel tracks with 25,000V overhead wire sparks.
   - "jet_engine_turbine": Glowing 2,000°C jet engine turbine fan blades spinning with high-pressure airflow streams.
   - "submarine_deep_sea": Deep-sea submarine descending under crushing ocean pressure waves & glowing sonar rings.
   - "high_voltage_grid": Towering 4,00,000V power transmission tower with crackling electric arcs & transformer coils.
   - "mega_dam_hydro": Giant concrete dam holding back surging water pressure with spinning golden hydro-turbine.
   - "airplane_wing_sky": Commercial jet flying at 35,000 ft through storm clouds with lightning & wing lift vectors.
   - "blueprint_cutaway": Precision mechanical gears, pistons & glowing golden engineering schematic blueprint.
   - "rocket_launch_thrust": Heavy space/missile booster engine igniting with supersonic shock diamonds & thrust vectoring.
   - "bridge_suspension_load": Mega suspension bridge cables handling extreme wind & heavy freight load tension.
   - "reactor_core_energy": High-energy nuclear/thermal reactor core with cooling rods & glowing heat-exchanger loops.
   - "tunnel_boring_shield": Giant underground tunnel boring cutterhead carving rock against water & earth pressure.
   - "clock_tension": Giant ticking neon clock + live pulsing pressure wave for critical failure/twist moments."""
        arch_rules = f"""STRICT 2-MINUTE ({target_sec} SECONDS) 8-BEAT VIRAL ENGINEERING STORYTELLING RULES:
1. Write EXACTLY {num_scenes} fast, gripping scenes so the total spoken narration is **{total_words_min} to {total_words_max} Hindi words** (~{words_per_scene} spoken words per scene = ~2 minutes runtime!). Do NOT write short 1-line scenes—every scene must have 2-3 punchy, suspense-packed spoken sentences!
2. Scene 1 (BEAT 1 - Extreme Paradox Hook): Start immediately with `"सोचो यार..."` or `"क्या आपने कभी गौर किया है यार..."` + concrete extreme numbers + `"सीधा साइंस तो यही कहेगा कि..."` + impossible question.
3. Scenes 2-3 (BEAT 2 - Myth Buster & Failure Chain): Destroy two wrong guesses (`"बहुत से लोग सोचते हैं कि... पर यकीन मानो..."` with exact step-by-step disaster in seconds/minutes like `"5 सेकंड में जलकर राख हो जाएगा"`).
4. Scenes 4-5 (BEAT 3 & 4 - Real Villain + Secret Weapon): Name the real physics danger (`"यहां का असली विलेन है..."`) and dramatically reveal the 100% authentic real-world engineering system/part!
5. Scenes 6-8 (BEAT 5 - Desi Everyday Analogy + Step-by-Step Mechanism): Explain how it works using a relatable Indian everyday object (`"यह सिस्टम आखिर काम कैसे करता है जानते हो? ठीक जैसे..."` e.g., pressure cooker whistle, bicycle tube, boiling milk, umbrella in rain -> `"ठीक इसी तरह..."`), walking through the exact mechanical steps in detail.
6. Scenes 9-10 (BEAT 6 - Secondary "Maut Ka Twist"): Drop a deadlier what-if edge case (`"लेकिन यहीं पर छुपा है सबसे खतरनाक मौत का ट्विस्ट... मान लो अगर..."`) with high-stakes tension.
7. Scene 11 (BEAT 7 - Backup Failsafe): Reveal the real secondary safety mechanism with crisp numbers (`"1 मिलीसेकंड में"`, `"बिना बिजली के अपने वजन से"`).
8. Scene 12 (BEAT 8 - Awe-Inspiring Payoff & CTA): Tie both engineering marvels together in 1 punchy line + `"ऐसी ही रोमांचक इंजीनियरिंग जानने के लिए सब्सक्राइब ज़रूर करें!"`.
9. SUSPENSE ENGINE: Keep open loops between scenes, never go >25 words without a question, hard number, sensory failure picture, or `"मान लो अगर..."`. Use natural conversational Hindi with familiar English technical terms written cleanly in Devanagari (`प्रेशर`, `सेंसर`, `इंजन`, `वोल्टेज`, `ब्रेक`, `टर्बाइन`) — NEVER archaic Sanskritized Hindi (`अभियांत्रिकी`, `उपकरण`, `अत्यधिक`)."""
        example_json = """{
  "topic_slug": "Train 25000V Wire Rain Mystery",
  "top_title": "25,000V TRAIN WIRE",
  "yt_title": "तेज़ बारिश में 25,000V तार से Train में करंट क्यों नहीं फैलता? ⚡ #shorts",
  "ig_caption": "सीधा साइंस तो यही कहेगा कि बारिश में पूरी Train को करंट लग जाना चाहिए! पर इंजीनियरों ने क्या कमाल किया है? 👇",
  "hashtags": "#shorts #engineering #indianrailways #science #hindifacts",
  "scenes": [
    {
      "scene_type": "bullet_train_track",
      "badge_text": "25,000 VOLTS",
      "impact_sfx": true,
      "narration_hindi": "सोचो यार, मूसलाधार बारिश हो रही है और ट्रेन की छत पर लगा पैंटोग्राफ सीधे 25,000 वोल्ट के खुले तार को छू रहा है। सीधा साइंस तो यही कहेगा कि पानी से करंट फैलकर पूरी ट्रेन को राख बना देगा, फिर भी अंदर बैठे हज़ारों यात्री सुरक्षित कैसे रहते हैं?",
      "subtitle_hinglish": "Tez baarish me 25,000V khule taar se Train me current kyun nahi failta?"
    }
  ]
}"""
    else:
        topic_rule = f'Use this exact topic: "{custom_topic}"' if custom_topic else f"Invent 1 FRESH, ultra-viral, curiosity-packed topic in this niche: {prof['prompt_focus']}"
        scene_guide = """Choose a DIFFERENT cinematic "scene_type" for EVERY scene (never repeat!) strictly from:
   - "hook_spotlight", "street_rain_talk", "eye_contact_lock", "mask_reveal", "mind_spark_neural", "chess_mastermind", "puppet_strings", "clock_tension", "crowd_spotlight", "walk_away_echo", "deep_talk_orbs", "brain_storm_finale"."""
        arch_rules = f"""STRICT 2-MINUTE ({target_sec} SECONDS) VIRAL STORYBOARD RULES:
1. Write EXACTLY {num_scenes} fast, gripping scenes totaling **{total_words_min} to {total_words_max} Hindi words** (~{words_per_scene} spoken words per scene = ~2 minutes runtime!).
2. Scene 1: MASSIVE PATTERN-INTERRUPT HOOK (zero intro! Start with an irresistible psychological secret or shocking question).
3. Middle Scenes: Deep, layered real-life examples, psychological breakdowns, and step-by-step mind tricks in natural spoken Hinglish/Hindi.
4. Final Scene: Jaw-dropping twist + crisp save/comment/subscribe CTA."""
        example_json = """{
  "topic_slug": "Spot Fake Friends In 5 Seconds",
  "top_title": "FAKE FRIENDS",
  "yt_title": "Nakli dost ko 5 second me aise pehchano 😱 #shorts",
  "ig_caption": "99% log is ek chhoti si aadat ko ignore kar dete hain! 👇",
  "hashtags": "#shorts #psychology #darkpsychology #mindfacts #reels",
  "scenes": [
    {
      "scene_type": "mask_reveal",
      "badge_text": "99% MISS THIS",
      "impact_sfx": true,
      "narration_hindi": "अगर कोई तुम्हारे सामने हमेशा मीठा बनता है, तो उसका असली चेहरा पाँच सेकंड में कैसे पकड़ना है आज ध्यान से समझो।",
      "subtitle_hinglish": "Agar koi samne hamesha meetha banta hai toh asli chehra 5 second me dekho"
    }
  ]
}"""

    prompt = f"""You are India's #1 faceless animated Shorts & Reels director (2M+ views per reel, 98% retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{topic_rule}
NEVER repeat these past topics: [{avoid_list}].

{arch_rules}

{scene_guide}
- For each scene include:
  - "badge_text": Short 2-3 word ALL-CAPS neon pill tag (e.g. "25,000 VOLTS", "MAUT KA TWIST", "REAL SCIENCE", "FAILSAFE").
  - "impact_sfx": true on the 3-4 most dramatic scenes (Scene 1 hook + mid twist + finale), false otherwise.
- Also return:
  - "topic_slug": Short unique English topic name (3-6 words).
  - "top_title": Ultra-punchy 2-3 word ALL-CAPS title (e.g. "25,000V TRAIN", "JET TURBINE", "DEEP SUBMARINE").
  - "yt_title": Scroll-stopping Hindi/Hinglish YouTube Shorts title (42-68 chars) + 1 emoji + #shorts.
  - "ig_caption": 2-line engaging Hinglish caption with a comment-bait question.
  - "hashtags": 5 focused hashtags starting with {prof['tags']}.

Return ONLY valid JSON matching this schema:
{example_json}"""

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.88, "responseMimeType": "application/json"},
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
                        log(f"=== STEP 1: 2-MIN STORYBOARD ({model_name}) -> {obj.get('topic_slug')} ({len(obj['scenes'])} scenes, ~{w_cnt} words) ===")
                        return obj
        except urllib.error.HTTPError as e:
            log(f"Gemini script ({model_name}) HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:180]}")
            if e.code == 429:
                time.sleep(2)
        except Exception as e:
            log(f"Gemini script ({model_name}) error: {e}")

    raise RuntimeError("Gemini script generation failed on all models. Check GEMINI_API_KEY.")

# ================= STEP 2: DEEP CINEMATIC HINDI STORYTELLER VOICE + STUDIO MASTERING =================

def try_elevenlabs_tts(text_hindi, voice_style, out_path):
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
        log(f"  -> ElevenLabs note ({r.status_code}): {r.text[:120]}")
    except Exception as e:
        log(f"  -> ElevenLabs note: {e}")
    return False

def try_gemini_native_tts(text_hindi, voice_style, out_wav):
    global _GEMINI_TTS_DEAD
    if _GEMINI_TTS_DEAD or not _CACHED_TTS_MODELS:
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

    hit_fail = 0
    for m in _CACHED_TTS_MODELS:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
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
                    if os.path.isfile(out_wav) and os.path.getsize(out_wav) > 1500:
                        return True
        except urllib.error.HTTPError as e:
            hit_fail += 1
            log(f"  -> Gemini TTS ({m}) HTTP {e.code}")
        except Exception as e:
            hit_fail += 1
            log(f"  -> Gemini TTS ({m}) note: {str(e)[:90]}")
    if hit_fail >= len(_CACHED_TTS_MODELS):
        _GEMINI_TTS_DEAD = True
    return False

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
            af = "aresample=44100,asetrate=44100*0.97,aresample=44100,atempo=1.03,highpass=f=85,treble=g=2.5:f=4000,acompressor=threshold=-16dB:ratio=3:attack=8:release=110"
        else:
            af = "aresample=44100,asetrate=44100*0.86,aresample=44100,atempo=1.16,highpass=f=60,bass=g=6.5:f=115,equalizer=f=450:t=q:w=1.5:g=-3.5,treble=g=3.5:f=3800,acompressor=threshold=-16dB:ratio=3.5:attack=8:release=100"
    else:
        if is_female:
            af = "aresample=44100,asetrate=44100*0.96,aresample=44100,atempo=1.05,highpass=f=85,treble=g=2:f=4000,acompressor=threshold=-16dB:ratio=3:attack=8:release=100"
        else:
            af = "aresample=44100,asetrate=44100*0.77,aresample=44100,atempo=1.30,highpass=f=60,bass=g=7:f=110,equalizer=f=480:t=q:w=1.5:g=-4,treble=g=3.5:f=3600,acompressor=threshold=-16dB:ratio=3.5:attack=8:release=100"

    p = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", in_path,
        "-vn", "-ac", "1", "-ar", "44100", "-af", af, out_wav
    ], capture_output=True)
    if p.returncode == 0 and os.path.isfile(out_wav) and os.path.getsize(out_wav) > 1000:
        return out_wav
    return in_path

def synth_voice_scene(text_hindi, voice_style, out_wav, scene_idx=1):
    raw_tmp = out_wav + ".raw.audio"
    engine_used = None

    if try_elevenlabs_tts(text_hindi, voice_style, raw_tmp):
        engine_used = "elevenlabs"

    if not engine_used and try_gemini_native_tts(text_hindi, voice_style, raw_tmp):
        engine_used = "gemini_tts"

    if not engine_used:
        candidates = (
            [("hi-IN-SwaraNeural", "+4%", "-2Hz")]
            if "female" in voice_style else
            [("hi-IN-ArjunNeural", "+2%", "-8Hz"), ("hi-IN-MadhurNeural", "+2%", "-10Hz")]
        )
        try:
            import edge_tts
            for v_id, v_rate, v_pitch in candidates:
                try:
                    async def _run():
                        comm = edge_tts.Communicate(text_hindi, v_id, rate=v_rate, pitch=v_pitch)
                        await comm.save(raw_tmp)
                    asyncio.run(_run())
                    if os.path.isfile(raw_tmp) and os.path.getsize(raw_tmp) > 800:
                        engine_used = "edge_tts"
                        break
                except Exception:
                    continue
        except Exception as e:
            log(f"  -> edge-tts note: {str(e)[:100]}")

    if not engine_used:
        from gtts import gTTS
        gTTS(text=text_hindi, lang="hi", slow=False).save(raw_tmp)
        engine_used = "gtts"

    log(f"  -> Scene {scene_idx} Voice OK [Engine: {engine_used} + Studio Deep Baritone FX]")
    return apply_studio_voice_fx(raw_tmp, out_wav, voice_style, engine_used)

def read_pcm_mono(path, sr=44100):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    buf = array.array("h")
    if p.returncode == 0 and p.stdout:
        buf.frombytes(p.stdout[:len(p.stdout) - (len(p.stdout) % 2)])
    return buf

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
        while s0 < len(pcm) and abs(pcm[s0]) < 240:
            s0 += 1
        s1 = len(pcm) - 1
        while s1 > s0 and abs(pcm[s1]) < 240:
            s1 -= 1
        trimmed = pcm[max(0, s0 - 950):min(len(pcm), s1 + 2600)]
        if len(trimmed) < sr // 2:
            trimmed = pcm
        peak = max((abs(x) for x in trimmed), default=1) or 1
        gain = min(2.4, 24800.0 / peak)
        norm = array.array("h", [max(-30000, min(30000, int(x * gain))) for x in trimmed])
        seg = norm + array.array("h", [0] * int(sr * 0.22))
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
            w_len = int(0.28 * sr)
            w_start = max(0, start_i - int(0.14 * sr))
            lp = 0.0
            for k in range(w_len):
                pos = w_start + k
                if pos >= total_s:
                    break
                u = k / w_len
                env = math.sin(u * math.pi) ** 1.5
                alpha = 0.04 + 0.24 * env
                lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
                sfx[pos] += lp * env * 2800.0
        if idx == 0 or (idx < len(impact_flags) and impact_flags[idx]):
            b_len = int(0.55 * sr)
            phase = 0.0
            for k in range(b_len):
                pos = start_i + k
                if pos >= total_s:
                    break
                u = k / b_len
                freq = 95.0 * (0.38 ** u)
                phase += 2.0 * math.pi * freq / sr
                env = math.exp(-4.8 * u) * min(1.0, k / 180.0)
                sfx[pos] += math.sin(phase) * env * 4200.0

    custom_bgm_path = find_custom_bgm()
    bgm_pcm = None
    if custom_bgm_path:
        raw_bgm = read_pcm_mono(custom_bgm_path, sr=sr)
        if len(raw_bgm) > sr:
            b_peak = max((abs(x) for x in raw_bgm), default=1) or 1
            b_norm = 20000.0 / b_peak
            bgm_pcm = array.array("h", [max(-30000, min(30000, int(x * b_norm))) for x in raw_bgm])
            log(f"  -> CUSTOM BGM LOADED: '{custom_bgm_path}' ({len(raw_bgm)/sr:.1f}s) with smooth voice auto-ducking!")

    out_pcm = array.array("h", [0] * total_s)
    two_pi = 2.0 * math.pi

    if bgm_pcm is not None:
        blen = len(bgm_pcm)
        fade_out_s = int(1.8 * sr)
        for i in range(total_s):
            fi = min(n_frames - 1, int(i / spf))
            duck = 0.28 - 0.12 * lip_env[fi]
            if i > total_s - fade_out_s:
                duck *= max(0.0, (total_s - i) / fade_out_s)
            v = full_voice[i] + bgm_pcm[i % blen] * duck + sfx[i]
            out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))
    else:
        log("  -> Using built-in Emotional Storytelling Piano/Guitar BGM (upload 'bgm.mp3' in repo for custom music!).")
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
            pluck_env = math.exp(-5.2 * nt) * min(1.0, nt / 0.012)
            pluck = (math.sin(two_pi * n_freq * t) * 0.72 + math.sin(two_pi * n_freq * 2.0 * t) * 0.28) * pluck_env * 2300.0
            pad = (
                math.sin(two_pi * (chord[0] * 0.5) * t) * 1150.0
                + math.sin(two_pi * chord[1] * t) * 520.0
                + math.sin(two_pi * chord[2] * t) * 420.0
            ) * (0.65 + 0.35 * math.sin(two_pi * 0.25 * t))
            duck = 1.0 - 0.32 * lip_env[fi]
            if i > total_s - fade_out_s:
                duck *= max(0.0, (total_s - i) / fade_out_s)
            v = full_voice[i] + (pluck + pad) * duck + sfx[i]
            out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_pcm.tobytes())

    return timings, total_dur, lip_env

# ================= STEP 3: 24FPS CINEMATIC 2D ENGINEERING & STORY ANIMATION ENGINE =================

def draw_limb(draw, p1, p2, width, color):
    draw.line([p1, p2], fill=color, width=width)
    r = width * 0.5
    for px, py in (p1, p2):
        draw.ellipse((px - r, py - r, px + r, py + r), fill=color)

def draw_gear(draw, cx, cy, r_outer, r_inner, teeth, angle, fill_col, outline_col):
    pts = []
    steps = teeth * 4
    for i in range(steps):
        ang = angle + (2.0 * math.pi * i / steps)
        rad = r_outer if (i % 4 in (0, 1)) else r_inner
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    draw.polygon(pts, fill=fill_col, outline=outline_col)
    hr = r_inner * 0.42
    draw.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=(8, 10, 18, 255), outline=outline_col, width=3)

def draw_stylized_character(draw, cx, foot_y, scale=1.0, color=(255, 214, 58, 255), facing=1,
                            pose="explain", t=0.0, mouth_open=0.0, blink=False, expr="calm",
                            draw_face=True, head_tilt=0.0):
    s = scale
    lw = max(3, int(round(11.5 * s)))
    head_r = 45.0 * s
    torso_h = 114.0 * s
    leg_len = 124.0 * s

    bob = math.sin(t * 3.4) * 3.8 * s
    if pose == "walk":
        bob = -abs(math.sin(t * 7.2)) * 10.5 * s
    elif pose in ("explain", "point_up"):
        bob += mouth_open * -3.5 * s

    hip_y = foot_y - leg_len + bob
    neck_y = hip_y - torso_h
    head_cy = neck_y - head_r * 0.90

    if pose == "walk":
        ph = t * 7.2
        l_str = math.sin(ph) * 44 * s * facing
        r_str = math.sin(ph + math.pi) * 44 * s * facing
        l_up = max(0.0, -math.cos(ph)) * 17 * s
        r_up = max(0.0, -math.cos(ph + math.pi)) * 17 * s
        lk = (cx + l_str * 0.55 + 7 * s * facing, hip_y + leg_len * 0.5 - l_up * 0.5)
        rk = (cx + r_str * 0.55 + 7 * s * facing, hip_y + leg_len * 0.5 - r_up * 0.5)
        lf = (cx + l_str, foot_y - l_up)
        rf = (cx + r_str, foot_y - r_up)
    elif pose == "sit":
        hip_y = foot_y - leg_len * 0.56 + bob * 0.4
        neck_y = hip_y - torso_h * 0.94
        head_cy = neck_y - head_r * 0.90
        lk = (cx + 58 * s * facing, hip_y + 4 * s)
        rk = (cx + 42 * s * facing, hip_y + 10 * s)
        lf = (cx + 66 * s * facing, foot_y)
        rf = (cx + 46 * s * facing, foot_y)
    else:
        lk = (cx - 18 * s, hip_y + leg_len * 0.5)
        rk = (cx + 18 * s, hip_y + leg_len * 0.5)
        lf = (cx - 24 * s, foot_y)
        rf = (cx + 24 * s, foot_y)

    hip = (cx, hip_y)
    draw_limb(draw, hip, lk, lw, color)
    draw_limb(draw, lk, lf, lw, color)
    draw_limb(draw, lf, (lf[0] + 16 * s * facing, lf[1]), lw, color)
    draw_limb(draw, hip, rk, lw, color)
    draw_limb(draw, rk, rf, lw, color)
    draw_limb(draw, rf, (rf[0] + 16 * s * facing, rf[1]), lw, color)

    lean = (16 if pose == "sad" else (7 if pose in ("explain", "offer", "puppet") else 0)) * s * facing
    neck = (cx + lean, neck_y)
    head_cx = cx + lean * 1.25 + head_tilt * 8 * s

    sw_top = 18 * s
    sw_bot = 11 * s
    draw.polygon([
        (neck[0] - sw_top, neck[1] + 6 * s),
        (neck[0] + sw_top, neck[1] + 6 * s),
        (hip[0] + sw_bot, hip[1]),
        (hip[0] - sw_bot, hip[1]),
    ], fill=color)
    draw.ellipse((neck[0] - sw_top, neck[1] - 4 * s, neck[0] + sw_top, neck[1] + 18 * s), fill=color)
    draw.ellipse((hip[0] - sw_bot, hip[1] - 8 * s, hip[0] + sw_bot, hip[1] + 10 * s), fill=color)

    sh = (neck[0], neck[1] + 12 * s)
    wave = math.sin(t * 5.2) * 14 * s

    if pose == "explain":
        e1 = (sh[0] + 46 * s * facing, sh[1] + 20 * s)
        h1 = (sh[0] + 82 * s * facing, sh[1] - 28 * s + wave)
        e2 = (sh[0] - 28 * s * facing, sh[1] + 42 * s)
        h2 = (sh[0] - 20 * s * facing, sh[1] + 84 * s)
    elif pose == "point_up":
        e1 = (sh[0] + 46 * s * facing, sh[1] - 10 * s)
        h1 = (sh[0] + 62 * s * facing, sh[1] - 78 * s + wave * 0.45)
        e2 = (sh[0] - 28 * s * facing, sh[1] + 44 * s)
        h2 = (sh[0] - 20 * s * facing, sh[1] + 88 * s)
    elif pose == "think":
        e1 = (sh[0] + 34 * s * facing, sh[1] + 32 * s)
        h1 = (head_cx + 12 * s * facing, head_cy + head_r * 0.85)
        e2 = (sh[0] - 30 * s * facing, sh[1] + 36 * s)
        h2 = (sh[0] + 18 * s * facing, sh[1] + 42 * s)
    elif pose == "offer":
        e1 = (sh[0] + 48 * s * facing, sh[1] + 24 * s)
        h1 = (sh[0] + 98 * s * facing, sh[1] + 10 * s + wave * 0.4)
        e2 = (sh[0] - 24 * s * facing, sh[1] + 44 * s)
        h2 = (sh[0] - 18 * s * facing, sh[1] + 86 * s)
    elif pose == "hold_mask":
        e1 = (sh[0] + 44 * s * facing, sh[1] + 22 * s)
        h1 = (head_cx + 58 * s * facing, head_cy + 8 * s + math.sin(t * 2.8) * 10 * s)
        e2 = (sh[0] - 24 * s * facing, sh[1] + 44 * s)
        h2 = (sh[0] - 18 * s * facing, sh[1] + 86 * s)
    elif pose == "puppet":
        e1 = (sh[0] + 36 * s * facing, sh[1] + 16 * s + wave * 0.5)
        h1 = (sh[0] + 72 * s * facing, sh[1] + 32 * s - wave * 0.5)
        e2 = (sh[0] - 36 * s * facing, sh[1] + 16 * s - wave * 0.5)
        h2 = (sh[0] - 72 * s * facing, sh[1] + 32 * s + wave * 0.5)
    elif pose == "sad":
        e1 = (sh[0] + 28 * s * facing, sh[1] + 38 * s)
        h1 = (sh[0] + 6 * s * facing, sh[1] + 28 * s)
        e2 = (sh[0] - 22 * s * facing, sh[1] + 48 * s)
        h2 = (sh[0] - 10 * s * facing, sh[1] + 92 * s)
    elif pose == "sit":
        e1 = (sh[0] + 42 * s * facing, sh[1] + 28 * s)
        h1 = (sh[0] + 84 * s * facing, sh[1] + 12 * s + wave * 0.5)
        e2 = (sh[0] - 22 * s * facing, sh[1] + 44 * s)
        h2 = (sh[0] + 16 * s * facing, sh[1] + 64 * s)
    elif pose == "walk":
        sw = math.sin(t * 7.2) * 36 * s * facing
        e1 = (sh[0] - sw * 0.55, sh[1] + 42 * s)
        h1 = (sh[0] - sw, sh[1] + 82 * s)
        e2 = (sh[0] + sw * 0.55, sh[1] + 42 * s)
        h2 = (sh[0] + sw, sh[1] + 82 * s)
    else:
        e1 = (sh[0] + 28 * s * facing, sh[1] + 42 * s)
        h1 = (sh[0] + 22 * s * facing, sh[1] + 86 * s)
        e2 = (sh[0] - 28 * s * facing, sh[1] + 42 * s)
        h2 = (sh[0] - 22 * s * facing, sh[1] + 86 * s)

    draw_limb(draw, sh, e2, max(2, lw - 2), color)
    draw_limb(draw, e2, h2, max(2, lw - 2), color)
    draw_limb(draw, sh, e1, max(2, lw - 2), color)
    draw_limb(draw, e1, h1, max(2, lw - 2), color)

    if pose == "point_up":
        draw_limb(draw, h1, (h1[0] + 2 * s * facing, h1[1] - 22 * s), max(2, int(6 * s)), color)
    elif pose == "explain":
        draw_limb(draw, h1, (h1[0] + 10 * s * facing, h1[1] - 16 * s), max(2, int(5 * s)), color)
        draw_limb(draw, h1, (h1[0] - 4 * s * facing, h1[1] - 18 * s), max(2, int(5 * s)), color)

    draw.ellipse((head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r), fill=color)
    if draw_face and color[3] > 200:
        hl_col = (min(255, color[0] + 35), min(255, color[1] + 35), min(255, color[2] + 35), 110)
        draw.arc((head_cx - head_r + 4*s, head_cy - head_r + 4*s, head_cx + head_r - 4*s, head_cy + head_r - 4*s),
                 200, 310, fill=hl_col, width=max(2, int(4 * s)))

        fx = head_cx + 10 * s * facing
        ey = head_cy - 5 * s
        edx = 12 * s
        er = max(2.4, 4.8 * s)
        fc = (15, 15, 22, 255)

        for ex in (fx - edx, fx + edx):
            if blink:
                draw.line([(ex - er, ey), (ex + er, ey)], fill=fc, width=max(2, int(2.8 * s)))
            else:
                draw.ellipse((ex - er, ey - er, ex + er, ey + er), fill=fc)
                draw.ellipse((ex - er*0.45, ey - er*0.55, ex + er*0.15, ey - er*0.05), fill=(255, 255, 255, 220))

        if expr == "sad":
            draw.line([(fx - edx - 7*s, ey - 9*s), (fx - edx + 6*s, ey - 16*s)], fill=fc, width=max(2, int(2.8*s)))
            draw.line([(fx + edx - 6*s, ey - 16*s), (fx + edx + 7*s, ey - 9*s)], fill=fc, width=max(2, int(2.8*s)))
        elif expr == "intense":
            draw.line([(fx - edx - 7*s, ey - 16*s), (fx - edx + 6*s, ey - 10*s)], fill=fc, width=max(2, int(3.0*s)))
            draw.line([(fx + edx - 6*s, ey - 10*s), (fx + edx + 7*s, ey - 16*s)], fill=fc, width=max(2, int(3.0*s)))
        elif expr == "think":
            draw.line([(fx - edx - 6*s, ey - 13*s), (fx - edx + 5*s, ey - 13*s)], fill=fc, width=max(2, int(2.6*s)))
            draw.line([(fx + edx - 5*s, ey - 18*s), (fx + edx + 6*s, ey - 14*s)], fill=fc, width=max(2, int(2.6*s)))
        elif expr == "curious":
            draw.arc((fx - edx - 6*s, ey - 19*s, fx - edx + 6*s, ey - 8*s), 190, 350, fill=fc, width=max(2, int(2.5*s)))
            draw.arc((fx + edx - 6*s, ey - 19*s, fx + edx + 6*s, ey - 8*s), 190, 350, fill=fc, width=max(2, int(2.5*s)))

        my = head_cy + 16 * s
        mw = 10 * s
        if mouth_open > 0.14:
            mh = max(3.5, 9.5 * s * min(1.0, mouth_open))
            draw.ellipse((fx - mw * 0.75, my - mh * 0.45, fx + mw * 0.75, my + mh * 0.75), fill=fc)
        elif expr == "sad":
            draw.arc((fx - mw, my, fx + mw, my + 11 * s), 200, 340, fill=fc, width=max(2, int(2.8 * s)))
        elif expr == "smile":
            draw.arc((fx - mw, my - 7 * s, fx + mw, my + 7 * s), 20, 160, fill=fc, width=max(2, int(2.8 * s)))
        else:
            draw.line([(fx - mw * 0.65, my), (fx + mw * 0.65, my)], fill=fc, width=max(2, int(2.8 * s)))

    return {"head": (head_cx, head_cy), "hand1": h1, "hand2": h2, "hip": hip}

def make_scene_backdrop(scene_type):
    bg = Image.new("RGBA", (W, H), (5, 6, 12, 255))
    d = ImageDraw.Draw(bg)
    top_col = (10, 18, 34) if scene_type in ("submarine_deep_sea", "mega_dam_hydro", "airplane_wing_sky", "bridge_suspension_load") else (16, 18, 30)
    for y in range(0, H, 8):
        u = y / H
        r = int(top_col[0] * (1 - u) + 4 * u)
        g = int(top_col[1] * (1 - u) + 5 * u)
        b = int(top_col[2] * (1 - u) + 10 * u)
        d.rectangle((0, y, W, y + 8), fill=(r, g, b, 255))

    lc = (44, 48, 66, 255)
    lc2 = (26, 29, 42, 255)
    floor_y = 930

    if scene_type == "blueprint_cutaway":
        for gx in range(0, W, 48):
            d.line([(gx, 180), (gx, 1020)], fill=(22, 34, 52, 130), width=1)
        for gy in range(180, 1020, 48):
            d.line([(0, gy), (W, gy)], fill=(22, 34, 52, 130), width=1)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type == "bullet_train_track":
        d.line([(0, 420), (W, 420)], fill=(65, 210, 255, 160), width=3)
        d.line([(0, 442), (W, 442)], fill=(45, 70, 95, 130), width=2)
        for px in (110, 610):
            d.line([(px, 380), (px, floor_y)], fill=(40, 46, 64, 255), width=6)
            d.line([(px, 420), (px + (40 if px < 300 else -40), 420)], fill=(65, 210, 255, 180), width=4)
        d.line([(0, floor_y), (W, floor_y)], fill=(120, 135, 160, 255), width=5)
        d.line([(0, floor_y + 12), (W, floor_y + 12)], fill=(55, 62, 82, 255), width=4)
    elif scene_type == "high_voltage_grid":
        tx = W // 2
        d.line([(tx - 110, floor_y), (tx - 32, 310)], fill=(55, 64, 86, 255), width=6)
        d.line([(tx + 110, floor_y), (tx + 32, 310)], fill=(55, 64, 86, 255), width=6)
        for cy_arm, aw in ((390, 175), (510, 225), (640, 195)):
            d.line([(tx - aw, cy_arm), (tx + aw, cy_arm)], fill=(65, 75, 98, 255), width=6)
            d.line([(0, cy_arm + 16), (tx - aw, cy_arm + 12)], fill=(40, 180, 255, 110), width=2)
            d.line([(tx + aw, cy_arm + 12), (W, cy_arm + 16)], fill=(40, 180, 255, 110), width=2)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type == "mega_dam_hydro":
        d.polygon([(140, floor_y), (235, 360), (315, 360), (345, floor_y)], fill=(34, 40, 56, 255), outline=(85, 98, 125, 255), width=3)
        d.rectangle((0, 410, 225, floor_y), fill=(16, 58, 96, 170))
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type == "bridge_suspension_load":
        for tx in (185, 535):
            d.rectangle((tx - 14, 340, tx + 14, floor_y), fill=(36, 42, 58, 255), outline=(85, 96, 120, 255), width=2)
            d.line([(tx - 32, 440), (tx + 32, 440)], fill=(85, 96, 120, 255), width=5)
        d.line([(0, 730), (W, 730)], fill=(255, 214, 58, 200), width=6)
        d.line([(0, floor_y), (W, floor_y)], fill=(20, 45, 75, 255), width=4)
    elif scene_type == "tunnel_boring_shield":
        d.rectangle((0, 340, W, floor_y), fill=(18, 16, 24, 255))
        for ry in range(370, floor_y, 70):
            d.line([(0, ry), (W, ry)], fill=(36, 32, 46, 180), width=2)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type in ("street_rain_talk", "walk_away_echo"):
        d.rectangle((495, 470, 680, floor_y), fill=(11, 13, 22, 255), outline=lc2, width=2)
        d.rectangle((25, 540, 160, floor_y), fill=(9, 11, 19, 255), outline=lc2, width=2)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type == "clock_tension":
        cx, cy, cr = W // 2, 575, 255
        d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(12, 10, 18, 200), outline=(140, 42, 55, 165), width=4)
        for h in range(12):
            ang = math.radians(h * 30)
            d.line([(cx + math.cos(ang)*(cr-30), cy + math.sin(ang)*(cr-30)), (cx + math.cos(ang)*(cr-10), cy + math.sin(ang)*(cr-10))],
                   fill=(210, 75, 85, 180), width=4 if h % 3 == 0 else 2)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    else:
        for r in (150, 275, 410):
            d.ellipse((W//2 - r, 590 - r, W//2 + r, 590 + r), outline=(24, 34, 52, 130), width=2)
        if scene_type not in ("submarine_deep_sea", "airplane_wing_sky", "jet_engine_turbine", "reactor_core_energy"):
            d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)

    return bg

def draw_neon_badge(img, text, local_t, tbt_mode=False):
    if not text or not text.strip():
        return
    txt = text.strip().upper()[:22]
    ease = min(1.0, local_t / 0.28)
    y_off = int((1.0 - ease) * -28)
    alpha = int(ease * 245)

    d = ImageDraw.Draw(img)
    f = get_font(26)
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 24, 11
    bw, bh = tw + px * 2, th + py * 2
    x0 = (W - bw) // 2
    y0 = (212 if tbt_mode else 188) + y_off

    border_col = (235, 55, 70, alpha) if tbt_mode else (255, 208, 55, alpha)
    bg_col = (25, 10, 14, int(alpha * 0.88)) if tbt_mode else (22, 20, 12, int(alpha * 0.88))
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=bh // 2, fill=bg_col, outline=border_col, width=3)
    d.text((x0 + px, y0 + py - 2), txt, font=f, fill=(255, 245, 220, alpha))

def make_glow_title_layer(title_text, tbt_mode=False):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not title_text.strip():
        return layer
    txt = title_text.strip().upper()[:24]
    f = get_font(46 if tbt_mode else 44, serif=tbt_mode)
    tmp = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), txt, font=f)
    tw = bb[2] - bb[0]
    tx, ty = (W - tw) // 2, 55
    if tbt_mode:
        td.text((tx, ty), txt, font=f, fill=(245, 38, 50, 235))
        glow = tmp.filter(ImageFilter.GaussianBlur(radius=10))
        layer.alpha_composite(glow, (0, 58))
        ImageDraw.Draw(layer).text((tx, ty + 58), txt, font=f, fill=(245, 52, 62, 255))
    else:
        td.text((tx, ty), txt, font=f, fill=(255, 192, 35, 210))
        glow = tmp.filter(ImageFilter.GaussianBlur(radius=9))
        layer.alpha_composite(glow, (0, 48))
        ImageDraw.Draw(layer).text((tx, ty + 48), txt, font=f, fill=(255, 234, 130, 255))
    return layer

def make_tbt_frame_mask():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    mask = Image.new("L", (W, H), 255)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((32, 275, W - 32, 1020), radius=48, fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=7))
    ov.putalpha(mask)
    return ov

def draw_glowing_chess_king(draw, cx, by, s=1.0, col=(255, 214, 58, 255)):
    draw.rectangle((cx - 5*s, by - 142*s, cx + 5*s, by - 110*s), fill=col)
    draw.rectangle((cx - 16*s, by - 132*s, cx + 16*s, by - 122*s), fill=col)
    draw.polygon([
        (cx - 26*s, by - 108*s), (cx + 26*s, by - 108*s),
        (cx + 18*s, by - 78*s), (cx - 18*s, by - 78*s)
    ], fill=col)
    draw.polygon([
        (cx - 16*s, by - 78*s), (cx + 16*s, by - 78*s),
        (cx + 30*s, by - 18*s), (cx - 30*s, by - 18*s)
    ], fill=col)
    draw.rounded_rectangle((cx - 38*s, by - 20*s, cx + 38*s, by), radius=8, fill=col)

def render_scene_frame(bg_img, scene_type, local_t, scene_dur, mouth_open, global_t, impact=False, tbt_mode=False):
    gw, gh = W // 4, H // 4
    glow_low = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_low)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)

    floor_y = 930
    y_col = (255, 214, 58, 255)
    y_glow = (255, 180, 20, 240)
    w_col = (242, 246, 255, 255)
    w_glow = (195, 220, 255, 90)
    red_glow = (255, 45, 70, 220)
    cyan_glow = (40, 225, 255, 210)

    blink_y = ((global_t % 3.6) > 3.46)
    blink_w = (((global_t + 1.3) % 4.0) > 3.87)
    prog = min(1.0, max(0.0, local_t / max(0.2, scene_dur)))

    for di in range(18):
        dx = (di * 83 + global_t * (14 + (di % 3) * 8)) % W
        dy = (260 + di * 57 - global_t * (18 + (di % 4) * 7)) % 720 + 200
        da = int(32 + 32 * math.sin(global_t * 2.4 + di))
        rr = 2 + (di % 3)
        mcol = (255, 215, 95, da) if di % 3 != 0 else (90, 220, 255, da)
        fd.ellipse((dx - rr, dy - rr, dx + rr, dy + rr), fill=mcol)

    if scene_type == "bullet_train_track":
        for si in range(14):
            sx = W - ((global_t * 950 + si * 97) % (W + 180))
            sy = 460 + (si * 33) % 430
            fd.line([(sx, sy), (sx + 110, sy)], fill=(90, 225, 255, 95), width=2)
        ty = 760 + math.sin(global_t * 24.0) * 2.5
        tx = 85 + math.sin(global_t * 2.2) * 28
        fd.polygon([(tx, ty + 145), (tx + 430, ty + 145), (tx + 545, ty + 112), (tx + 440, ty + 35), (tx, ty + 35)],
                   fill=(24, 30, 46, 255), outline=(255, 214, 58, 255), width=4)
        fd.line([(tx + 10, ty + 96), (tx + 515, ty + 96)], fill=(255, 214, 58, 255), width=6)
        for wx in range(int(tx + 35), int(tx + 390), 68):
            fd.rounded_rectangle((wx, ty + 52, wx + 46, ty + 82), radius=6, fill=(75, 230, 255, 220))
        for whx in (tx + 85, tx + 175, tx + 335, tx + 425):
            fd.ellipse((whx - 24, floor_y - 46, whx + 24, floor_y - 2), fill=(40, 45, 60, 255), outline=(255, 214, 58, 255), width=4)
        px_top = tx + 210
        fd.line([(tx + 175, ty + 35), (px_top + 25, 580), (px_top, 420)], fill=(255, 214, 58, 255), width=5)
        gd.ellipse((px_top/4 - 16, 420/4 - 16, px_top/4 + 16, 420/4 + 16), fill=cyan_glow)
        for spk in range(7):
            ang = global_t * 19.0 + spk * 0.9
            slen = 18 + (spk % 3) * 14
            fd.line([(px_top, 420), (px_top + math.cos(ang)*slen, 420 + math.sin(ang)*slen)], fill=(120, 245, 255, 240), width=3)

    elif scene_type == "jet_engine_turbine":
        cx, cy = W // 2, 600
        for fi in range(9):
            fy = 420 + fi * 44
            off = (global_t * 520 + fi * 65) % 260
            fd.line([(40 + off, fy), (135 + off, fy)], fill=(70, 225, 255, 130), width=3)
            fd.line([(W - 260 + off, fy), (W - 165 + off, fy)], fill=(255, 130, 55, 150), width=4)
        gd.ellipse(((cx - 190)//4, (cy - 190)//4, (cx + 190)//4, (cy + 190)//4), fill=(255, 120, 35, 155))
        fd.ellipse((cx - 210, cy - 210, cx + 210, cy + 210), fill=(16, 20, 32, 255), outline=(255, 214, 58, 255), width=6)
        fd.ellipse((cx - 176, cy - 176, cx + 176, cy + 176), fill=(32, 14, 18, 255), outline=(255, 95, 45, 220), width=3)
        n_blades = 16
        for bi in range(n_blades):
            ang = global_t * 6.5 + (2.0 * math.pi * bi / n_blades)
            x1, y1 = cx + math.cos(ang) * 44, cy + math.sin(ang) * 44
            x2, y2 = cx + math.cos(ang + 0.24) * 168, cy + math.sin(ang + 0.24) * 168
            fd.line([(x1, y1), (x2, y2)], fill=(255, 222, 95, 245), width=9)
        fd.ellipse((cx - 48, cy - 48, cx + 48, cy + 48), fill=(255, 214, 58, 255), outline=(255, 250, 220, 255), width=3)

    elif scene_type == "submarine_deep_sea":
        cx, cy = W // 2, 610 + math.sin(global_t * 2.2) * 14
        for ai in range(8):
            ang = ai * math.pi / 4
            pulse = 250 - ((global_t * 70) % 45)
            p0 = (cx + math.cos(ang) * (pulse + 45), cy + math.sin(ang) * (pulse * 0.72 + 35))
            p1 = (cx + math.cos(ang) * pulse, cy + math.sin(ang) * (pulse * 0.72))
            fd.line([p0, p1], fill=(60, 225, 255, 190), width=4)
        gd.ellipse(((cx - 220)//4, (cy - 90)//4, (cx + 220)//4, (cy + 90)//4), fill=cyan_glow)
        fd.rounded_rectangle((cx - 230, cy - 68, cx + 230, cy + 68), radius=68, fill=(18, 26, 44, 255), outline=(255, 214, 58, 255), width=5)
        fd.rounded_rectangle((cx - 55, cy - 122, cx + 45, cy - 64), radius=14, fill=(24, 34, 56, 255), outline=(255, 214, 58, 255), width=4)
        fd.line([(cx - 10, cy - 122), (cx - 10, cy - 156), (cx + 16, cy - 156)], fill=(255, 214, 58, 255), width=5)
        for wx in (-120, -40, 40, 120):
            fd.ellipse((cx + wx - 16, cy - 16, cx + wx + 16, cy + 16), fill=(70, 235, 255, 235), outline=(255, 245, 210, 255), width=2)

    elif scene_type == "high_voltage_grid":
        tx = W // 2
        for cy_arm, aw in ((390, 175), (510, 225), (640, 195)):
            for side in (-1, 1):
                ix, iy = tx + side * aw, cy_arm + 12
                gd.ellipse((ix/4 - 12, iy/4 - 12, ix/4 + 12, iy/4 + 12), fill=cyan_glow)
                pts = [(ix, iy)]
                for k in range(1, 7):
                    pts.append((ix + math.sin(global_t * 32 + k * 2.3 + cy_arm) * 26, iy + k * 14))
                fd.line(pts, fill=(90, 240, 255, 245), width=4)
        draw_stylized_character(gd, 180/4, floor_y/4, 0.25*1.05, y_glow, 1, "point_up", global_t, draw_face=False)
        draw_stylized_character(fd, 180, floor_y, 1.05, y_col, 1, "point_up", global_t, mouth_open, blink_y, "intense")

    elif scene_type == "mega_dam_hydro":
        for wi in range(5):
            wy = 440 + wi * 95 + math.sin(global_t * 4.0 + wi) * 8
            fd.line([(20, wy), (205, wy)], fill=(70, 225, 255, 190), width=4)
        tcx, tcy = 485, 760
        gd.ellipse(((tcx - 110)//4, (tcy - 110)//4, (tcx + 110)//4, (tcy + 110)//4), fill=y_glow)
        draw_gear(fd, tcx, tcy, 115, 86, 12, global_t * 3.2, (36, 42, 60, 255), (255, 214, 58, 255))
        fd.line([(325, 670), (tcx - 40, tcy - 20)], fill=(80, 235, 255, 235), width=14)

    elif scene_type == "airplane_wing_sky":
        cx, cy = W // 2, 595 + math.sin(global_t * 2.5) * 14
        if int(global_t * 3) % 2 == 0:
            bolt = [(cx - 80, 240), (cx - 25, 380), (cx - 65, 395), (cx - 5, 535)]
            gd.line([(p[0]/4, p[1]/4) for p in bolt], fill=cyan_glow, width=6)
            fd.line(bolt, fill=(140, 245, 255, 245), width=5)
        gd.ellipse(((cx - 210)//4, (cy - 70)//4, (cx + 210)//4, (cy + 70)//4), fill=y_glow)
        fd.polygon([(cx - 250, cy + 20), (cx + 220, cy + 20), (cx + 275, cy - 5), (cx + 210, cy - 32), (cx - 210, cy - 32), (cx - 255, cy - 95), (cx - 285, cy - 95)],
                   fill=(22, 28, 44, 255), outline=(255, 214, 58, 255), width=4)
        fd.polygon([(cx - 35, cy + 5), (cx + 75, cy + 5), (cx - 15, cy + 125), (cx - 75, cy + 125)],
                   fill=(32, 40, 62, 255), outline=(255, 214, 58, 255), width=4)

    elif scene_type == "blueprint_cutaway":
        gd.ellipse((240//4, 460//4, 480//4, 720//4), fill=y_glow)
        draw_gear(gd, 295, 560, 125, 95, 12, global_t * 1.8, (24, 30, 46, 255), (255, 214, 58, 255))
        draw_gear(gd, 478, 685, 88, 65, 9, -global_t * 2.4 + 0.3, (24, 30, 46, 255), (65, 225, 255, 255))

    elif scene_type == "rocket_launch_thrust":
        cx = W // 2
        ry = 520 + math.sin(global_t * 18.0) * 4
        gd.ellipse(((cx - 95)//4, (ry + 110)//4, (cx + 95)//4, (ry + 360)//4), fill=(255, 130, 35, 190))
        flame_h = 210 + math.sin(global_t * 26.0) * 35
        fd.polygon([(cx - 46, ry + 130), (cx + 46, ry + 130), (cx, ry + 130 + flame_h)], fill=(255, 145, 35, 225))
        fd.polygon([(cx - 24, ry + 130), (cx + 24, ry + 130), (cx, ry + 130 + flame_h * 0.65)], fill=(255, 240, 140, 245))
        fd.polygon([(cx, ry - 165), (cx + 52, ry - 60), (cx + 52, ry + 130), (cx - 52, ry + 130), (cx - 52, ry - 60)],
                   fill=(22, 28, 44, 255), outline=(255, 214, 58, 255), width=4)
        fd.polygon([(cx - 52, ry + 55), (cx - 95, ry + 145), (cx - 52, ry + 130)], fill=(255, 214, 58, 255))
        fd.polygon([(cx + 52, ry + 55), (cx + 95, ry + 145), (cx + 52, ry + 130)], fill=(255, 214, 58, 255))

    elif scene_type == "bridge_suspension_load":
        sag = math.sin(global_t * 3.0) * 14
        pts = [(x, 380 + (1.0 - ((x - W/2)/(W/2))**2) * (270 + sag)) for x in range(0, W + 20, 20)]
        gd.line([(p[0]/4, p[1]/4) for p in pts], fill=y_glow, width=4)
        fd.line(pts, fill=(255, 214, 58, 245), width=6)
        for px, py in pts[::3]:
            if py < 725:
                fd.line([(px, py), (px, 730)], fill=(70, 225, 255, 185), width=2)
        draw_stylized_character(fd, W//2, 728, 0.78, y_col, 1, "explain", global_t, mouth_open, blink_y, "intense")

    elif scene_type == "reactor_core_energy":
        cx, cy = W // 2, 595
        gd.ellipse(((cx - 175)//4, (cy - 175)//4, (cx + 175)//4, (cy + 175)//4), fill=cyan_glow)
        for ri, col_r in ((185, (255, 214, 58, 220)), (135, (65, 230, 255, 235)), (85, (255, 85, 95, 235))):
            fd.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), outline=col_r, width=5)
        for oi in range(6):
            ang = global_t * 3.8 + oi * math.pi / 3
            ox, oy = cx + math.cos(ang) * 135, cy + math.sin(ang) * 135
            fd.ellipse((ox - 12, oy - 12, ox + 12, oy + 12), fill=(255, 245, 175, 255))
        fd.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=(90, 245, 255, 255))

    elif scene_type == "tunnel_boring_shield":
        cx, cy = W // 2 + int(math.sin(global_t * 2.0) * 16), 615
        gd.ellipse(((cx - 180)//4, (cy - 180)//4, (cx + 180)//4, (cy + 180)//4), fill=y_glow)
        draw_gear(fd, cx, cy, 185, 148, 16, global_t * 2.2, (28, 34, 50, 255), (255, 214, 58, 255))
        draw_gear(fd, cx, cy, 105, 80, 10, -global_t * 3.4, (18, 24, 38, 255), (70, 230, 255, 255))
        for spk in range(8):
            ang = global_t * 14.0 + spk * 0.8
            fd.ellipse((cx + math.cos(ang)*175 - 5, cy + math.sin(ang)*175 - 5, cx + math.cos(ang)*175 + 5, cy + math.sin(ang)*175 + 5),
                       fill=(255, 225, 110, 235))

    elif scene_type == "hook_spotlight":
        beam_w = 180 + math.sin(global_t * 3.0) * 14
        fd.polygon([(W//2 - 60, 220), (W//2 + 60, 220), (W//2 + beam_w, floor_y + 20), (W//2 - beam_w, floor_y + 20)],
                   fill=(255, 210, 65, 26))
        gd.ellipse((W//8 - 34, 520//4, W//8 + 34, 860//4), fill=(255, 185, 25, 140))
        z_s = 1.42 + prog * 0.14
        draw_stylized_character(gd, W/8, (floor_y + 75)/4, 0.25*z_s, y_glow, 1, "point_up", global_t, draw_face=False)
        y_info = draw_stylized_character(fd, W//2 - 20, floor_y + 75, z_s, y_col, 1, "point_up", global_t, mouth_open, blink_y, "intense")
        tx, ty = y_info["hand1"][0] + 4, y_info["hand1"][1] - 28
        for ri in range(2):
            pr = 18 + ((global_t * 58 + ri * 40) % 80)
            pa = int(max(0, 230 - pr * 2.7))
            fd.ellipse((tx - pr, ty - pr, tx + pr, ty + pr), outline=(255, 215, 75, pa), width=3)

    elif scene_type == "street_rain_talk":
        for ri in range(36):
            rx = (ri * 47 + global_t * 140) % (W + 120) - 60
            ry = (ri * 79 + global_t * 620) % 740 + 200
            fd.line([(rx, ry), (rx - 9, ry + 26)], fill=(150, 185, 225, 85), width=2)
        draw_stylized_character(gd, 205/4, floor_y/4, 0.25*1.12, y_glow, 1, "explain", global_t, draw_face=False)
        draw_stylized_character(gd, 520/4, floor_y/4, 0.25*1.12, w_glow, -1, "think", global_t, draw_face=False)
        draw_stylized_character(fd, 205, floor_y, 1.12, y_col, 1, "explain", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 520, floor_y, 1.12, w_col, -1, "think", global_t, 0.0, blink_w, "curious")

    elif scene_type == "eye_contact_lock":
        cy = 560
        for side, ex in ((-1, 220), (1, 500)):
            ew, eh = 108, 56 if not blink_y else 6
            gd.ellipse(((ex - ew)//4, (cy - eh)//4, (ex + ew)//4, (cy + eh)//4), fill=(255, 195, 45, 155))
            fd.ellipse((ex - ew, cy - eh, ex + ew, cy + eh), fill=(250, 248, 238, 245), outline=(255, 205, 55, 255), width=4)
            if not blink_y:
                px = ex + math.cos(global_t * 2.2) * 20
                py = cy + math.sin(global_t * 2.2) * 10
                fd.ellipse((px - 34, py - 34, px + 34, py + 34), fill=(225, 145, 20, 255))
                fd.ellipse((px - 16, py - 16, px + 16, py + 16), fill=(12, 12, 18, 255))

    elif scene_type == "mask_reveal":
        gd.ellipse((240//4, 480//4, 480//4, 880//4), fill=(245, 45, 70, 95))
        draw_stylized_character(gd, 310/4, floor_y/4, 0.25*1.22, w_glow, 1, "hold_mask", global_t, draw_face=False)
        info = draw_stylized_character(fd, 310, floor_y, 1.22, (238, 242, 252, 255), 1, "hold_mask", global_t, mouth_open, blink_w, "intense")
        mx, my = info["hand1"][0] + 22 + math.sin(prog * math.pi) * 28, info["hand1"][1] - 12
        fd.ellipse((mx - 52, my - 52, mx + 52, my + 52), fill=(255, 218, 72, 245), outline=(255, 248, 190, 255), width=3)

    elif scene_type == "mind_spark_neural":
        draw_stylized_character(gd, 190/4, floor_y/4, 0.25*1.12, y_glow, 1, "offer", global_t, draw_face=False)
        draw_stylized_character(gd, 525/4, floor_y/4, 0.25*1.12, cyan_glow, -1, "think", global_t, draw_face=False)
        draw_stylized_character(fd, 190, floor_y, 1.12, y_col, 1, "offer", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 525, floor_y, 1.12, w_col, -1, "think", global_t, 0.0, blink_w, "curious")

    elif scene_type == "chess_mastermind":
        draw_stylized_character(fd, 165, floor_y - 30, 1.05, y_col, 1, "think", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 555, floor_y - 30, 1.05, w_col, -1, "think", global_t, 0.0, blink_w, "curious")
        ky = 900 - math.sin(global_t * 2.6) * 16
        draw_glowing_chess_king(fd, W // 2, ky, s=1.35, col=(255, 216, 62, 255))

    elif scene_type == "puppet_strings":
        info = draw_stylized_character(fd, W//2, floor_y, 1.16, w_col, 1, "puppet", global_t, mouth_open * 0.4, blink_w, "sad")
        fd.line([(W//2 - 125, 335), info["hand2"]], fill=(255, 95, 105, 195), width=3)
        fd.line([(W//2 + 125, 335), info["hand1"]], fill=(255, 95, 105, 195), width=3)

    elif scene_type == "clock_tension":
        cx, cy = W // 2, 575
        sec_ang = math.radians(global_t * 54.0 - 90)
        min_ang = math.radians(global_t * 9.0 - 90)
        fd.line([(cx, cy), (cx + math.cos(min_ang) * 145, cy + math.sin(min_ang) * 145)], fill=(255, 214, 58, 220), width=7)
        fd.line([(cx, cy), (cx + math.cos(sec_ang) * 205, cy + math.sin(sec_ang) * 205)], fill=(255, 55, 75, 245), width=4)
        fd.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(255, 225, 120, 255))
        draw_stylized_character(gd, 200/4, floor_y/4, 0.25*1.08, y_glow, 1, "explain", global_t, draw_face=False)
        draw_stylized_character(fd, 200, floor_y, 1.08, y_col, 1, "explain", global_t, mouth_open, blink_y, "intense")

    else:
        gd.ellipse((270//4, 410//4, 450//4, 620//4), fill=(255, 185, 35, 145))
        z_s = 1.18 + prog * 0.12
        draw_stylized_character(gd, W/8, floor_y/4, 0.25*z_s, y_glow, 1, "explain", global_t, draw_face=False)
        fd.ellipse((280, floor_y - 10, 440, floor_y + 14), fill=(255, 205, 45, 58))
        draw_stylized_character(fd, W//2, floor_y, z_s, y_col, 1, "explain", global_t, mouth_open, blink_y, "smile")

    glow_low = glow_low.filter(ImageFilter.GaussianBlur(radius=10))
    glow_hi = glow_low.resize((W, H), Image.BILINEAR)
    comp = Image.alpha_composite(bg_img, glow_hi)
    comp = Image.alpha_composite(comp, fg)

    if impact and local_t < 0.22:
        k = 1.0 - (local_t / 0.22)
        flash = Image.new("RGBA", (W, H), (255, 235, 170, int(k * 75)))
        comp = Image.alpha_composite(comp, flash)

    if local_t < 0.16:
        a = int((1.0 - local_t / 0.16) * 220)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (0, 0, 0, a)))
    elif (scene_dur - local_t) < 0.14:
        a = int((1.0 - max(0.0, scene_dur - local_t) / 0.14) * 220)
        comp = Image.alpha_composite(comp, Image.new("RGBA", (W, H), (0, 0, 0, a)))

    return comp

def build_karaoke_subtitles(scenes, timings):
    blocks = []
    for sc, (t0, t1, dur) in zip(scenes, timings):
        txt = str(sc.get("subtitle_hinglish") or "").strip().replace("\n", " ")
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

def draw_karaoke_subtitle(img, wlist, bs, be, gt, tbt_mode=False):
    if not wlist:
        return
    u = min(0.999, max(0.0, (gt - bs) / max(0.05, be - bs)))
    active_i = int(u * len(wlist))

    d = ImageDraw.Draw(img)
    f_norm = get_font(42 if tbt_mode else 44)
    f_pop = get_font(48 if tbt_mode else 50)
    disp_words = [w if tbt_mode else w.upper() for w in wlist]

    widths, heights = [], []
    sp = 15
    for idx, w in enumerate(disp_words):
        f = f_pop if idx == active_i else f_norm
        bb = d.textbbox((0, 0), w, font=f)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
    total_w = sum(widths) + sp * (len(disp_words) - 1)
    max_h = max(heights) if heights else 44

    x0 = (W - total_w) // 2
    y_center = (H // 2) if tbt_mode else 1062

    pad_x, pad_y = 26, 14
    d.rounded_rectangle(
        (x0 - pad_x, y_center - max_h // 2 - pad_y, x0 + total_w + pad_x, y_center + max_h // 2 + pad_y),
        radius=22, fill=(8, 10, 16, 175), outline=(255, 214, 58, 95), width=2
    )

    cx = x0
    for idx, w in enumerate(disp_words):
        is_act = (idx == active_i)
        f = f_pop if is_act else f_norm
        wy = y_center - heights[idx] // 2 - (4 if is_act else 0)
        for ox, oy in ((-2,0),(2,0),(0,-2),(0,2)):
            d.text((cx + ox, wy + oy), w, font=f, fill=(0, 0, 0, 240))
        col = (255, 218, 60, 255) if is_act else (245, 248, 255, 255)
        d.text((cx, wy), w, font=f, fill=col)
        cx += widths[idx] + sp

def draw_progress_bar(img, progress):
    d = ImageDraw.Draw(img)
    d.rectangle((0, H - 10, W, H), fill=(25, 28, 38, 180))
    bw = int(W * min(1.0, max(0.0, progress)))
    d.rectangle((0, H - 10, bw, H), fill=(255, 208, 52, 245))

def render_animated_short(script_obj, visual_style, voice_style, watermark):
    scenes = script_obj["scenes"][:15]
    scene_auds, impact_flags = [], []
    log(f"=== STEP 2: SYNTHESIZING DEEP STUDIO HINDI VOICE + BGM ({len(scenes)} scenes) ===")
    for i, sc in enumerate(scenes, 1):
        aud_p = os.path.join(WORK_DIR, f"voice_{i}.wav")
        final_aud = synth_voice_scene(sc.get("narration_hindi", ""), voice_style, aud_p, scene_idx=i)
        scene_auds.append(final_aud)
        impact_flags.append(bool(sc.get("impact_sfx", i in (1, 5, 9, len(scenes)))))

    mix_wav = os.path.join(WORK_DIR, "master_audio.wav")
    timings, total_dur, lip_env = build_cinematic_audio(scene_auds, impact_flags, mix_wav)
    subs = build_karaoke_subtitles(scenes, timings)
    log(f"Master Audio + BGM ready: {total_dur:.1f}s ({len(lip_env)} frames)")

    tbt_mode = (visual_style == "stickman_tbt_cinema")
    title_layer = make_glow_title_layer(script_obj.get("top_title", ""), tbt_mode=tbt_mode)
    tbt_mask = make_tbt_frame_mask() if tbt_mode else None

    wm_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if watermark.strip():
        wf = get_font(26, serif=tbt_mode)
        wd = ImageDraw.Draw(wm_layer)
        wtxt = watermark.strip()
        wbb = wd.textbbox((0, 0), wtxt, font=wf)
        wd.text(((W - (wbb[2] - wbb[0])) // 2, 1085 if tbt_mode else 1175), wtxt, font=wf, fill=(175, 182, 200, 175))

    scene_types, badges = [], []
    for idx, sc in enumerate(scenes):
        st = str(sc.get("scene_type", "")).strip().lower()
        if st not in ALL_SCENE_TYPES:
            st = ENG_SCENE_TYPES[idx % len(ENG_SCENE_TYPES)]
        if st in scene_types:
            for cand in ENG_SCENE_TYPES + PSYCH_SCENE_TYPES:
                if cand not in scene_types:
                    st = cand
                    break
        scene_types.append(st)
        badges.append(str(sc.get("badge_text", "")).strip())

    log(f"=== STEP 3: RENDERING 24FPS CINEMATIC ANIMATION ({visual_style}) ===")
    log(f"Scenes: {' -> '.join(scene_types)}")

    bg_cache = {st: make_scene_backdrop(st) for st in set(scene_types)}
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", script_obj.get("topic_slug", "ai_anim")).strip("_")[:32] or "ai_anim"
    out_mp4 = os.path.join(OUT_DIR, f"{slug}.mp4")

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
        st = scene_types[s_idx]
        lt = max(0.0, gt - t0)

        frame = render_scene_frame(bg_cache[st], st, lt, sdur, lip_env[fidx], gt, impact=impact_flags[s_idx], tbt_mode=tbt_mode)
        if tbt_mask is not None:
            frame = Image.alpha_composite(frame, tbt_mask)
        frame = Image.alpha_composite(frame, title_layer)
        draw_neon_badge(frame, badges[s_idx], lt, tbt_mode=tbt_mode)
        frame = Image.alpha_composite(frame, wm_layer)

        while sub_ptr < len(subs) and gt >= subs[sub_ptr][1]:
            sub_ptr += 1
        if sub_ptr < len(subs) and subs[sub_ptr][0] <= gt < subs[sub_ptr][1]:
            bs, be, wlist = subs[sub_ptr]
            draw_karaoke_subtitle(frame, wlist, bs, be, gt, tbt_mode=tbt_mode)

        draw_progress_bar(frame, gt / max(0.1, total_dur))
        proc.stdin.write(frame.convert("RGB").tobytes())
        if fidx > 0 and fidx % (FPS * 10) == 0:
            log(f"  -> Animated {gt:.0f}s / {total_dur:.0f}s ({time.time() - t_start:.1f}s elapsed)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg animation encode failed (exit {rc})")

    log(f"=== FINAL CINEMATIC REEL READY: {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.1f} MB, {total_dur:.1f}s) ===")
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
        ("tmpfiles", "https://tmpfiles.org/api/v1/upload", {}, "file"),
        ("litterbox", "https://litterbox.catbox.moe/resources/internals/api.php", {"reqtype": "fileupload", "time": "1h"}, "fileToUpload"),
    ]
    for name, url, data, field in hosts:
        try:
            with open(mp4_path, "rb") as fh:
                r = requests.post(url, data=data, files={field: (os.path.basename(mp4_path), fh, "video/mp4")}, timeout=180)
            if name == "tmpfiles" and r.status_code == 200:
                raw_u = r.json().get("data", {}).get("url", "")
                if raw_u:
                    return raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
            if name == "litterbox" and r.status_code == 200 and r.text.strip().startswith("https://"):
                return r.text.strip()
        except Exception as e:
            log(f"  -> Temp host ({name}) note: {e}")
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
    if cr.status_code == 200 and "id" in cr.json() and cr.json().get("uri"):
        cid = cr.json()["id"]
        log(f"  -> Instagram resumable container ({cid}). Uploading {fsize/(1024*1024):.1f} MB directly to Meta...")
        with open(mp4_path, "rb") as fh:
            ur = requests.post(
                cr.json()["uri"],
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(fsize), "Content-Type": "application/octet-stream"},
                data=fh,
                timeout=180,
            )
        if ur.status_code != 200:
            log(f"  -> Direct Meta binary upload note ({ur.status_code}): {ur.text[:220]}")
            cid = None
        else:
            log("  -> Direct Meta upload complete! Processing Reel...")

    if not cid:
        pub_url = host_temp_public_mp4(mp4_path)
        if not pub_url:
            log("  -> INSTAGRAM ERROR: Temp hosting failed.")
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
    for _ in range(50):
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
    visual_style = (os.environ.get("VISUAL_STYLE", "") or "stickman_glow_animation").strip().lower()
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
    out_mp4 = render_animated_short(script_obj, visual_style, voice_style, watermark)
    handle_auto_upload(out_mp4, script_obj, upload_mode, upload_time_mode)

    slug = str(script_obj.get("topic_slug", "")).strip()
    if slug and slug not in hist["topics"]:
        hist["topics"].append(slug)
        save_history(hist)
        log(f"Saved '{slug}' to {HISTORY_FILE} (never repeats!).")

    log("=== 100% CINEMATIC AI ANIMATED AUTO-PILOT COMPLETE! ===")

if __name__ == "__main__":
    main()
