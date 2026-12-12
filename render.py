import os, sys, re, json, math, time, random, datetime, wave, array, base64, asyncio, subprocess, urllib.parse, urllib.request, urllib.error
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

OUT_DIR = "exports"
WORK_DIR = "ai_work"
HISTORY_FILE = "posted_history.json"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
VIRAL_SLOTS_IST = [
    (9, 2, "Morning Scroll Peak (9:02 AM IST)"),
    (13, 2, "Afternoon Lunch Peak (1:02 PM IST)"),
    (18, 2, "Evening Break Peak (6:02 PM IST)"),
    (20, 2, "Prime Viral Peak #1 (8:02 PM IST)"),
    (21, 32, "Dinner & Night Binge Peak (9:32 PM IST)"),
]

NICHE_PROFILES = {
    "dark_psychology_hindi": {
        "label": "Dark Psychology & Human Mind Hacks (Hindi)",
        "style": "dark moody cinematic 3D digital art, neon crimson and deep teal rim lighting, mysterious silhouettes, dramatic shadows, ultra detailed, 8k, no text, no watermark",
        "prompt_focus": "Shocking dark psychology tricks, body language secrets, how to spot a liar, manipulation defense, or human brain hacks that Indian youth instantly relate to and share.",
        "tags": "#shorts #psychology #darkpsychology #mindfacts #hindifacts",
        "tone": "intense, intriguing, slightly mysterious storytelling",
    },
    "scary_mysteries_hindi": {
        "label": "Unsolved Mysteries & Creepy Real Facts (Hindi)",
        "style": "eerie atmospheric cinematic art, foggy midnight lighting, deep blue and amber glow, thriller movie aesthetic, ultra realistic 3D, no text, no watermark",
        "prompt_focus": "Chilling real-life unsolved mysteries, weird places on Earth, creepy ocean/space discoveries, or spine-tingling true incidents.",
        "tags": "#shorts #mystery #hindifacts #horrorfacts #viral",
        "tone": "suspenseful, goosebumps-inducing storytelling",
    },
    "mindblowing_facts_hindi": {
        "label": "Mind-Blowing World, Space & Human Body Facts (Hindi)",
        "style": "vibrant cinematic sci-fi 3D illustration, cosmic glow, golden hour hyper-realistic render, dramatic depth of field, 8k, no text, no watermark",
        "prompt_focus": "Unbelievable mind-blowing facts about space, Japan/weird country laws, human brain capabilities, or hidden everyday secrets.",
        "tags": "#shorts #factsinhindi #amazingfacts #knowledge #viral",
        "tone": "fast-paced, energetic, curiosity-packed",
    },
    "mythology_secrets_hindi": {
        "label": "Indian Mythology Hidden Secrets (Hindi)",
        "style": "epic Indian mythological digital painting, glowing golden divine aura, dramatic storm clouds, cinematic temple lighting, unreal engine 5, 8k, no text, no watermark",
        "prompt_focus": "Lesser-known powerful stories and hidden secrets from Mahabharat, Ramayan, Shiv Puran, and ancient Indian temples that create awe and respect.",
        "tags": "#shorts #sanatan #mythology #mahabharat #hindifacts",
        "tone": "epic, respectful, powerful storytelling",
    },
    "desi_motivation_hindi": {
        "label": "Hard-Hitting Life Truths & Sigma Mindset (Hindi)",
        "style": "luxury dark aesthetic cinematic photography, lone wolf rain silhouette, moody neon night city, high contrast 8k film look, no text, no watermark",
        "prompt_focus": "Brutally honest life truths, silent hustle mindset, discipline rules, and smart habits that wake people up instantly.",
        "tags": "#shorts #motivation #mindset #hindimotivation #success",
        "tone": "bold, raw, punchy motivational",
    },
}

_CACHED_TEXT_MODELS = None
_CACHED_IMG_MODELS = None
_YT_ACCESS_TOKEN = None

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

