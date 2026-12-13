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
            img_url = info.get("thumburl") or info.get("url")
            if not img_url or img_url in _USED_MEDIA_URLS:
                continue
            ir = requests.get(img_url, headers=WIKI_HEADERS, timeout=25)
            if ir.status_code == 200 and len(ir.content) > 15000:
                im = Image.open(io.BytesIO(ir.content))
                im.load()
                if im.width >= 400 and im.height >= 300:
                    _USED_MEDIA_URLS.add(img_url)
                    return prepare_vertical_canvas(im), "wikimedia_real_photo"
    except Exception as e:
        log(f"  -> Wikimedia photo note: {str(e)[:90]}")
    return None

def try_openverse_real_photo(query):
    if not query:
        return None
    try:
        r = requests.get(
            "https://api.openverse.org/v1/images/",
            headers=WIKI_HEADERS,
            params={"q": query, "page_size": 10, "mature": "false"},
            timeout=25,
        )
        if r.status_code != 200:
            log(f"  -> Openverse API HTTP {r.status_code}")
            return None
        for item in r.json().get("results", []):
            img_url = item.get("url") or item.get("thumbnail")
            if not img_url or img_url in _USED_MEDIA_URLS:
                continue
            if any(bad in img_url.lower() for bad in (".svg", ".gif", "icon", "logo")):
                continue
            try:
                ir = requests.get(img_url, headers=WIKI_HEADERS, timeout=20)
                if ir.status_code == 200 and len(ir.content) > 15000:
                    im = Image.open(io.BytesIO(ir.content))
                    im.load()
                    if im.width >= 400 and im.height >= 300:
                        _USED_MEDIA_URLS.add(img_url)
                        return prepare_vertical_canvas(im), "openverse_real_photo"
            except Exception:
                continue
    except Exception as e:
        log(f"  -> Openverse note: {str(e)[:90]}")
    return None

def try_pollinations_flux_image(prompt_en, seed):
    try:
        clean_p = urllib.parse.quote(prompt_en[:350], safe="")
        url = f"https://image.pollinations.ai/prompt/{clean_p}?width=720&height=1280&model=flux&nologo=true&seed={seed}"
        r = requests.get(url, headers=UA_HEADERS, timeout=45)
        if r.status_code == 200 and len(r.content) > 12000:
            im = Image.open(io.BytesIO(r.content))
            im.load()
            if im.width >= 300 and im.height >= 300:
                return prepare_vertical_canvas(im), "pollinations_flux"
    except Exception as e:
        log(f"  -> Pollinations note: {str(e)[:80]}")
    return None

def fetch_shot_visual(prompt_en, stock_query, shot_idx, api_key, fallback_queries, allow_veo=True):
    if allow_veo:
        veo_out = os.path.join(WORK_DIR, f"veo_shot_{shot_idx}.mp4")
        vres = try_google_ai_veo_video(prompt_en, veo_out, api_key)
        if vres:
            return {"type": "video", "data": vres[0], "source": vres[1], "real": True}

    if os.environ.get("PEXELS_API_KEY", "").strip():
        vid_out = os.path.join(WORK_DIR, f"pexels_shot_{shot_idx}.mp4")
        vpath = try_pexels_video_clip(stock_query, vid_out)
        if vpath:
            return {"type": "video", "data": vpath, "source": "pexels_hd_video", "real": True}

    if os.environ.get("PIXABAY_API_KEY", "").strip():
        vid_out = os.path.join(WORK_DIR, f"pixabay_shot_{shot_idx}.mp4")
        vpath = try_pixabay_video_clip(stock_query, vid_out)
        if vpath:
            return {"type": "video", "data": vpath, "source": "pixabay_hd_video", "real": True}

    res = try_gemini_photorealistic_image(prompt_en, api_key)
    if res:
        time.sleep(0.5)
        return {"type": "image", "data": res[0], "source": res[1], "real": True}

    words = [w for w in re.sub(r"[^a-zA-Z0-9\s-]", " ", stock_query).split() if len(w) > 1]
    q_candidates = []
    if words:
        q_candidates.append(" ".join(words[:4]))
        if len(words) >= 2:
            q_candidates.append(" ".join(words[:2]))
    if fallback_queries:
        q_candidates.append(fallback_queries[(shot_idx - 1) % len(fallback_queries)])

    for q_try in q_candidates:
        res = try_wikipedia_real_photo(q_try)
        if res:
            return {"type": "image", "data": res[0], "source": res[1], "real": True}
        res = try_wikimedia_real_photo(q_try)
        if res:
            return {"type": "image", "data": res[0], "source": res[1], "real": True}
        res = try_openverse_real_photo(q_try)
        if res:
            return {"type": "image", "data": res[0], "source": res[1], "real": True}

    res = try_pollinations_flux_image(prompt_en, seed=1000 + shot_idx * 73)
    if res:
        return {"type": "image", "data": res[0], "source": res[1], "real": True}

    return None

