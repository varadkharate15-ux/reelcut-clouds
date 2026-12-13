import os, sys, re, json, math, time, random, datetime, wave, array, base64, asyncio, subprocess, io, urllib.request, urllib.error, urllib.parse
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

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

CAMERA_MOVES = ("zoom_in", "pan_right", "zoom_out", "pan_left", "tilt_up")

NICHE_PROFILES = {
    "viral_engineering_hindi": {
        "label": "Mega-Engineering & Impossible Machine Mysteries (Hindi)",
        "prompt_focus": "Mind-blowing real-world mega-engineering paradoxes in Trains & Indian Railways (25,000V OHE, wheels, couplings, brakes, tunnels), Airplanes & Helicopters (jet engines at 2,000°C, cabin pressure, wings, landing gear), Giant Ships & Submarines (deep-sea pressure, propellers, ballast), High-Voltage Transformers & Power Grids (4,00,000V live lines, substations), and Mega Dams.",
        "tags": "#shorts #engineering #science #hindifacts #technology #reels",
        "tone": "enthusiastic, curious friend revealing mind-blowing real engineering secrets in crisp conversational Hindi",
        "fallback_queries": [
            "hydroelectric dam spillway water",
            "electric locomotive train pantograph",
            "jet engine aircraft turbine blades",
            "high voltage electricity transmission tower",
            "cargo container ship ocean",
            "submarine naval shipyard",
            "industrial turbine generator power plant",
            "suspension bridge steel cables",
        ],
    },
    "dark_psychology_hindi": {
        "label": "Dark Psychology & Mind Tricks (Hindi)",
        "prompt_focus": "Jaw-dropping Hindi dark psychology tricks: spotting fake friends, reading body language, triangle gaze, silent dominance, manipulation defense, or making someone miss you.",
        "tags": "#shorts #psychology #darkpsychology #mindfacts #reels",
        "tone": "cinematic, suspenseful, sharp conversational Hindi",
        "fallback_queries": [
            "chess pieces dark dramatic",
            "city street night rain neon",
            "person silhouette window shadow",
            "clock antique dark moody",
        ],
    },
    "human_mind_facts_hindi": {
        "label": "Relatable Human Brain & Daily Psychology (Hindi)",
        "prompt_focus": "Addictive everyday brain mysteries: why we laugh in serious moments, why 3 AM thoughts hit harder, deja vu secrets, or why people mirror body language.",
        "tags": "#shorts #mindfacts #psychologyfacts #hindifacts #viral",
        "tone": "curious, relatable, crystal-clear conversational Hindi",
        "fallback_queries": [
            "human brain neurons science",
            "night city lights reflection",
            "person thinking coffee window",
        ],
    },
    "scary_mysteries_hindi": {
        "label": "Creepy Science & Unsolved Mysteries (Hindi)",
        "prompt_focus": "Chilling real scientific experiments, eerie engineering glitches, deep-sea mysteries, or dark true mysteries.",
        "tags": "#shorts #mystery #science #hindifacts #viral",
        "tone": "goosebumps-inducing, intense thriller storytelling",
        "fallback_queries": [
            "deep ocean underwater dark",
            "abandoned industrial factory dark",
            "storm lightning dark sky",
        ],
    },
}

_CACHED_TEXT_MODELS = None
_CACHED_TTS_MODELS = None
_CACHED_VEO_MODELS = None
_CACHED_IMAGE_MODELS = None
_CACHED_IMAGEN_MODELS = None
_GEMINI_TTS_DEAD = False
_VEO_DEAD = False
_VEO_CLIPS_GENERATED = 0
_GEMINI_IMG_FAILS = 0
_YT_ACCESS_TOKEN = None
_FONT_CACHE = {}
_USED_MEDIA_URLS = set()

WIKI_HEADERS = {
    "User-Agent": "MachineCodeDocumentaryBot/1.0 (https://github.com/varadkharate15-ux/reelcut-clouds; bot@machinecode.hq) python-requests/2.31",
    "Accept": "application/json",
}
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

def sanitize_hinglish_subtitle(text):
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

# ================= STEP 1: GOOGLE AI MODEL DISCOVERY (TEXT + TTS + VEO + IMAGE) =================