def discover_gemini_models(api_key):
    global _CACHED_TEXT_MODELS, _CACHED_IMG_MODELS
    if _CACHED_TEXT_MODELS is not None:
        return _CACHED_TEXT_MODELS, _CACHED_IMG_MODELS

    preferred = [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.8-flash",
        "gemini-3.0-flash-lite",
        "gemini-3.0-flash",
    ]
    normal_found, lite_found, other_found, img_found = [], [], [], []
    try:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" not in methods:
                continue
            nl = name.lower()
            if any(bad in nl for bad in ("tts", "audio", "embedding", "live", "2.5", "2.0", "1.5", "1.0")):
                continue
            if "image" in nl:
                if "omni" not in nl:
                    img_found.append(name)
            elif "flash" in nl:
                if "omni" in nl:
                    other_found.append(name)
                elif "lite" in nl:
                    lite_found.append(name)
                else:
                    normal_found.append(name)
        lite_found.sort(reverse=True)
        normal_found.sort(reverse=True)
        img_found.sort(reverse=True)
    except Exception as e:
        log(f"Model discovery note: {e}")

    ordered = []
    for m in preferred + lite_found + normal_found + other_found[:1]:
        if m not in ordered:
            ordered.append(m)

    _CACHED_TEXT_MODELS = ordered[:10]
    _CACHED_IMG_MODELS = img_found[:2]
    log(f"Gemini Text Models Queue: {_CACHED_TEXT_MODELS}")
    return _CACHED_TEXT_MODELS, _CACHED_IMG_MODELS

def generate_viral_script(niche_key, custom_topic, past_topics):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing! GitHub Secrets madhe GEMINI_API_KEY add kara.")

    prof = NICHE_PROFILES.get(niche_key, NICHE_PROFILES["dark_psychology_hindi"])
    avoid_list = ", ".join(past_topics[-25:]) if past_topics else "None"
    topic_rule = f'Use this exact topic: "{custom_topic}"' if custom_topic else f"Invent 1 FRESH, ultra-viral, scroll-stopping topic in this niche: {prof['prompt_focus']}"

    prompt = f"""You are India's #1 faceless YouTube Shorts & Instagram Reels scriptwriter (millions of views, 95%+ retention).
Niche: {prof['label']}
Tone: {prof['tone']}
{topic_rule}
NEVER repeat or overlap with these past topics: [{avoid_list}].

STRICT VIRAL SHORTS SCRIPT RULES:
1. Total video length MUST be 24 to 30 seconds -> write EXACTLY 6 tight scenes.
2. Scene 1 (0-3s) = MASSIVE PATTERN-INTERRUPT HOOK (shocking question or bold claim, zero "Hello dosto", zero intro!).
3. Scenes 2-5 = Fast escalating points/secrets (each scene 10 to 14 natural conversational Hindi words—short, punchy, dramatic!).
4. Scene 6 = Mind-blowing twist/payoff + 1 sharp comment bait question (e.g. "Kya aapke saath bhi aisa hua hai? Comment me batao!").
5. For each scene provide:
   - "narration_hindi": Natural spoken Hindi in Devanagari (for Indian Neural TTS; use punctuation for dramatic pauses).
   - "subtitle_hinglish": Exact same line in crisp Roman Hinglish (bold punchy words, NO emojis inside subtitles).
   - "image_prompt": Detailed vertical 9:16 visual scene description in English matching that exact line. Always incorporate visual mood: "{prof['style']}". Strictly NO text, NO words, NO letters in the image!
6. Also return:
   - "topic_slug": Short unique English topic name (3-6 words) for history tracking.
   - "top_banner": Ultra-short 3-5 word Hinglish curiosity hook banner (e.g. "JHOOTH PAKADNE KA 1 TRICK").
   - "yt_title": High-CTR Hinglish YouTube Shorts title (42-68 chars) + 1 emoji + #shorts.
   - "ig_caption": 2-line engaging Hinglish Instagram caption with a question.
   - "hashtags": 5 focused hashtags starting with {prof['tags']}.

Return ONLY valid JSON:
{{
  "topic_slug": "How To Spot A Liar Instantly",
  "top_banner": "JHOOTH PAKADNE KA SECRET",
  "yt_title": "Koi jhooth bol raha hai toh yeh 1 cheez dekho 😱 #shorts",
  "ig_caption": "99% log is psychology trick ko notice hi nahi karte! Kya aapne kabhi aisa dekha hai? 👇",
  "hashtags": "{prof['tags']}",
  "scenes": [
    {{
      "narration_hindi": "अगर कोई तुम्हारी आँखों में देखकर झूठ बोल रहा है, तो उसे तीन सेकंड में ऐसे पकड़ो।",
      "subtitle_hinglish": "Agar koi aankhon me dekh kar jhooth bole toh 3 second me pakdo",
      "image_prompt": "Close up of mysterious glowing human eyes in dark moody shadow, crimson and teal neon lighting, cinematic 3D digital art, vertical 9:16, no text"
    }}
  ]
}}"""

    text_models, _ = discover_gemini_models(api_key)
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.85, "responseMimeType": "application/json"},
    }).encode("utf-8")

    for model_name in text_models:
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
                        log(f"=== STEP 1: SCRIPT GENERATED ({model_name}) -> {obj.get('topic_slug')} ===")
                        return obj
        except urllib.error.HTTPError as e:
            log(f"Gemini script ({model_name}) HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:200]}")
            if e.code == 429:
                time.sleep(2)
        except Exception as e:
            log(f"Gemini script ({model_name}) error: {e}")

    raise RuntimeError("Gemini script generation failed on all models. Check GEMINI_API_KEY quota in AI Studio.")