def decode_video_clip_frames(mp4_path, target_frames):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
    p = subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", mp4_path,
        "-vf", vf, "-frames:v", str(target_frames), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ], capture_output=True)
    if p.returncode != 0 or len(p.stdout) < W * H * 3:
        return None
    raw = p.stdout
    frame_bytes = W * H * 3
    frames = []
    n_avail = len(raw) // frame_bytes
    for i in range(n_avail):
        chunk = raw[i * frame_bytes:(i + 1) * frame_bytes]
        frames.append(Image.frombytes("RGB", (W, H), chunk))
    return frames if frames else None

def render_ken_burns_frame(src_img, u, move_type):
    e = u * u * (3.0 - 2.0 * u)
    sw, sh = src_img.width, src_img.height

    if move_type == "zoom_in":
        zoom = 1.02 + 0.14 * e
        cx, cy = sw * 0.5, sh * (0.50 - 0.02 * e)
    elif move_type == "zoom_out":
        zoom = 1.16 - 0.14 * e
        cx, cy = sw * 0.5, sh * (0.48 + 0.02 * e)
    elif move_type == "pan_right":
        zoom = 1.14
        cx, cy = sw * (0.45 + 0.10 * e), sh * 0.5
    elif move_type == "pan_left":
        zoom = 1.14
        cx, cy = sw * (0.55 - 0.10 * e), sh * 0.5
    else:
        zoom = 1.12 + 0.04 * e
        cx, cy = sw * 0.5, sh * (0.54 - 0.08 * e)

    cw = sw / zoom
    ch = sh / zoom
    x0 = max(0.0, min(sw - cw, cx - cw * 0.5))
    y0 = max(0.0, min(sh - ch, cy - ch * 0.5))
    sx = cw / W
    sy = ch / H
    return src_img.transform((W, H), Image.AFFINE, (sx, 0, x0, 0, sy, y0), resample=Image.BILINEAR)

def make_documentary_vignette():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(0, 140):
        a = int((1.0 - y / 140.0) * 110)
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    for y in range(H - 340, H):
        u = (y - (H - 340)) / 340.0
        a = int((u ** 1.4) * 205)
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    return ov

def build_karaoke_subtitles(scenes, timings):
    blocks = []
    for sc, (t0, t1, dur) in zip(scenes, timings):
        raw_txt = str(sc.get("subtitle_hinglish") or "").strip().replace("\n", " ")
        txt = sanitize_hinglish_subtitle(raw_txt)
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