def discover_gemini_models(api_key):
    global _CACHED_TEXT_MODELS, _CACHED_TTS_MODELS, _CACHED_VEO_MODELS, _CACHED_IMAGE_MODELS, _CACHED_IMAGEN_MODELS
    if _CACHED_TEXT_MODELS is not None:
        return _CACHED_TEXT_MODELS

    preferred = [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.8-flash",
        "gemini-3.0-flash-lite",
        "gemini-3.0-flash",
    ]
    lite_found, normal_found, tts_found, veo_fast, veo_std, img_found, imagen_found = [], [], [], [], [], [], []
    try:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            nl = name.lower()
            if "veo" in nl and "predictLongRunning" in methods:
                (veo_fast if "fast" in nl else veo_std).append(name)
                continue
            if "imagen" in nl and "predict" in methods:
                imagen_found.append(name)
                continue
            if "generateContent" not in methods:
                continue
            if "image" in nl:
                img_found.append(name)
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
        veo_fast.sort(reverse=True)
        veo_std.sort(reverse=True)
        img_found.sort(reverse=True)
        imagen_found.sort(reverse=True)
    except Exception as e:
        log(f"Model discovery note: {e}")

    ordered = []
    for m in preferred + lite_found + normal_found:
        if m not in ordered:
            ordered.append(m)
    _CACHED_TEXT_MODELS = ordered[:8]
    _CACHED_TTS_MODELS = tts_found[:3]
    _CACHED_VEO_MODELS = (veo_fast + veo_std)[:4]
    _CACHED_IMAGE_MODELS = img_found[:4]
    _CACHED_IMAGEN_MODELS = imagen_found[:3]

    log(f"Gemini Script Models: {_CACHED_TEXT_MODELS}")
    if _CACHED_TTS_MODELS:
        log(f"Gemini TTS Models: {_CACHED_TTS_MODELS}")
    if _CACHED_VEO_MODELS:
        log(f"Google AI Veo Models: {_CACHED_VEO_MODELS}")
    if _CACHED_IMAGE_MODELS or _CACHED_IMAGEN_MODELS:
        log(f"Google AI Image Models: {_CACHED_IMAGE_MODELS + _CACHED_IMAGEN_MODELS}")
    return _CACHED_TEXT_MODELS