def make_procedural_cinematic_bg(out_path, scene_idx, niche_key):
    W, H = 720, 1280
    palettes = {
        "dark_psychology_hindi": ((14, 6, 26), (175, 22, 58), (12, 130, 155)),
        "scary_mysteries_hindi": ((6, 12, 24), (22, 85, 130), (165, 88, 22)),
        "mindblowing_facts_hindi": ((8, 10, 32), (38, 120, 220), (155, 55, 210)),
        "mythology_secrets_hindi": ((24, 10, 6), (225, 135, 24), (165, 32, 24)),
        "desi_motivation_hindi": ((10, 10, 14), (200, 155, 45), (50, 70, 110)),
    }
    base_c, accent1, accent2 = palettes.get(niche_key, palettes["dark_psychology_hindi"])
    img = Image.new("RGB", (W, H), base_c)
    draw = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(scene_idx * 997 + int(time.time()) % 100)

    for _ in range(5):
        cx, cy = rng.randint(80, W - 80), rng.randint(180, H - 180)
        rad = rng.randint(180, 360)
        col = accent1 if rng.random() > 0.45 else accent2
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(*col, 95))

    img = img.filter(ImageFilter.GaussianBlur(radius=75))
    draw2 = ImageDraw.Draw(img, "RGBA")
    for _ in range(45):
        px, py = rng.randint(0, W), rng.randint(0, H)
        pr = rng.randint(2, 7)
        draw2.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(255, 255, 255, rng.randint(35, 115)))

    img.save(out_path, "JPEG", quality=92)
    return out_path

def crop_to_9_16(im, tw=720, th=1280):
    w, h = im.size
    target_ar = tw / th
    cur_ar = w / max(1, h)
    if cur_ar > target_ar:
        nw = int(round(h * target_ar))
        x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(round(w / target_ar))
        y0 = (h - nh) // 2
        im = im.crop((0, y0, w, y0 + nh))
    return im.resize((tw, th), Image.LANCZOS)

