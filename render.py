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

SCENE_TYPES = [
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

NICHE_PROFILES = {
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
        "label": "Creepy Human Psychology & Unsolved Mysteries (Hindi)",
        "prompt_focus": "Chilling real psychological experiments, eerie brain glitches, sleep paralysis secrets, or dark true mysteries.",
        "tags": "#shorts #mystery #psychology #hindifacts #viral",
        "tone": "goosebumps-inducing, intense thriller storytelling",
    },
    "desi_motivation_hindi": {
        "label": "Silent Mindset & Harsh Life Truths (Hindi)",
        "prompt_focus": "Brutally honest silent-hustle truths, emotional control rules, stoic mindset, and instant respect-earning habits.",
        "tags": "#shorts #motivation #mindset #hindimotivation #reels",
        "tone": "bold, calm, hard-hitting alpha storytelling",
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

# ================= STEP 1: GEMINI VIRAL DIRECTOR & SCRIPTWRITER =================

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

def generate_viral_script(niche_key, custom_topic, past_topics):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing! GitHub Secrets madhe GEMINI_API_KEY add kara.")

    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["dark_psychology_hindi"])
    avoid_list = ", ".join(past_topics[-25:]) if past_topics else "None"
    topic_rule = f'Use this exact topic: "{custom_topic}"' if custom_topic else f"Invent 1 FRESH, ultra-viral, curiosity-packed topic in this niche: {prof['prompt_focus']}"

    prompt = f"""You are India's #1 faceless animated psychology Shorts & Reels director (2M+ views per reel, 98% retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{topic_rule}
NEVER repeat these past topics: [{avoid_list}].

STRICT VIRAL STORYBOARD RULES:
1. Write EXACTLY 6 fast, gripping scenes (total video 26 to 34 seconds).
2. Scene 1 (0-4s): MASSIVE PATTERN-INTERRUPT HOOK (zero "Hello dosto", zero intro! Start with an irresistible psychological secret or shocking question).
3. Scenes 2-5: Escalating punchy secrets/steps (11-15 natural spoken Hinglish/Hindi words per scene—sound like a real charismatic Indian storyteller, NOT textbook Hindi!).
4. Scene 6: Jaw-dropping final twist + crisp save/comment hook (e.g. "Yeh trick try karne ke liye video save kar lo aur comment me YES likho!").
5. Choose a DIFFERENT cinematic "scene_type" for EVERY scene (never repeat!) strictly from this list:
   - "hook_spotlight": Dramatic spotlight beam slams down on glowing yellow narrator with shockwave rings.
   - "street_rain_talk": Moody neon night street with falling rain, glowing lamp cone & puddle ripples.
   - "eye_contact_lock": Dramatic close-up of glowing animated eyes with dilating pupils & golden gaze triangle!
   - "mask_reveal": Character lifts a glowing smiling mask revealing a hidden dark expression underneath (fake people / hidden intent).
   - "mind_spark_neural": Golden lightning spark shoots from yellow's finger into a glowing neural brain!
   - "chess_mastermind": Two minds facing across a neon perspective chessboard with a glowing golden King piece (strategy / power).
   - "puppet_strings": Glowing crimson/gold puppet strings hovering above a silhouette (manipulation / control).
   - "clock_tension": Giant ticking neon clock + live pulsing ECG heartbeat wave behind characters (pressure / 3-second rule).
   - "crowd_spotlight": Yellow stands in a golden spotlight while 3 shadowed people turn toward him (respect / attraction).
   - "walk_away_echo": Yellow walks away into misty rain while white freezes with pulsing thoughts.
   - "deep_talk_orbs": Seated deep conversation with glowing floating memory orbs rising between them.
   - "brain_storm_finale": Swirling neon thought vortex & glowing energy rings around character for finale/CTA.
6. For each scene also include:
   - "badge_text": Short 2-3 word ALL-CAPS neon pill tag (e.g. "99% MISS THIS", "SECRET #1", "EYE LOCK", "MIND GAME", "SAVE THIS").
   - "impact_sfx": true on the 2-3 most dramatic scenes (Scene 1 hook + big twist), false otherwise.
7. Also return:
   - "topic_slug": Short unique English topic name (3-6 words).
   - "top_title": Ultra-punchy 2-3 word ALL-CAPS title (e.g. "FAKE FRIENDS", "MIND CONTROL", "SILENT POWER").
   - "yt_title": Scroll-stopping Hinglish YouTube Shorts title (42-68 chars) + 1 emoji + #shorts.
   - "ig_caption": 2-line engaging Hinglish caption with a comment-bait question.
   - "hashtags": 5 focused hashtags starting with {prof['tags']}.

Return ONLY valid JSON:
{{
  "topic_slug": "Spot Fake Friends In 5 Seconds",
  "top_title": "FAKE FRIENDS",
  "yt_title": "Nakli dost ko 5 second me aise pehchano 😱 #shorts",
  "ig_caption": "99% log is ek chhoti si aadat ko ignore kar dete hain! Kya aapki life me bhi aisa koi hai? 👇",
  "hashtags": "{prof['tags']}",
  "scenes": [
    {{
      "scene_type": "mask_reveal",
      "badge_text": "99% MISS THIS",
      "impact_sfx": true,
      "narration_hindi": "अगर कोई तुम्हारे सामने मीठा बनता है, तो उसका असली चेहरा पाँच सेकंड में ऐसे देखो।",
      "subtitle_hinglish": "Agar koi samne meetha banta hai toh asli chehra 5 second me dekho"
    }}
  ]
}}"""

    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.88, "responseMimeType": "application/json"},
    }).encode("utf-8")

    for model_name in discover_gemini_models(api_key):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"\{.*\}", txt, re.S)
                if m:
                    obj = json.loads(m.group(0))
                    if isinstance(obj.get("scenes"), list) and len(obj["scenes"]) >= 4:
                        log(f"=== STEP 1: CINEMATIC STORYBOARD ({model_name}) -> {obj.get('topic_slug')} ===")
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
    style_dir = (
        "Read the following Hindi line in a calm, captivating, emotional female storytelling voice with natural dramatic pauses"
        if "female" in voice_style else
        "Read the following Hindi line in a deep, resonant, dramatic Indian male podcast storyteller voice with warm bass and subtle suspense"
    )
    payload = json.dumps({
        "contents": [{"parts": [{"text": f"{style_dir}: {text_hindi}"}]}],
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
            with urllib.request.urlopen(req, timeout=45) as resp:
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

# ================= STEP 3: 24FPS CINEMATIC 2D ANIMATION ENGINE =================

def draw_limb(draw, p1, p2, width, color):
    draw.line([p1, p2], fill=color, width=width)
    r = width * 0.5
    for px, py in (p1, p2):
        draw.ellipse((px - r, py - r, px + r, py + r), fill=color)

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
    top_col = (14, 16, 30) if scene_type not in ("puppet_strings", "clock_tension", "mask_reveal") else (22, 8, 16)
    for y in range(0, H, 8):
        u = y / H
        r = int(top_col[0] * (1 - u) + 4 * u)
        g = int(top_col[1] * (1 - u) + 5 * u)
        b = int(top_col[2] * (1 - u) + 10 * u)
        d.rectangle((0, y, W, y + 8), fill=(r, g, b, 255))

    lc = (44, 48, 66, 255)
    lc2 = (26, 29, 42, 255)
    floor_y = 930

    if scene_type in ("street_rain_talk", "walk_away_echo"):
        d.rectangle((495, 470, 680, floor_y), fill=(11, 13, 22, 255), outline=lc2, width=2)
        d.rectangle((25, 540, 160, floor_y), fill=(9, 11, 19, 255), outline=lc2, width=2)
        for wy in range(505, 860, 52):
            for wx in (520, 575, 628):
                lit = ((wx + wy) % 7 == 0)
                d.rectangle((wx, wy, wx + 26, wy + 24), fill=(72, 62, 32, 255) if lit else (16, 18, 28, 255), outline=lc2, width=1)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse((555, 225, 635, 305), fill=(130, 150, 190, 55))
        od.polygon([(148, 395), (188, 395), (355, floor_y), (15, floor_y)], fill=(255, 215, 110, 34))
        ov = ov.filter(ImageFilter.GaussianBlur(radius=6))
        bg = Image.alpha_composite(bg, ov)
        d2 = ImageDraw.Draw(bg)
        d2.line([(92, 385), (92, floor_y)], fill=lc, width=5)
        d2.arc((92, 345, 185, 425), 180, 335, fill=lc, width=5)
        d2.ellipse((158, 378, 194, 400), fill=(255, 225, 130, 255))
        d2.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
        d2.line([(0, floor_y + 68), (W, floor_y + 68)], fill=lc2, width=2)
    elif scene_type == "chess_mastermind":
        d.line([(0, floor_y), (W, floor_y)], fill=(70, 60, 35, 255), width=3)
        vx, vy = W // 2, 650
        for gx in range(-2, 9):
            bx = gx * 120 - 120
            d.line([(vx + (bx - vx) * 0.25, floor_y - 120), (bx, H)], fill=(45, 48, 68, 175), width=2)
        for gy in (810, 845, 885, 930, 985, 1050, 1130):
            d.line([(0, gy), (W, gy)], fill=(42, 44, 62, 165), width=2)
    elif scene_type == "clock_tension":
        cx, cy, cr = W // 2, 575, 255
        d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(12, 10, 18, 200), outline=(140, 42, 55, 165), width=4)
        d.ellipse((cx - cr + 18, cy - cr + 18, cx + cr - 18, cy + cr - 18), outline=(70, 32, 42, 120), width=2)
        for h in range(12):
            ang = math.radians(h * 30)
            p0 = (cx + math.cos(ang) * (cr - 30), cy + math.sin(ang) * (cr - 30))
            p1 = (cx + math.cos(ang) * (cr - 10), cy + math.sin(ang) * (cr - 10))
            d.line([p0, p1], fill=(210, 75, 85, 180), width=4 if h % 3 == 0 else 2)
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
    elif scene_type == "deep_talk_orbs":
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
        for sx in (185, 535):
            d.rectangle((sx - 40, floor_y - 76, sx + 40, floor_y - 62), fill=(26, 28, 38, 255), outline=lc, width=2)
            d.line([(sx - 28, floor_y - 62), (sx - 34, floor_y)], fill=lc, width=4)
            d.line([(sx + 28, floor_y - 62), (sx + 34, floor_y)], fill=lc, width=4)
    elif scene_type == "eye_contact_lock":
        for r in (130, 230, 340, 460):
            d.ellipse((W//2 - r, 580 - r, W//2 + r, 580 + r), outline=(28, 34, 48, 125), width=2)
    else:
        d.line([(0, floor_y), (W, floor_y)], fill=lc, width=3)
        for r in (150, 275, 410):
            d.ellipse((W//2 - r, 590 - r, W//2 + r, 590 + r), outline=(24, 28, 42, 130), width=2)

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

    if scene_type == "hook_spotlight":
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
        for pi in range(3):
            rr = 8 + ((global_t * 38 + pi * 18) % 44)
            rx = 160 + pi * 200
            fd.ellipse((rx - rr, floor_y + 18 - rr*0.25, rx + rr, floor_y + 18 + rr*0.25),
                       outline=(160, 195, 235, int(max(0, 140 - rr * 3))), width=2)
        gd.ellipse((155//4, 372//4, 200//4, 412//4), fill=(255, 225, 130, 160))
        draw_stylized_character(gd, 205/4, floor_y/4, 0.25*1.12, y_glow, 1, "explain", global_t, draw_face=False)
        draw_stylized_character(gd, 520/4, floor_y/4, 0.25*1.12, w_glow, -1, "think", global_t, draw_face=False)
        fd.ellipse((135, floor_y - 10, 275, floor_y + 14), fill=(255, 200, 40, 55))
        fd.ellipse((455, floor_y - 10, 585, floor_y + 14), fill=(220, 235, 255, 32))
        draw_stylized_character(fd, 205, floor_y, 1.12, y_col, 1, "explain", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 520, floor_y, 1.12, w_col, -1, "think", global_t, 0.0, blink_w, "curious")

    elif scene_type == "eye_contact_lock":
        cy = 560
        for side, ex in ((-1, 220), (1, 500)):
            ew, eh = 108, 56 if not blink_y else 6
            gd.ellipse(((ex - ew)//4, (cy - eh)//4, (ex + ew)//4, (cy + eh)//4), fill=(255, 195, 45, 155))
            fd.ellipse((ex - ew, cy - eh, ex + ew, cy + eh), fill=(250, 248, 238, 245), outline=(255, 205, 55, 255), width=4)
            if not blink_y:
                ang = global_t * 2.2
                px = ex + math.cos(ang) * 20
                py = cy + math.sin(ang) * 10
                ir = 34 + mouth_open * 5
                fd.ellipse((px - ir, py - ir, px + ir, py + ir), fill=(225, 145, 20, 255))
                pr = 16 + math.sin(global_t * 4.0) * 3
                fd.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(12, 12, 18, 255))
                fd.ellipse((px - 10, py - 12, px - 2, py - 4), fill=(255, 255, 255, 240))
        pts = [(220, cy), (500, cy), (360, cy + 205), (220, cy)]
        for k in range(3):
            fd.line([pts[k], pts[k+1]], fill=(255, 214, 58, 185), width=3)
        seg_u = (global_t * 1.1) % 3.0
        si = int(seg_u)
        sf = seg_u - si
        lx = pts[si][0] * (1 - sf) + pts[si+1][0] * sf
        ly = pts[si][1] * (1 - sf) + pts[si+1][1] * sf
        gd.ellipse((lx/4 - 6, ly/4 - 6, lx/4 + 6, ly/4 + 6), fill=(255, 65, 80, 255))
        fd.ellipse((lx - 9, ly - 9, lx + 9, ly + 9), fill=(255, 245, 200, 255))

    elif scene_type == "mask_reveal":
        gd.ellipse((240//4, 480//4, 480//4, 880//4), fill=(245, 45, 70, 95))
        draw_stylized_character(gd, 310/4, floor_y/4, 0.25*1.22, w_glow, 1, "hold_mask", global_t, draw_face=False)
        fd.ellipse((225, floor_y - 12, 395, floor_y + 16), fill=(255, 60, 80, 48))
        info = draw_stylized_character(fd, 310, floor_y, 1.22, (238, 242, 252, 255), 1, "hold_mask", global_t, mouth_open, blink_w, "intense")
        mx, my = info["hand1"][0] + 22 + math.sin(prog * math.pi) * 28, info["hand1"][1] - 12
        mr = 52
        gd.ellipse(((mx - mr)//4, (my - mr)//4, (mx + mr)//4, (my + mr)//4), fill=(255, 205, 50, 210))
        fd.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(255, 218, 72, 245), outline=(255, 248, 190, 255), width=3)
        fd.arc((mx - 26, my - 22, mx - 6, my - 4), 190, 350, fill=(20, 18, 24, 255), width=4)
        fd.arc((mx + 6, my - 22, mx + 26, my - 4), 190, 350, fill=(20, 18, 24, 255), width=4)
        fd.arc((mx - 24, my - 4, mx + 24, my + 28), 15, 165, fill=(20, 18, 24, 255), width=5)

    elif scene_type == "mind_spark_neural":
        draw_stylized_character(gd, 190/4, floor_y/4, 0.25*1.12, y_glow, 1, "offer", global_t, draw_face=False)
        draw_stylized_character(gd, 525/4, floor_y/4, 0.25*1.12, cyan_glow, -1, "think", global_t, draw_face=False)
        fd.ellipse((120, floor_y - 10, 260, floor_y + 14), fill=(255, 200, 40, 55))
        fd.ellipse((460, floor_y - 10, 590, floor_y + 14), fill=(60, 220, 255, 42))
        y_info = draw_stylized_character(fd, 190, floor_y, 1.12, y_col, 1, "offer", global_t, mouth_open, blink_y, "intense")
        w_info = draw_stylized_character(fd, 525, floor_y, 1.12, w_col, -1, "think", global_t, 0.0, blink_w, "curious")

        p0 = y_info["hand1"]
        p2 = (w_info["head"][0] - 10, w_info["head"][1] - 12)
        p1 = ((p0[0] + p2[0]) * 0.5, min(p0[1], p2[1]) - 115)
        pts = []
        for k in range(21):
            u = k / 20.0
            bx = (1-u)**2*p0[0] + 2*(1-u)*u*p1[0] + u**2*p2[0]
            by = (1-u)**2*p0[1] + 2*(1-u)*u*p1[1] + u**2*p2[1]
            jit = math.sin(global_t * 28.0 + k * 2.1) * 9.0 * math.sin(u * math.pi)
            pts.append((bx, by + jit))
        fd.line(pts, fill=(255, 220, 75, 220), width=4)
        fd.line(pts, fill=(255, 252, 230, 255), width=2)
        hx, hy = w_info["head"]
        nodes = [(hx + math.cos(global_t*1.2 + a)*68, hy + math.sin(global_t*1.2 + a)*56) for a in [k*math.pi/3 for k in range(6)]]
        for a in range(6):
            fd.line([nodes[a], nodes[(a+1)%6]], fill=(65, 225, 255, 130), width=2)
            fd.line([(hx, hy), nodes[a]], fill=(255, 215, 75, 110), width=2)
            fd.ellipse((nodes[a][0]-5, nodes[a][1]-5, nodes[a][0]+5, nodes[a][1]+5), fill=(90, 235, 255, 240))

    elif scene_type == "chess_mastermind":
        draw_stylized_character(gd, 165/4, (floor_y - 30)/4, 0.25*1.05, y_glow, 1, "think", global_t, draw_face=False)
        draw_stylized_character(gd, 555/4, (floor_y - 30)/4, 0.25*1.05, w_glow, -1, "think", global_t, draw_face=False)
        draw_stylized_character(fd, 165, floor_y - 30, 1.05, y_col, 1, "think", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 555, floor_y - 30, 1.05, w_col, -1, "think", global_t, 0.0, blink_w, "curious")
        ky = 900 - math.sin(global_t * 2.6) * 16
        gd.ellipse((W//8 - 18, (ky - 110)//4, W//8 + 18, ky//4), fill=(255, 200, 45, 210))
        draw_glowing_chess_king(fd, W // 2, ky, s=1.35, col=(255, 216, 62, 255))

    elif scene_type == "puppet_strings":
        bar_y = 335 + math.sin(global_t * 2.5) * 14
        tilt = math.sin(global_t * 2.5) * 18
        bl, br = (W//2 - 125, bar_y - tilt), (W//2 + 125, bar_y + tilt)
        gd.line([(bl[0]/4, bl[1]/4), (br[0]/4, br[1]/4)], fill=red_glow, width=4)
        fd.line([bl, br], fill=(255, 70, 85, 255), width=8)
        fd.ellipse((bl[0]-7, bl[1]-7, bl[0]+7, bl[1]+7), fill=(255, 215, 75, 255))
        fd.ellipse((br[0]-7, br[1]-7, br[0]+7, br[1]+7), fill=(255, 215, 75, 255))

        draw_stylized_character(gd, W/8, floor_y/4, 0.25*1.16, red_glow, 1, "puppet", global_t, draw_face=False)
        fd.ellipse((W//2 - 75, floor_y - 10, W//2 + 75, floor_y + 14), fill=(255, 55, 75, 45))
        info = draw_stylized_character(fd, W//2, floor_y, 1.16, w_col, 1, "puppet", global_t, mouth_open * 0.4, blink_w, "sad")
        for p_top, p_bot in ((bl, info["hand2"]), (br, info["hand1"]), ((W//2, bar_y), (info["head"][0], info["head"][1] - 46))):
            fd.line([p_top, p_bot], fill=(255, 95, 105, 195), width=3)

    elif scene_type == "clock_tension":
        cx, cy = W // 2, 575
        sec_ang = math.radians(global_t * 54.0 - 90)
        min_ang = math.radians(global_t * 9.0 - 90)
        fd.line([(cx, cy), (cx + math.cos(min_ang) * 145, cy + math.sin(min_ang) * 145)], fill=(255, 214, 58, 220), width=7)
        fd.line([(cx, cy), (cx + math.cos(sec_ang) * 205, cy + math.sin(sec_ang) * 205)], fill=(255, 55, 75, 245), width=4)
        fd.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(255, 225, 120, 255))

        ecg = []
        for x in range(40, W - 40, 8):
            u = ((x / 180.0) - global_t * 1.4) % 1.0
            spike = 0.0
            if 0.44 < u < 0.49:
                spike = -55 * math.sin((u - 0.44) / 0.05 * math.pi)
            elif 0.49 <= u < 0.53:
                spike = 32 * math.sin((u - 0.49) / 0.04 * math.pi)
            ecg.append((x, 795 + spike))
        fd.line(ecg, fill=(255, 55, 75, 215), width=4)

        draw_stylized_character(gd, 200/4, floor_y/4, 0.25*1.08, y_glow, 1, "explain", global_t, draw_face=False)
        draw_stylized_character(gd, 520/4, floor_y/4, 0.25*1.08, w_glow, -1, "listen", global_t, draw_face=False)
        draw_stylized_character(fd, 200, floor_y, 1.08, y_col, 1, "explain", global_t, mouth_open, blink_y, "intense")
        draw_stylized_character(fd, 520, floor_y, 1.08, w_col, -1, "listen", global_t, 0.0, blink_w, "curious")

    elif scene_type == "crowd_spotlight":
        fd.polygon([(115, 230), (235, 230), (295, floor_y + 15), (55, floor_y + 15)], fill=(255, 210, 65, 28))
        draw_stylized_character(gd, 175/4, floor_y/4, 0.25*1.12, y_glow, 1, "explain", global_t, draw_face=False)
        fd.ellipse((100, floor_y - 10, 250, floor_y + 14), fill=(255, 205, 45, 65))
        draw_stylized_character(fd, 175, floor_y, 1.12, y_col, 1, "explain", global_t, mouth_open, blink_y, "smile")
        for cx_c, sc_c, col_c in ((430, 0.96, (175, 182, 202, 235)), (535, 1.04, (215, 222, 240, 245)), (630, 1.08, w_col)):
            draw_stylized_character(fd, cx_c, floor_y, sc_c, col_c, -1, "think" if cx_c > 500 else "listen", global_t + cx_c*0.01, 0.0, blink_w, "curious")

    elif scene_type == "walk_away_echo":
        yx = 345 - prog * 230
        draw_stylized_character(gd, yx/4, floor_y/4, 0.25*1.08, y_glow, -1, "walk", global_t, draw_face=False)
        draw_stylized_character(gd, 525/4, floor_y/4, 0.25*1.12, w_glow, -1, "think", global_t, draw_face=False)
        fd.ellipse((yx - 65, floor_y - 10, yx + 65, floor_y + 14), fill=(255, 200, 40, 48))
        fd.ellipse((460, floor_y - 10, 590, floor_y + 14), fill=(255, 255, 255, 28))
        draw_stylized_character(fd, yx, floor_y, 1.08, y_col, -1, "walk", global_t, mouth_open * 0.5, blink_y, "calm")
        w_info = draw_stylized_character(fd, 525, floor_y, 1.12, w_col, -1, "think", global_t, 0.0, blink_w, "sad")
        hx, hy = w_info["head"]
        for ri in range(3):
            rr = 36 + ((global_t * 36 + ri * 28) % 85)
            fd.ellipse((hx - rr, hy - rr, hx + rr, hy + rr), outline=(140, 210, 255, int(max(0, 180 - rr * 2))), width=2)

    elif scene_type == "deep_talk_orbs":
        gd.ellipse((325//4, (floor_y - 35)//4, 395//4, (floor_y + 10)//4), fill=(255, 205, 65, 210))
        draw_stylized_character(gd, 185/4, floor_y/4, 0.25*1.08, y_glow, 1, "sit", global_t, draw_face=False)
        draw_stylized_character(gd, 535/4, floor_y/4, 0.25*1.08, w_glow, -1, "sit", global_t, draw_face=False)
        fd.polygon([(332, floor_y - 34), (388, floor_y - 34), (440, floor_y - 210), (280, floor_y - 210)],
                   fill=(255, 212, 75, int(34 + 18 * math.sin(global_t * 3.5))))
        fd.rectangle((332, floor_y - 38, 388, floor_y), fill=(35, 32, 26, 255), outline=(240, 200, 85, 235), width=3)
        for oi in range(7):
            ph = (global_t * 0.45 + oi / 7.0) % 1.0
            ox = 360 + math.sin(ph * 6.0 + oi) * 42
            oy = (floor_y - 48) - ph * 290
            orad = 6 + (oi % 3) * 3
            oa = int(math.sin(ph * math.pi) * 235)
            fd.ellipse((ox - orad, oy - orad, ox + orad, oy + orad), fill=(255, 224, 110, oa))
        draw_stylized_character(fd, 185, floor_y, 1.08, y_col, 1, "sit", global_t, mouth_open, blink_y, "smile")
        draw_stylized_character(fd, 535, floor_y, 1.08, w_col, -1, "sit", global_t, 0.0, blink_w, "calm")

    else:
        gd.ellipse((270//4, 410//4, 450//4, 620//4), fill=(255, 185, 35, 145))
        z_s = 1.18 + prog * 0.12
        draw_stylized_character(gd, W/8, floor_y/4, 0.25*z_s, y_glow, 1, "explain", global_t, draw_face=False)
        fd.ellipse((280, floor_y - 10, 440, floor_y + 14), fill=(255, 205, 45, 58))
        info = draw_stylized_character(fd, W//2, floor_y, z_s, y_col, 1, "explain", global_t, mouth_open, blink_y, "smile")
        hx, hy = info["head"]
        f_sym = get_font(32)
        syms = ["?", "!", "*", "+", "?", "!"]
        for si in range(16):
            ph = (global_t * 0.65 + si / 16.0) % 1.0
            sx = hx + math.sin(ph * 7.5 + si) * (30 + ph * 140)
            sy = (hy - 40) - ph * 270
            al = int(math.sin(ph * math.pi) * 240)
            scol = (255, 214, 58, al) if si % 3 == 0 else ((255, 75, 95, al) if si % 3 == 1 else (70, 225, 255, al))
            if si % 2 == 0:
                fd.text((sx, sy), syms[si % len(syms)], font=f_sym, fill=scol)
            else:
                rr = 5 + (si % 4) * 2
                fd.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=scol)

    glow_low = glow_low.filter(ImageFilter.GaussianBlur(radius=10))
    glow_hi = glow_low.resize((W, H), Image.BILINEAR)
    comp = Image.alpha_composite(bg_img, glow_hi)
    comp = Image.alpha_composite(comp, fg)

    if impact and local_t < 0.22:
        k = 1.0 - (local_t / 0.22)
        flash = Image.new("RGBA", (W, H), (255, 235, 170, int(k * 75)))
        comp = Image.alpha_composite(comp, flash)
        sx = int(math.sin(local_t * 90.0) * 8 * k)
        sy = int(math.cos(local_t * 75.0) * 6 * k)
        if sx != 0 or sy != 0:
            shifted = Image.new("RGBA", (W, H), (4, 5, 10, 255))
            shifted.paste(comp, (sx, sy))
            comp = shifted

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
    scenes = script_obj["scenes"][:7]
    scene_auds, impact_flags = [], []
    log(f"=== STEP 2: SYNTHESIZING DEEP STUDIO HINDI VOICE + BGM ({len(scenes)} scenes) ===")
    for i, sc in enumerate(scenes, 1):
        aud_p = os.path.join(WORK_DIR, f"voice_{i}.wav")
        final_aud = synth_voice_scene(sc.get("narration_hindi", ""), voice_style, aud_p, scene_idx=i)
        scene_auds.append(final_aud)
        impact_flags.append(bool(sc.get("impact_sfx", i in (1, 4, len(scenes)))))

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
        if st not in SCENE_TYPES:
            st = SCENE_TYPES[idx % len(SCENE_TYPES)]
        if st in scene_types:
            for cand in SCENE_TYPES:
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
        if fidx > 0 and fidx % (FPS * 5) == 0:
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
    clean_t = (yt_title or "Psychology Trick 🧠").strip()
    title = f"{clean_t[:88].strip()} #shorts" if "#shorts" not in clean_t.lower() else clean_t[:98]
    tags_line = hashtags if "#shorts" in hashtags.lower() else f"#shorts {hashtags}"
    desc = f"{ig_caption.strip()}\n\n{tags_line}".strip()
    tag_list = [t.lstrip("#") for t in tags_line.split() if t.startswith("#")][:10] or ["shorts", "psychology", "facts"]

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
    yt_t = script_obj.get("yt_title", "Psychology Trick 🧠 #shorts")
    ig_c = script_obj.get("ig_caption", yt_t)
    tags = script_obj.get("hashtags", "#shorts #psychology #mindfacts #viral")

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
    niche = (os.environ.get("NICHE", "") or "dark_psychology_hindi").strip().lower()
    visual_style = (os.environ.get("VISUAL_STYLE", "") or "stickman_glow_animation").strip().lower()
    custom_topic = os.environ.get("CUSTOM_TOPIC", "").strip()
    voice_style = (os.environ.get("VOICE_STYLE", "") or "male_deep_viral").strip().lower()
    watermark = os.environ.get("WATERMARK", "").strip()
    upload_mode = (os.environ.get("AUTO_UPLOAD", "") or "both_public").strip().lower()
    upload_time_mode = (os.environ.get("UPLOAD_TIME", "") or ("auto_viral_ist" if is_sched else "immediate")).strip().lower()

    hist = load_history()
    script_obj = generate_viral_script(niche, custom_topic, hist.get("topics", []))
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