def generate_viral_script(niche_key, custom_topic, past_topics, target_sec=120):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing! GitHub Secrets madhe GEMINI_API_KEY add kara.")

    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["viral_engineering_hindi"])
    avoid_list = ", ".join(past_topics[-25:]) if past_topics else "None"
    is_eng = (niche_key == "viral_engineering_hindi")

    num_scenes = max(8, min(11, int(round(target_sec / 12.0))))
    total_words_min = int(target_sec * 2.35)
    total_words_max = int(target_sec * 2.60)
    words_per_scene = max(22, int(round((total_words_min + total_words_max) / (2.0 * num_scenes))))

    if is_eng:
        topic_rule = f'Use this exact engineering topic: "{custom_topic}"' if custom_topic else (
            f"Invent 1 FRESH, real-world 'Kya Sach Mein?!' mega-engineering paradox in: {prof['prompt_focus']}. "
            "Focus on an extreme real condition (e.g., 25,000V wire, 2,000°C jet turbine, 500-ton airplane landing, "
            "deep-sea submarine pressure, 5,000-ton freight train coupling, or mega dam gates) where common sense says "
            "it should melt, explode, sink, or snap—yet real engineering saves it!"
        )
        arch_rules = f"""STRICT 2-MINUTE ({target_sec} SECONDS) 8-BEAT VIRAL ENGINEERING STORYTELLING RULES:
1. Write EXACTLY {num_scenes} fast, gripping scenes so the total spoken narration is **{total_words_min} to {total_words_max} Hindi words** (~{words_per_scene} spoken words per scene = ~2 minutes runtime!).
2. Scene 1 (BEAT 1 - Extreme Paradox Hook): Start immediately with `"सोचो यार..."` or `"क्या आपने कभी गौर किया है यार..."` + concrete extreme numbers + `"सीधा साइंस तो यही कहेगा कि..."` + impossible question.
3. Scene 2 (BEAT 2 - Myth Buster & Failure Chain): Destroy the obvious wrong guess (`"बहुत से लोग सोचते हैं कि... पर यकीन मानो..."` with exact disaster in seconds/minutes).
4. Scenes 3-4 (BEAT 3 & 4 - Real Villain + Secret Weapon): Name the real physics danger (`"यहां का असली विलेन है..."`) and dramatically reveal the 100% authentic real-world engineering system/part!
5. Scenes 5-7 (BEAT 5 - Desi Everyday Analogy + Step-by-Step Mechanism): Explain how it works using a relatable Indian everyday object (`"यह सिस्टम आखिर काम कैसे करता है जानते हो? ठीक जैसे..."` -> `"ठीक इसी तरह..."`).
6. Scene 8 (BEAT 6 - Secondary "Maut Ka Twist"): Drop a deadlier what-if edge case (`"लेकिन यहीं पर छुपा है सबसे खतरनाक मौत का ट्विस्ट... मान लो अगर..."`).
7. Scene 9 (BEAT 7 - Backup Failsafe): Reveal the real secondary safety mechanism with crisp numbers (`"1 मिलीसेकंड में"`, `"बिना बिजली के अपने वजन से"`).
8. Scene 10 (BEAT 8 - Payoff & CTA): Tie both engineering marvels together in 1 punchy line + `"ऐसी ही रोमांचक इंजीनियरिंग जानने के लिए सब्सक्राइब ज़रूर करें!"`.
9. CRITICAL SUBTITLE RULE: Write "subtitle_hinglish" strictly in **ASCII English/Roman letters ONLY** (A-Z, 0-9, spaces, basic punctuation) — NEVER put ANY Devanagari Hindi characters or emojis inside "subtitle_hinglish"!"""
        visual_rules = """REAL DOCUMENTARY PHOTO & VIDEO SHOT RULES:
For EVERY scene, provide TWO distinct real-world visual prompts ("shot_1_prompt", "shot_2_prompt") AND TWO clean Wikipedia/Wikimedia/Pexels English search queries ("stock_query_1", "stock_query_2"):
- "stock_query_1" and "stock_query_2" MUST be crisp 2-3 word real encyclopedic engineering nouns that have real DSLR photographs on Wikipedia/Wikimedia/Pexels (e.g., "Tainter radial gate", "Hoover Dam spillway", "Indian electric locomotive", "Railway pantograph wire", "Turbofan jet engine", "High voltage insulator", "Nuclear submarine hull", "Hydroelectric turbine rotor"). Use DIFFERENT queries across all scenes so every shot shows a fresh real photograph!
- "shot_1_prompt" and "shot_2_prompt": vivid vertical 9:16 real 35mm documentary photography descriptions (real steel, water, sparks, engineer in yellow hard hat, macro component close-up, NO text, NO cartoon)."""
        example_json = """{
  "topic_slug": "Train 25000V Wire Rain Mystery",
  "yt_title": "तेज़ बारिश में 25,000V तार से Train में करंट क्यों नहीं फैलता? ⚡ #shorts",
  "ig_caption": "सीधा साइंस तो यही कहेगा कि बारिश में पूरी Train को करंट लग जाना चाहिए! पर इंजीनियरों ने क्या कमाल किया है? 👇",
  "hashtags": "#shorts #engineering #indianrailways #science #hindifacts",
  "scenes": [
    {
      "narration_hindi": "सोचो यार, मूसलाधार बारिश हो रही है और एक लोहे की ट्रेन के ठीक ऊपर 25,000 वोल्ट का खुला तार छू रहा है। सीधा साइंस तो यही कहेगा कि पानी से करंट फैल जाएगा, पर यात्रियों को झटका लगता क्यों नहीं?",
      "subtitle_hinglish": "Socho yaar, tez baarish me 25,000V taar se Train me current kyun nahi failta?",
      "shot_1_prompt": "Vertical 9:16 real documentary photograph of a wet blue Indian Railways electric locomotive roof in heavy rain, metallic pantograph touching overhead copper wire, realistic 35mm DSLR footage, no text",
      "shot_2_prompt": "Vertical 9:16 macro documentary close-up photograph of ceramic ribbed high voltage insulator on train roof with rain droplets, sharp 35mm photography, no text",
      "stock_query_1": "WAP-7 electric locomotive",
      "stock_query_2": "railway pantograph insulator",
      "impact_sfx": true
    }
  ]
}"""
    else:
        topic_rule = f'Use this exact topic: "{custom_topic}"' if custom_topic else f"Invent 1 FRESH, ultra-viral, curiosity-packed topic in this niche: {prof['prompt_focus']}"
        arch_rules = f"""STRICT 2-MINUTE ({target_sec} SECONDS) VIRAL STORYBOARD RULES:
1. Write EXACTLY {num_scenes} fast, gripping scenes totaling **{total_words_min} to {total_words_max} Hindi words**.
2. Scene 1: MASSIVE PATTERN-INTERRUPT HOOK.
3. Middle Scenes: Deep real-life examples in natural spoken Hindi.
4. Final Scene: Jaw-dropping twist + subscribe CTA.
5. Write "subtitle_hinglish" strictly in ASCII English/Roman letters ONLY (zero Devanagari, zero emojis)."""
        visual_rules = """For EVERY scene, provide "shot_1_prompt", "shot_2_prompt" (realistic 9:16 cinematic film stills, no text) plus crisp 2-3 word "stock_query_1", "stock_query_2"."""
        example_json = """{
  "topic_slug": "Spot Fake Friends In 5 Seconds",
  "yt_title": "Nakli dost ko 5 second me aise pehchano 😱 #shorts",
  "ig_caption": "99% log is ek chhoti si aadat ko ignore kar dete hain! 👇",
  "hashtags": "#shorts #psychology #darkpsychology #mindfacts #reels",
  "scenes": [
    {
      "narration_hindi": "अगर कोई तुम्हारे सामने हमेशा मीठा बनता है, तो उसका असली चेहरा पाँच सेकंड में कैसे पकड़ना है आज ध्यान से समझो।",
      "subtitle_hinglish": "Agar koi samne hamesha meetha banta hai toh asli chehra 5 second me dekho",
      "shot_1_prompt": "Vertical 9:16 cinematic moody documentary photo of a young man in a dimly lit cafe observing someone across the table, realistic 35mm photography, no text",
      "shot_2_prompt": "Vertical 9:16 realistic close-up photo of dramatic eye contact under warm cafe lighting, 35mm lens, no text",
      "stock_query_1": "night cafe moody",
      "stock_query_2": "chess strategy dark",
      "impact_sfx": true
    }
  ]
}"""

    prompt = f"""You are India's #1 faceless documentary Shorts & Reels director (2M+ views per reel, 98% retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{topic_rule}
NEVER repeat these past topics: [{avoid_list}].

{arch_rules}

{visual_rules}

Also return:
- "topic_slug": Short unique English topic name (3-6 words).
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
                        log(f"=== STEP 1: DOCUMENTARY STORYBOARD ({model_name}) -> {obj.get('topic_slug')} ({len(obj['scenes'])} scenes, ~{w_cnt} words) ===")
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
            log(f"  -> CUSTOM BGM LOADED: '{custom_bgm_path}' ({len(raw_bgm)/sr:.1f}s) with smooth voice auto-ducking!")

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
        log("  -> Using subtle Documentary Suspense Underscore (upload 'bgm.mp3' in repo for custom music!).")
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

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_pcm.tobytes())

    return timings, total_dur, lip_env

# ================= STEP 3: GUARANTEED REAL PHOTO & VIDEO DOCUMENTARY ENGINE =================

def prepare_vertical_canvas(img_rgb, target_w=900, target_h=1600):
    img = img_rgb.convert("RGB")
    img = ImageOps.fit(img, (target_w, target_h), method=Image.LANCZOS, centering=(0.5, 0.5))
    img = ImageEnhance.Contrast(img).enhance(1.06)
    img = ImageEnhance.Color(img).enhance(1.05)
    return img

def try_google_ai_veo_video(prompt_en, out_mp4, api_key):
    global _VEO_DEAD, _VEO_CLIPS_GENERATED
    if _VEO_DEAD or not api_key or not _CACHED_VEO_MODELS:
        return None
    try:
        max_clips = int(os.environ.get("MAX_VEO_CLIPS", "12") or "12")
    except Exception:
        max_clips = 12
    if _VEO_CLIPS_GENERATED >= max_clips:
        return None

    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    for m in _CACHED_VEO_MODELS:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:predictLongRunning"
            body = {"instances": [{"prompt": prompt_en}], "parameters": {"aspectRatio": "9:16"}}
            r = requests.post(url, headers=headers, json=body, timeout=45)
            if r.status_code in (401, 402, 403, 429):
                log(f"  -> Google AI Veo ({m}) HTTP {r.status_code} -> Switching to Real Documentary Footage & Photos!")
                _VEO_DEAD = True
                return None
            if r.status_code != 200:
                log(f"  -> Google AI Veo ({m}) HTTP {r.status_code}: {(r.text or '')[:120]}")
                continue
            op_name = r.json().get("name", "")
            if not op_name:
                continue
            log(f"  -> Google AI Veo ({m}) rendering real moving clip...")
            op_url = f"https://generativelanguage.googleapis.com/v1beta/{op_name}"
            for _ in range(36):
                time.sleep(8)
                pr = requests.get(op_url, headers={"x-goog-api-key": api_key}, timeout=30)
                if pr.status_code != 200:
                    continue
                pj = pr.json()
                if not pj.get("done"):
                    continue
                if pj.get("error"):
                    break
                resp = pj.get("response") or {}
                vid_uri = None
                samples = (resp.get("generateVideoResponse") or {}).get("generatedSamples") or []
                if samples and isinstance(samples[0], dict):
                    vid_uri = (samples[0].get("video") or {}).get("uri")
                if not vid_uri:
                    vids = resp.get("videos") or []
                    if vids and isinstance(vids[0], dict):
                        vid_uri = vids[0].get("uri")
                        if not vid_uri and vids[0].get("bytesBase64Encoded"):
                            open(out_mp4, "wb").write(base64.b64decode(vids[0]["bytesBase64Encoded"]))
                            if os.path.getsize(out_mp4) > 50000:
                                _VEO_CLIPS_GENERATED += 1
                                return out_mp4, f"google_veo:{m}"
                if vid_uri:
                    dl = requests.get(vid_uri, headers={"x-goog-api-key": api_key}, allow_redirects=True, timeout=120)
                    if dl.status_code == 200 and len(dl.content) > 50000:
                        open(out_mp4, "wb").write(dl.content)
                        _VEO_CLIPS_GENERATED += 1
                        return out_mp4, f"google_veo:{m}"
                break
        except Exception as e:
            log(f"  -> Google AI Veo note: {str(e)[:90]}")
    return None

def try_pexels_video_clip(query, out_mp4):
    pkey = os.environ.get("PEXELS_API_KEY", "").strip()
    if not pkey or not query:
        return None
    try:
        for orient in ("portrait", None):
            params = {"query": query, "per_page": 8}
            if orient:
                params["orientation"] = orient
            r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": pkey}, params=params, timeout=25)
            vids = r.json().get("videos", []) if r.status_code == 200 else []
            for v in vids:
                for vf in sorted(v.get("video_files", []), key=lambda x: abs((x.get("width") or 0) - 720)):
                    lk = vf.get("link", "")
                    if lk and lk not in _USED_MEDIA_URLS and vf.get("file_type") == "video/mp4":
                        vr = requests.get(lk, timeout=60)
                        if vr.status_code == 200 and len(vr.content) > 50000:
                            open(out_mp4, "wb").write(vr.content)
                            _USED_MEDIA_URLS.add(lk)
                            return out_mp4
    except Exception as e:
        log(f"  -> Pexels video note: {str(e)[:90]}")
    return None

def try_pixabay_video_clip(query, out_mp4):
    pkey = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not pkey or not query:
        return None
    try:
        r = requests.get(
            "https://pixabay.com/api/videos/",
            params={"key": pkey, "q": query[:90], "per_page": 8},
            timeout=25,
        )
        if r.status_code != 200:
            return None
        for hit in r.json().get("hits", []):
            vids = hit.get("videos") or {}
            cand = (vids.get("medium") or vids.get("small") or vids.get("large") or {}).get("url")
            if cand and cand not in _USED_MEDIA_URLS:
                vr = requests.get(cand, timeout=60)
                if vr.status_code == 200 and len(vr.content) > 50000:
                    open(out_mp4, "wb").write(vr.content)
                    _USED_MEDIA_URLS.add(cand)
                    return out_mp4
    except Exception as e:
        log(f"  -> Pixabay video note: {str(e)[:90]}")
    return None

def try_gemini_photorealistic_image(prompt_en, api_key):
    global _GEMINI_IMG_FAILS
    if _GEMINI_IMG_FAILS >= 3 or not api_key:
        return None

    for m in (_CACHED_IMAGE_MODELS or []):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            payload = json.dumps({
                "contents": [{"parts": [{"text": f"Generate a vertical 9:16 photorealistic documentary photograph: {prompt_en}"}]}],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
                idata = part.get("inlineData") or part.get("inline_data")
                if idata and idata.get("data") and "image" in str(idata.get("mimeType") or idata.get("mime_type") or "image"):
                    im = Image.open(io.BytesIO(base64.b64decode(idata["data"])))
                    im.load()
                    if im.width >= 256 and im.height >= 256:
                        _GEMINI_IMG_FAILS = 0
                        return prepare_vertical_canvas(im), f"gemini_image:{m}"
        except urllib.error.HTTPError as e:
            log(f"  -> Gemini Image ({m}) HTTP {e.code}")
        except Exception as e:
            log(f"  -> Gemini Image ({m}) note: {str(e)[:80]}")

    for m in (_CACHED_IMAGEN_MODELS or []):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:predict?key={api_key}"
            payload = json.dumps({
                "instances": [{"prompt": prompt_en}],
                "parameters": {"sampleCount": 1, "aspectRatio": "9:16"},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            preds = data.get("predictions", [])
            if preds and preds[0].get("bytesBase64Encoded"):
                im = Image.open(io.BytesIO(base64.b64decode(preds[0]["bytesBase64Encoded"])))
                im.load()
                if im.width >= 256 and im.height >= 256:
                    _GEMINI_IMG_FAILS = 0
                    return prepare_vertical_canvas(im), f"imagen:{m}"
        except urllib.error.HTTPError as e:
            log(f"  -> Imagen ({m}) HTTP {e.code}")
        except Exception as e:
            log(f"  -> Imagen ({m}) note: {str(e)[:80]}")

    _GEMINI_IMG_FAILS += 1
    return None

def try_wikipedia_real_photo(query):
    if not query:
        return None
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            headers=WIKI_HEADERS,
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": 10,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 1080,
            },
            timeout=25,
        )
        if r.status_code != 200:
            log(f"  -> Wikipedia API HTTP {r.status_code}")
            return None
        pages = list((r.json().get("query", {}).get("pages", {}) or {}).values())
        pages.sort(key=lambda x: x.get("index", 99))
        for pg in pages:
            src = (pg.get("thumbnail") or {}).get("source")
            if not src or src in _USED_MEDIA_URLS:
                continue
            low = src.lower()
            if any(bad in low for bad in (".svg", "logo", "flag_of", "map", "diagram", "icon", "coat_of_arms")):
                continue
            ir = requests.get(src, headers=WIKI_HEADERS, timeout=25)
            if ir.status_code == 200 and len(ir.content) > 15000:
                im = Image.open(io.BytesIO(ir.content))
                im.load()
                if im.width >= 360 and im.height >= 260:
                    _USED_MEDIA_URLS.add(src)
                    return prepare_vertical_canvas(im), "wikipedia_real_photo"
    except Exception as e:
        log(f"  -> Wikipedia photo note: {str(e)[:90]}")
    return None

def try_wikimedia_real_photo(query):
    if not query:
        return None
    try:
        r = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            headers=WIKI_HEADERS,
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrnamespace": 6,
                "gsrsearch": f"{query} filetype:bitmap",
                "gsrlimit": 14,
                "prop": "imageinfo",
                "iiprop": "url|mime|size",
                "iiurlwidth": 1080,
            },
            timeout=25,
        )
        if r.status_code != 200:
            log(f"  -> Wikimedia API HTTP {r.status_code}")
            return None
        pages = list((r.json().get("query", {}).get("pages", {}) or {}).values())
        for pg in pages:
            title_low = str(pg.get("title", "")).lower()
            if any(bad in title_low for bad in ("logo", "icon", "flag", "stamp", "poster", "document", "scan", "page", "book", "map")):
                continue
            infos = pg.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = str(info.get("mime", "")).lower()
            if "jpeg" not in mime and "png" not in mime:
                continue
            img_url = info.get("thumburl") or