def generate_scene_image(prompt, out_path, scene_idx, niche_key):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    _, img_models = discover_gemini_models(api_key)

    for im_model in img_models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{im_model}:generateContent?key={api_key}"
            payload = json.dumps({
                "contents": [{"parts": [{"text": f"Create a vertical 9:16 portrait image: {prompt}. Strictly NO text, NO letters, NO watermark."}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []):
                idata = part.get("inlineData") or part.get("inline_data")
                if idata and idata.get("data"):
                    raw = base64.b64decode(idata["data"])
                    tmp = out_path + ".raw"
                    open(tmp, "wb").write(raw)
                    im = crop_to_9_16(Image.open(tmp).convert("RGB"), 720, 1280)
                    im.save(out_path, "JPEG", quality=92)
                    os.remove(tmp)
                    log(f"  -> Scene {scene_idx} visual OK (Gemini {im_model})")
                    return out_path
        except Exception as e:
            log(f"  -> Gemini image ({im_model}) note: {str(e)[:120]}")

    clean_p = urllib.parse.quote(f"{prompt}, vertical 9:16 cinematic frame, no text, no watermark"[:360])
    seed = random.randint(1000, 999999)
    for model_q in ("flux", "turbo"):
        try:
            p_url = f"https://image.pollinations.ai/prompt/{clean_p}?width=720&height=1280&nologo=true&seed={seed}&model={model_q}"
            r = requests.get(p_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=55)
            if r.status_code == 200 and len(r.content) > 15000 and "image" in r.headers.get("Content-Type", ""):
                tmp = out_path + ".raw"
                open(tmp, "wb").write(r.content)
                im = crop_to_9_16(Image.open(tmp).convert("RGB"), 720, 1280)
                im.save(out_path, "JPEG", quality=92)
                os.remove(tmp)
                log(f"  -> Scene {scene_idx} visual OK (Pollinations {model_q})")
                return out_path
        except Exception as e:
            log(f"  -> Pollinations ({model_q}) note: {str(e)[:100]}")

    log(f"  -> Scene {scene_idx} visual using cinematic dark backdrop fallback.")
    return make_procedural_cinematic_bg(out_path, scene_idx, niche_key)

def synth_voice_scene(text_hindi, voice_style, out_mp3):
    voice = "hi-IN-SwaraNeural" if "female" in voice_style else "hi-IN-MadhurNeural"
    rate = "+10%"
    pitch = "+0Hz" if "female" in voice_style else "-2Hz"
    try:
        import edge_tts
        async def _run():
            comm = edge_tts.Communicate(text_hindi, voice, rate=rate, pitch=pitch)
            await comm.save(out_mp3)
        asyncio.run(_run())
        if os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 500:
            return True
    except Exception as e:
        log(f"  -> edge-tts fallback note: {e}")
    from gtts import gTTS
    gTTS(text=text_hindi, lang="hi", slow=False).save(out_mp3)
    return os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 500

def read_pcm_mono(path, sr=44100):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    buf = array.array("h")
    if p.returncode == 0 and p.stdout:
        buf.frombytes(p.stdout[:len(p.stdout) - (len(p.stdout) % 2)])
    return buf

def build_mixed_voice_and_bgm(scene_audios, out_wav):
    sr = 44100
    full_voice = array.array("h")
    timings = []
    cur_t = 0.0

    for mp3 in scene_audios:
        pcm = read_pcm_mono(mp3, sr=sr)
        s0 = 0
        while s0 < len(pcm) and abs(pcm[s0]) < 220:
            s0 += 1
        s1 = len(pcm) - 1
        while s1 > s0 and abs(pcm[s1]) < 220:
            s1 -= 1
        trimmed = pcm[max(0, s0 - 1200):min(len(pcm), s1 + 3200)]
        if len(trimmed) < sr // 2:
            trimmed = pcm
        peak = max((abs(x) for x in trimmed), default=1) or 1
        gain = min(2.4, 25000.0 / peak)
        norm = array.array("h", [max(-30000, min(30000, int(x * gain))) for x in trimmed])
        seg = norm + array.array("h", [0] * int(sr * 0.14))
        dur = len(seg) / sr
        timings.append((cur_t, cur_t + dur, dur))
        full_voice.extend(seg)
        cur_t += dur

    total_s = len(full_voice)
    out_pcm = array.array("h", [0] * total_s)
    two_pi = 2.0 * math.pi
    for i in range(total_s):
        t = i / sr
        env = 0.55 + 0.45 * math.sin(two_pi * 0.45 * t)
        beat = max(0.0, math.sin(two_pi * 1.15 * t)) ** 6
        bgm = (math.sin(two_pi * 55.0 * t) * 1450.0 + math.sin(two_pi * 82.41 * t) * 750.0) * env + math.sin(two_pi * 45.0 * t) * 1100.0 * beat
        v = full_voice[i] + bgm
        out_pcm[i] = 32000 if v > 32000 else (-32000 if v < -32000 else int(v))

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_pcm.tobytes())
    return timings, total_s / sr

def fmt_ass_time(sec):
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = min(99, int(round((sec - int(sec)) * 100)))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def build_viral_ass_captions(scenes, timings, top_banner, watermark, out_ass):
    total_end = timings[-1][1] if timings else 25.0
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: PopYellow,DejaVu Sans,54,&H0000EAFF,&H00FFFFFF,&H00000000,&HAA000000,-1,0,0,0,100,100,0,0,1,5,3,2,36,36,340,1
Style: PopWhite,DejaVu Sans,54,&H00FFFFFF,&H0000EAFF,&H00000000,&HAA000000,-1,0,0,0,100,100,0,0,1,5,3,2,36,36,340,1
Style: TopBanner,DejaVu Sans,34,&H0000EAFF,&H00FFFFFF,&H00000000,&HB0000000,-1,0,0,0,100,100,1,0,3,10,0,8,30,30,115,1
Style: Watermark,DejaVu Sans,24,&H66FFFFFF,&H66FFFFFF,&H66000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,2,30,30,175,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if top_banner.strip():
        clean_b = top_banner.strip().upper().replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 2,0:00:00.00,{fmt_ass_time(total_end)},TopBanner,,0,0,0,,{clean_b}")
    if watermark.strip():
        clean_w = watermark.strip().replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 2,0:00:00.00,{fmt_ass_time(total_end)},Watermark,,0,0,0,,{clean_w}")

    chunk_idx = 0
    for sc, (t0, t1, dur) in zip(scenes, timings):
        txt = str(sc.get("subtitle_hinglish") or "").strip().replace("{", "(").replace("}", ")").replace("\n", " ")
        words = txt.split()
        if not words:
            continue
        chunks = [" ".join(words[i:i + 3]) for i in range(0, len(words), 3)]
        step = dur / max(1, len(chunks))
        for ci, ch in enumerate(chunks):
            cs = t0 + ci * step
            ce = min(t1, cs + step)
            style = "PopYellow" if (chunk_idx % 2 == 0) else "PopWhite"
            lines.append(f"Dialogue: 1,{fmt_ass_time(cs)},{fmt_ass_time(ce)},{style},,0,0,0,,{ch.upper()}")
            chunk_idx += 1

    open(out_ass, "w", encoding="utf-8").write(header + "\n".join(lines) + "\n")
    return out_ass

def render_ai_short(script_obj, niche_key, voice_style, watermark):
    scenes = script_obj["scenes"][:7]
    scene_imgs, scene_auds = [], []

    log(f"=== STEP 2: GENERATING {len(scenes)} AI SCENES & NEURAL HINDI VOICE ===")
    for i, sc in enumerate(scenes, 1):
        img_p = os.path.join(WORK_DIR, f"scene_{i}.jpg")
        aud_p = os.path.join(WORK_DIR, f"voice_{i}.mp3")
        generate_scene_image(sc.get("image_prompt", "dark cinematic mystery background"), img_p, i, niche_key)
        synth_voice_scene(sc.get("narration_hindi", ""), voice_style, aud_p)
        scene_imgs.append(img_p)
        scene_auds.append(aud_p)

    mix_wav = os.path.join(WORK_DIR, "master_audio.wav")
    timings, total_dur = build_mixed_voice_and_bgm(scene_auds, mix_wav)
    log(f"Master Voice + Suspense BGM mixed: {total_dur:.1f}s")

    ass_path = os.path.join(WORK_DIR, "captions.ass")
    build_viral_ass_captions(scenes, timings, script_obj.get("top_banner", ""), watermark, ass_path)

    log("=== STEP 3: ANIMATING SCENES (SMOOTH KEN BURNS MOTION) & COMPOSITING ===")
    clip_parts = []
    for i, (img_p, (_, _, dur)) in enumerate(zip(scene_imgs, timings), 1):
        part_mp4 = os.path.join(WORK_DIR, f"part_{i}.mp4")
        frames = max(30, int(round(dur * 30)))
        if i % 2 == 1:
            zp = f"zoompan=z='min(zoom+0.0014,1.18)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30"
        else:
            zp = f"zoompan=z='if(eq(on,1),1.16,max(1.0,zoom-0.0014))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=720x1280:fps=30"
        vf = f"scale=1080:1920:flags=lanczos,{zp},eq=contrast=1.08:saturation=1.14:brightness=-0.02,vignette=PI/4,format=yuv420p"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", img_p,
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            part_mp4
        ], check=True)
        clip_parts.append(part_mp4)

    concat_txt = os.path.join(WORK_DIR, "concat.txt")
    open(concat_txt, "w", encoding="utf-8").write("\n".join(f"file '{os.path.abspath(p)}'" for p in clip_parts) + "\n")

    slug = re.sub(r"[^a-zA-Z0-9]+", "_", script_obj.get("topic_slug", "ai_viral")).strip("_")[:32] or "ai_viral"
    out_mp4 = os.path.join(OUT_DIR, f"{slug}.mp4")

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", mix_wav,
        "-vf", f"ass={ass_path},format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "0",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
        out_mp4
    ], check=True)

    log(f"=== FINAL AI REEL READY: {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.1f} MB, {total_dur:.1f}s) ===")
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