def draw_documentary_subtitle(img_rgba, wlist, bs, be, gt):
    if not wlist:
        return
    u = min(0.999, max(0.0, (gt - bs) / max(0.05, be - bs)))
    active_i = int(u * len(wlist))

    d = ImageDraw.Draw(img_rgba)
    f_norm = get_font(42)
    f_pop = get_font(48)
    disp_words = [w.upper() for w in wlist]

    widths, heights = [], []
    sp = 14
    for idx, w in enumerate(disp_words):
        f = f_pop if idx == active_i else f_norm
        bb = d.textbbox((0, 0), w, font=f)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
    total_w = sum(widths) + sp * (len(disp_words) - 1)
    max_h = max(heights) if heights else 44

    x0 = (W - total_w) // 2
    y_center = 1075

    pad_x, pad_y = 22, 12
    d.rounded_rectangle(
        (x0 - pad_x, y_center - max_h // 2 - pad_y, x0 + total_w + pad_x, y_center + max_h // 2 + pad_y),
        radius=16, fill=(0, 0, 0, 150)
    )

    cx = x0
    for idx, w in enumerate(disp_words):
        is_act = (idx == active_i)
        f = f_pop if is_act else f_norm
        wy = y_center - heights[idx] // 2 - (3 if is_act else 0)
        for ox, oy in ((-2,0),(2,0),(0,-2),(0,2),(2,2)):
            d.text((cx + ox, wy + oy), w, font=f, fill=(0, 0, 0, 245))
        col = (255, 218, 58, 255) if is_act else (255, 255, 255, 255)
        d.text((cx, wy), w, font=f, fill=col)
        cx += widths[idx] + sp

def draw_progress_bar(img_rgba, progress):
    d = ImageDraw.Draw(img_rgba)
    d.rectangle((0, H - 8, W, H), fill=(0, 0, 0, 140))
    bw = int(W * min(1.0, max(0.0, progress)))
    d.rectangle((0, H - 8, bw, H), fill=(255, 214, 52, 240))

def render_documentary_short(script_obj, niche_key, voice_style, watermark):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["viral_engineering_hindi"])
    fallback_queries = prof.get("fallback_queries", ["engineering machine industrial"])

    scenes = script_obj["scenes"][:15]
    scene_auds, impact_flags = [], []
    log(f"=== STEP 2: SYNTHESIZING DEEP STUDIO HINDI VOICE + BGM ({len(scenes)} scenes) ===")
    for i, sc in enumerate(scenes, 1):
        aud_p = os.path.join(WORK_DIR, f"voice_{i}.wav")
        final_aud = synth_voice_scene(sc.get("narration_hindi", ""), voice_style, aud_p, scene_idx=i)
        scene_auds.append(final_aud)
        impact_flags.append(bool(sc.get("impact_sfx", i in (1, 5, 8, len(scenes)))))

    mix_wav = os.path.join(WORK_DIR, "master_audio.wav")
    timings, total_dur, lip_env = build_cinematic_audio(scene_auds, impact_flags, mix_wav)
    subs = build_karaoke_subtitles(scenes, timings)
    log(f"Master Audio + BGM ready: {total_dur:.1f}s ({len(lip_env)} frames)")

    log(f"=== STEP 3: FETCHING REAL DOCUMENTARY PHOTOS & VIDEOS ({len(scenes)*2} shots) ===")
    shot_timeline = []
    real_pool = []
    shot_counter = 0

    for idx, (sc, (t0, t1, dur)) in enumerate(zip(scenes, timings)):
        mid = t0 + dur * 0.5
        p1 = str(sc.get("shot_1_prompt") or f"Vertical 9:16 realistic documentary photo of {script_obj.get('topic_slug', 'mega engineering machine')}, 35mm DSLR, no text")
        p2 = str(sc.get("shot_2_prompt") or f"Vertical 9:16 macro close-up documentary photo of engineering mechanism in {script_obj.get('topic_slug', 'mega machine')}, no text")
        q1 = str(sc.get("stock_query_1") or script_obj.get("topic_slug", "engineering machine"))
        q2 = str(sc.get("stock_query_2") or q1)

        for sub_idx, (sub_t0, sub_t1, prm, sq) in enumerate(((t0, mid, p1, q1), (mid, t1, p2, q2))):
            shot_counter += 1
            vis = fetch_shot_visual(prm, sq, shot_counter, api_key, fallback_queries, allow_veo=(sub_idx == 0))
            if vis:
                log(f"  -> Shot {shot_counter:02d} ({sub_t1-sub_t0:.1f}s) [OK: {vis['source']}] (query='{sq}')")
                if vis["type"] == "image":
                    real_pool.append(vis["data"])
            else:
                log(f"  -> Shot {shot_counter:02d} WARNING: no new visual for '{sq}' (will reuse best real shot)")
            shot_timeline.append({
                "t0": sub_t0,
                "t1": sub_t1,
                "dur": max(0.2, sub_t1 - sub_t0),
                "vis": vis,
                "move": CAMERA_MOVES[(shot_counter - 1) % len(CAMERA_MOVES)],
            })

    real_shots = sum(1 for sh in shot_timeline if sh["vis"] is not None)
    if real_shots == 0:
        raise RuntimeError("ABORTED: 0 real photos/videos fetched! Upload stopped so blank video is never posted.")
    log(f"  -> Visual Quality Check PASSED: {real_shots}/{len(shot_timeline)} unique real photos/videos loaded!")

    final_timeline = []
    for idx_s, sh in enumerate(shot_timeline):
        vis = sh["vis"]
        vframes = None
        img_obj = None
        if vis and vis["type"] == "video":
            n_sub = max(1, int(math.ceil(sh["dur"] * FPS)) + 2)
            vframes = decode_video_clip_frames(vis["data"], n_sub)
        elif vis and vis["type"] == "image":
            img_obj = vis["data"]

        if vframes is None and img_obj is None:
            if real_pool:
                img_obj = real_pool[idx_s % len(real_pool)]
            else:
                for other in final_timeline:
                    if other["vframes"]:
                        vframes = other["vframes"]
                        break
        final_timeline.append({
            "t0": sh["t0"],
            "t1": sh["t1"],
            "dur": sh["dur"],
            "type": "video" if vframes else "image",
            "vframes": vframes,
            "image": img_obj,
            "move": sh["move"],
        })

    vignette = make_documentary_vignette()
    wm_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if watermark.strip():
        wf = get_font(24)
        wd = ImageDraw.Draw(wm_layer)
        wtxt = watermark.strip()
        for ox, oy in ((-1,0),(1,0),(0,-1),(0,1)):
            wd.text((28 + ox, 34 + oy), wtxt, font=wf, fill=(0, 0, 0, 175))
        wd.text((28, 34), wtxt, font=wf, fill=(245, 245, 250, 200))

    slug = re.sub(r"[^a-zA-Z0-9]+", "_", script_obj.get("topic_slug", "doc_reel")).strip("_")[:32] or "doc_reel"
    out_mp4 = os.path.join(OUT_DIR, f"{slug}.mp4")

    log(f"=== STEP 4: RENDERING 24FPS REAL DOCUMENTARY REEL -> {out_mp4} ===")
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
    shot_ptr = 0
    sub_ptr = 0
    t_start = time.time()

    for fidx in range(n_frames):
        gt = fidx / FPS
        while shot_ptr < len(final_timeline) - 1 and gt >= final_timeline[shot_ptr]["t1"]:
            shot_ptr += 1
        sh = final_timeline[shot_ptr]
        lt = max(0.0, gt - sh["t0"])
        u = min(1.0, lt / sh["dur"])

        if sh["type"] == "video" and sh["vframes"]:
            vi = min(len(sh["vframes"]) - 1, int(lt * FPS))
            base_rgb = sh["vframes"][vi]
        else:
            base_rgb = render_ken_burns_frame(sh["image"], u, sh["move"])

        frame = base_rgb.convert("RGBA")
        if lt < 0.10:
            a = int((1.0 - lt / 0.10) * 140)
            frame = Image.alpha_composite(frame, Image.new("RGBA", (W, H), (0, 0, 0, a)))

        frame = Image.alpha_composite(frame, vignette)
        frame = Image.alpha_composite(frame, wm_layer)

        while sub_ptr < len(subs) and gt >= subs[sub_ptr][1]:
            sub_ptr += 1
        if sub_ptr < len(subs) and subs[sub_ptr][0] <= gt < subs[sub_ptr][1]:
            bs, be, wlist = subs[sub_ptr]
            draw_documentary_subtitle(frame, wlist, bs, be, gt)

        draw_progress_bar(frame, gt / max(0.1, total_dur))
        proc.stdin.write(frame.convert("RGB").tobytes())
        if fidx > 0 and fidx % (FPS * 10) == 0:
            log(f"  -> Rendered {gt:.0f}s / {total_dur:.0f}s ({time.time() - t_start:.1f}s elapsed)")

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed (exit {rc})")

    log(f"=== FINAL REAL DOCUMENTARY REEL READY: {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.1f} MB, {total_dur:.1f}s) ===")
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
        if any(k in cr_txt.lower() for k in ("oauthexception", "expired", "invalid oauth", "session has expired", "error validating access token")):
            log("  -> INSTAGRAM AUTH ERROR: IG_ACCESS_TOKEN expired/invalid! Meta Explorer madhun navin token update kara.")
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
    log(f"=== STEP 5: UPLOAD PLAN -> {slot_desc} ===")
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
    out_mp4 = render_documentary_short(script_obj, niche, voice_style, watermark)
    handle_auto_upload(out_mp4, script_obj, upload_mode, upload_time_mode)

    slug = str(script_obj.get("topic_slug", "")).strip()
    if slug and slug not in hist["topics"]:
        hist["topics"].append(slug)
        save_history(hist)
        log(f"Saved '{slug}' to {HISTORY_FILE} (never repeats!).")

    log("=== 100% REAL DOCUMENTARY AUTO-PILOT COMPLETE! ===")

if __name__ == "__main__":
    main()