# ================= AUTO UPLOAD ENGINE (YOUTUBE + INSTAGRAM) =================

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
    clean_t = (yt_title or "Mind Blowing Fact 😱").strip()
    title = f"{clean_t[:88].strip()} #shorts" if "#shorts" not in clean_t.lower() else clean_t[:98]
    tags_line = hashtags if "#shorts" in hashtags.lower() else f"#shorts {hashtags}"
    desc = f"{ig_caption.strip()}\n\n{tags_line}".strip()
    tag_list = [t.lstrip("#") for t in tags_line.split() if t.startswith("#")][:10] or ["shorts", "facts", "psychology"]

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
        vid_id = j.get("id", "")
        actual_priv = j.get("status", {}).get("privacyStatus", "")
        log(f"  -> YOUTUBE UPLOADED ({sched_note} | actual={actual_priv}): https://youtube.com/shorts/{vid_id}")
        if privacy == "public" and actual_priv == "private" and "publishAt" not in status_obj:
            log("  -> WARNING: Google locked API upload to PRIVATE (unverified OAuth app). Download from Artifacts & upload via YouTube App for public Shorts views!")
        return True
    log(f"  -> YOUTUBE UPLOAD ERROR ({up_r.status_code}): {up_r.text[:250]}")
    return False

def host_temp_public_mp4(mp4_path):
    hosts = [
        ("litterbox", "https://litterbox.catbox.moe/resources/internals/api.php", {"reqtype": "fileupload", "time": "1h"}, "fileToUpload"),
        ("tmpfiles", "https://tmpfiles.org/api/v1/upload", {}, "file"),
    ]
    for name, url, data, field in hosts:
        try:
            with open(mp4_path, "rb") as fh:
                r = requests.post(url, data=data, files={field: (os.path.basename(mp4_path), fh, "video/mp4")}, timeout=180)
            if name == "litterbox" and r.status_code == 200 and r.text.strip().startswith("https://"):
                return r.text.strip()
            if name == "tmpfiles" and r.status_code == 200:
                raw_u = r.json().get("data", {}).get("url", "")
                if raw_u:
                    return raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
        except Exception as e:
            log(f"  -> Temp host ({name}) note: {e}")
    return None

def upload_to_instagram(mp4_path, ig_caption, hashtags):
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    if not (token and ig_id):
        log("  -> INSTAGRAM SKIPPED: IG secrets missing.")
        return False
    pub_url = host_temp_public_mp4(mp4_path)
    if not pub_url:
        log("  -> INSTAGRAM ERROR: Temp hosting failed.")
        return False
    host = "https://graph.facebook.com/v22.0" if token.startswith("EAA") else "https://graph.instagram.com/v22.0"
    cap = f"{ig_caption.strip()}\n\n{hashtags}".strip()[:2100]
    cr = requests.post(
        f"{host}/{ig_id}/media",
        data={"media_type": "REELS", "video_url": pub_url, "caption": cap, "share_to_feed": "true", "access_token": token},
        timeout=60,
    )
    if cr.status_code != 200 or "id" not in cr.json():
        log(f"  -> INSTAGRAM CONTAINER ERROR ({cr.status_code}): {cr.text[:300]}")
        return False
    cid = cr.json()["id"]
    log(f"  -> Instagram container created ({cid}). Processing...")
    status = "IN_PROGRESS"
    for _ in range(40):
        time.sleep(5)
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
    yt_t = script_obj.get("yt_title", "Mind Blowing Fact 😱 #shorts")
    ig_c = script_obj.get("ig_caption", yt_t)
    tags = script_obj.get("hashtags", "#shorts #psychology #hindifacts #viral")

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
    custom_topic = os.environ.get("CUSTOM_TOPIC", "").strip()
    voice_style = (os.environ.get("VOICE_STYLE", "") or "male_deep_viral").strip().lower()
    watermark = os.environ.get("WATERMARK", "").strip()
    upload_mode = (os.environ.get("AUTO_UPLOAD", "") or "both_public").strip().lower()
    upload_time_mode = (os.environ.get("UPLOAD_TIME", "") or ("auto_viral_ist" if is_sched else "immediate")).strip().lower()

    hist = load_history()
    script_obj = generate_viral_script(niche, custom_topic, hist.get("topics", []))
    out_mp4 = render_ai_short(script_obj, niche, voice_style, watermark)
    handle_auto_upload(out_mp4, script_obj, upload_mode, upload_time_mode)

    slug = str(script_obj.get("topic_slug", "")).strip()
    if slug and slug not in hist["topics"]:
        hist["topics"].append(slug)
        save_history(hist)
        log(f"Saved '{slug}' to {HISTORY_FILE} (never repeats!).")

    log("=== 100% AI VIRAL AUTO-PILOT COMPLETE! ===")

if __name__ == "__main__":
    main()
