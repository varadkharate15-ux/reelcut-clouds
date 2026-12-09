import os, re, glob, json, math, time, datetime, wave, array, base64, asyncio, subprocess, urllib.request, urllib.error
import requests
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "exports"
EMOJI_CACHE = "emoji_cache"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(EMOJI_CACHE, exist_ok=True)

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
VIRAL_SLOTS_IST = [
    (9, 2, "Morning Scroll Peak (9:02 AM IST)"),
    (13, 2, "Afternoon Lunch Peak (1:02 PM IST)"),
    (18, 2, "Evening Break Peak (6:02 PM IST)"),
    (20, 2, "Prime Viral Peak #1 (8:02 PM IST)"),
    (21, 32, "Dinner & Night Binge Peak (9:32 PM IST)"),
]

_CACHED_MODELS = None
_YT_ACCESS_TOKEN = None

def parse_ts(t):
    t = str(t).strip()
    if t.replace(".", "", 1).isdigit():
        return float(t)
    p = [float(x) for x in t.split(":")]
    return p[0]*3600 + p[1]*60 + p[2] if len(p) == 3 else (p[0]*60 + p[1] if len(p) == 2 else p[0])

def fmt_ts(sec):
    sec = max(0, int(round(sec)))
    return f"{sec // 60:02d}:{sec % 60:02d}"

def fmt_ass_time(sec):
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = min(99, int(round((sec - int(sec)) * 100)))
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def parse_tg_url(url):
    clean = url.strip().split("?", 1)[0].rstrip("/")
    m_priv = re.search(r"(?:t\.me|telegram\.me)/c/(\d+)(?:/\d+)?/(\d+)$", clean)
    if m_priv:
        return int("-100" + m_priv.group(1)), int(m_priv.group(2)), True
    m_pub = re.search(r"(?:t\.me|telegram\.me)/(?:s/)?([A-Za-z0-9_]{3,})(?:/\d+)?/(\d+)$", clean)
    if m_pub:
        return m_pub.group(1), int(m_pub.group(2)), False
    raise RuntimeError("Invalid Telegram link. Post var Copy Link dabun link taka (e.g. https://t.me/channelname/123).")

def download_telegram(url, out):
    api_id = os.environ.get("TG_API_ID", "").strip()
    api_hash = os.environ.get("TG_API_HASH", "").strip()
    bot_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    session_str = os.environ.get("TG_SESSION", "").strip()
    if not (api_id and api_hash):
        raise RuntimeError("TG_API_ID ani TG_API_HASH missing! GitHub Secrets madhe add kara.")
    if not (bot_token or session_str):
        raise RuntimeError("TG_BOT_TOKEN missing! GitHub Secrets madhe TG_BOT_TOKEN add kara.")
    chat_ref, msg_id, is_private = parse_tg_url(url)
    from telethon import TelegramClient
    from telethon.sessions import StringSession, MemorySession

    async def _dl():
        if bot_token:
            if is_private:
                raise RuntimeError("Bot mode madhe private /c/ link chalat nahi. Random Public storage channel link vapra.")
            client = TelegramClient(MemorySession(), int(api_id), api_hash)
            await client.start(bot_token=bot_token)
            try:
                entity = await client.get_entity(chat_ref)
                msg = await client.get_messages(entity, ids=msg_id)
                if not msg or not msg.media:
                    raise RuntimeError("Video sapadla nahi! Bot tya channel madhe Admin aahe ka te check kara.")
                print(f"Downloading via Bot from @{chat_ref} (msg {msg_id})...")
                await client.download_media(msg, file=out)
            finally:
                await client.disconnect()
        else:
            async with TelegramClient(StringSession(session_str), int(api_id), api_hash) as client:
                if is_private:
                    await client.get_dialogs()
                try:
                    msg = await client.get_messages(chat_ref, ids=msg_id)
                except ValueError:
                    await client.get_dialogs()
                    msg = await client.get_messages(chat_ref, ids=msg_id)
                if not msg or not msg.media:
                    raise RuntimeError("Telegram post madhe video sapadla nahi.")
                print(f"Downloading via Session from {chat_ref} (msg {msg_id})...")
                await client.download_media(msg, file=out)

    asyncio.run(_dl())

def download_source(url):
    out, url = "source.mp4", url.strip()
    if os.path.isfile(out):
        os.remove(out)
    if "t.me/" in url or "telegram.me/" in url:
        download_telegram(url, out)
    elif "drive.google.com" in url:
        subprocess.run(["gdown", "--fuzzy", "-O", out, url], check=True)
    elif "youtu.be" in url or "youtube.com" in url:
        ck = os.environ.get("YT_COOKIES", "").strip()
        cargs = []
        if ck:
            open("cookies.txt", "w", encoding="utf-8").write(ck)
            cargs = ["--cookies", "cookies.txt"]
        cmd = ["yt-dlp", "--no-playlist", "--no-warnings", "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", "--merge-output-format", "mp4", *cargs, "-o", out, url]
        if subprocess.run(cmd).returncode != 0 or not os.path.isfile(out):
            subprocess.run(["yt-dlp", "--no-playlist", "--no-warnings", "-f", "best[ext=mp4]/best", *cargs, "-o", out, url], check=True)
    else:
        subprocess.run(["curl", "-fsSL", "-L", "-o", out, url], check=True)
    if not os.path.isfile(out) or os.path.getsize(out) < 50000:
        raise RuntimeError("Video download failed.")
    return out

def probe_info(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", src], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v_st = next(s for s in d["streams"] if s.get("codec_type") == "video")
    has_audio = any(s.get("codec_type") == "audio" for s in d["streams"])
    dur = float(d.get("format", {}).get("duration") or v_st.get("duration") or 0)
    return int(v_st["width"]), int(v_st["height"]), dur, has_audio

def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0

def analyze_audio(src, step=0.25):
    sr = 8000
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    if p.returncode != 0 or not p.stdout:
        return []
    samples = array.array("h")
    samples.frombytes(p.stdout[:len(p.stdout) - (len(p.stdout) % 2)])
    win = int(sr * step)
    energies = []
    for i in range(0, len(samples), win):
        chunk = samples[i:i + win:4]
        if not chunk:
            break
        energies.append(math.sqrt(sum(s*s for s in chunk) / len(chunk)))
    return energies

def detect_scene_cuts(src):
    try:
        p = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", src, "-vf", "fps=2,scale=160:90,select='gt(scene,0.32)',showinfo", "-f", "null", "-"],
            capture_output=True, text=True, timeout=180
        )
        cuts = sorted({float(m) for m in re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", p.stderr)})
        print(f"Detected {len(cuts)} visual scene cuts.")
        return cuts
    except Exception:
        return []

def extract_mp3(src, out_mp3, st=None, dur=None, bitrate="24k"):
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if st is not None:
        cmd += ["-ss", f"{st:.2f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.2f}"]
    cmd += ["-i", src, "-vn", "-ac", "1", "-ar", "16000", "-b:a", bitrate, out_mp3]
    subprocess.run(cmd, check=True)
    return out_mp3

def upload_gemini_file(api_key, filepath, mime_type="audio/mp3"):
    data = open(filepath, "rb").read()
    init_req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/upload/v1beta/files?key={api_key}",
        data=json.dumps({"file": {"display_name": os.path.basename(filepath)}}).encode("utf-8"),
        headers={
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(len(data)),
            "X-Goog-Upload-Header-Content-Type": mime_type,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(init_req, timeout=60) as resp:
        upload_url = resp.headers.get("x-goog-upload-url") or resp.headers.get("X-Goog-Upload-URL")
    up_req = urllib.request.Request(
        upload_url,
        data=data,
        headers={
            "Content-Length": str(len(data)),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize",
        },
    )
    with urllib.request.urlopen(up_req, timeout=120) as resp:
        info = json.loads(resp.read().decode("utf-8"))
    return info["file"]["uri"]

def get_gemini_models(api_key):
    global _CACHED_MODELS
    if _CACHED_MODELS is not None:
        return _CACHED_MODELS
    models = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    try:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        discovered = []
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and "flash" in name.lower() and "tts" not in name.lower() and "image" not in name.lower():
                if name not in models:
                    discovered.append(name)
        discovered.sort(reverse=True)
        models.extend(discovered[:3])
    except Exception:
        pass
    _CACHED_MODELS = models
    return models

def call_gemini_with_audio(mp3_path, prompt, temperature=0.6):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI NOTE: GEMINI_API_KEY secret is empty or not passed in reelcut.yml!")
        return None
    fsize = os.path.getsize(mp3_path)
    if fsize <= 13 * 1024 * 1024:
        b64 = base64.b64encode(open(mp3_path, "rb").read()).decode("ascii")
        audio_part = {"inline_data": {"mime_type": "audio/mp3", "data": b64}}
    else:
        print(f"Uploading large audio ({fsize // 1024 // 1024} MB) to Gemini Files API...")
        uri = upload_gemini_file(api_key, mp3_path, "audio/mp3")
        audio_part = {"file_data": {"mime_type": "audio/mp3", "file_uri": uri}}

    payload = json.dumps({
        "contents": [{"parts": [audio_part, {"text": prompt}]}],
        "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"}
    }).encode("utf-8")

    for model_name in get_gemini_models(api_key):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"(\[.*\]|\{.*\})", txt, re.S)
                if m:
                    print(f"Gemini Audio AI ({model_name}) succeeded!")
                    return json.loads(m.group(1))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")[:250]
            print(f"Gemini ({model_name}) HTTP {e.code}: {err_body}")
        except Exception as e:
            print(f"Gemini ({model_name}) error: {e}")
    return None

def ai_analyze_episode_audio(src, total_dur, clip_type, plen, max_cnt, dynamic_only):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("=== AI STATUS: GEMINI_API_KEY NOT SET -> USING LOCAL ENGINE ===")
        return None
    print("=== AI STATUS: GEMINI DIRECT AUDIO ANALYSIS STARTED ===")
    mp3_path = "episode_ai.mp3"
    extract_mp3(src, mp3_path, bitrate="24k")
    mb = os.path.getsize(mp3_path) / (1024 * 1024)
    print(f"Extracted compact episode audio ({mb:.1f} MB). Sending to Gemini AI to listen...")

    target_count = f"best 4 to {min(12, max_cnt)} strongest viral scenes" if dynamic_only else f"exact {max_cnt} best scenes"
    min_len = max(25, int(plen * 0.72))
    max_len = min(130, int(plen * 1.25))

    prompt = f"""You are an elite Indian Instagram Reels & YouTube Shorts editor.
Listen carefully to the FULL audio of this video (total duration {fmt_ts(total_dur)} / {int(total_dur)} seconds).
First AUTO-DETECT the spoken language (Hindi, English, Marathi, Tamil, Telugu, Malayalam, Kannada, Punjabi, Korean, Japanese, etc.). Understand every dialogue, emotion, joke, shock moment, and punchline.

Pick the {target_count} for clip style: "{clip_type}".

STRICT EDITING RULES:
1. Each clip MUST be {min_len}s to {max_len}s long and form a COMPLETE mini-story (Hook -> Buildup -> Payoff/Punchline).
2. Start right at the clean start of a dialogue/scene (NEVER mid-sentence). End 1.5-2 seconds AFTER the punchline/reaction finishes.
3. Skip intro songs and outro recaps. Zero overlap between clips.
4. Style focus:
   - viral_hook / teaser_hook: instant curiosity/chaos in first 3s + hilarious or shocking payoff at the end.
   - comedy: funniest banter, misunderstandings, loudest comedy beats.
   - punchline: sharp savage comeback, roast, or sudden twist at the end.
   - serious: emotional, heartwarming, or deep life-lesson moment.
5. Also pick "teaser_start" (MM:SS timestamp INSIDE that clip where the single funniest/most shocking 2.5s moment occurs).
6. BESPOKE CAPTION & HASHTAGS RULE:
   - Analyze THAT EXACT CLIP's dialogues/characters and write 1 ultra-catchy Hinglish top caption (5 to 9 words + 1-2 matching emojis).
   - Also return 5 relevant trending hashtags in "hashtags" (e.g. "#reels #shorts #viral #comedy #trending").
   - NEVER use generic fillers like "Yeh scene dekh kar hasi nahi rukegi" or "End tak dekho asli maza wahi hai".

Return ONLY a JSON object:
{{"detected_language": "Hindi", "clips": [{{"start": "03:18", "end": "04:04", "teaser_start": "03:58", "caption": "Bhide ke ghar ke bahar goni me kya nikla 😱😂", "hashtags": "#reels #shorts #comedy #viral #trending"}}]}}"""

    res = call_gemini_with_audio(mp3_path, prompt)
    if os.path.isfile(mp3_path):
        os.remove(mp3_path)

    if isinstance(res, dict):
        det_lang = str(res.get("detected_language", "Unknown")).strip()
        print(f"=== AUTO-DETECTED VIDEO LANGUAGE: {det_lang} ===")
        items = res.get("clips", [])
    elif isinstance(res, list):
        items = res
    else:
        return None

    picked = []
    for item in items:
        try:
            st = max(0.0, parse_ts(item["start"]))
            en = min(total_dur, parse_ts(item["end"]))
            if en - st < 15.0 or en - st > 150.0:
                continue
            if any(not (en <= p[0] + 2.0 or st >= p[1] - 2.0) for p in picked):
                continue
            ts = None
            if clip_type == "teaser_hook":
                raw_ts = parse_ts(item.get("teaser_start")) if item.get("teaser_start") else (en - 6.0)
                ts = min(max(st + 4.0, raw_ts), max(st + 4.0, en - 3.0))
            cap = " ".join(str(item.get("caption", "")).split())
            tags = " ".join(str(item.get("hashtags", "")).split()) or "#shorts #reels #viral #trending"
            picked.append((st, en, ts, cap, tags))
        except Exception:
            continue

    picked.sort(key=lambda x: x[0])
    picked = picked[:max_cnt]
    if picked:
        print(f"=== GEMINI AI SELECTED {len(picked)} CLIPS WITH SCENE-SPECIFIC CAPTIONS ===")
        return picked
    return None

def ai_caption_from_clip_audio(src, st, en, clip_type, used_captions):
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        return None
    tmp_mp3 = "clip_ai.mp3"
    try:
        extract_mp3(src, tmp_mp3, st=st, dur=min(90.0, max(5.0, en - st)), bitrate="24k")
        prompt = f"""Auto-detect the spoken language of this short video clip audio and understand every dialogue.
Write 1 viral Indian Instagram Reel top hook caption in Hinglish (5-9 words + 1-2 fitting emojis) for style "{clip_type}".
Rules:
- Directly match the exact characters, dialogue, or twist heard in THIS clip.
- Build curiosity without spoiling the ending.
- NEVER use generic lines like "End tak dekho" or repeat these: {list(used_captions)[-8:]}.
Return ONLY JSON: {{"detected_language": "...", "caption": "..."}}"""
        res = call_gemini_with_audio(tmp_mp3, prompt)
        if isinstance(res, dict) and str(res.get("caption", "")).strip():
            return " ".join(str(res["caption"]).split())
    except Exception as e:
        print(f"Per-clip AI caption note: {e}")
    finally:
        if os.path.isfile(tmp_mp3):
            os.remove(tmp_mp3)
    return None

def ai_detect_and_translate_clip(clip_mp4, clip_dur):
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        print("TRANSLATE SKIPPED: GEMINI_API_KEY missing!")
        return None
    tmp_mp3 = "clip_tr.mp3"
    try:
        extract_mp3(clip_mp4, tmp_mp3, bitrate="32k")
        prompt = f"""Listen carefully to this {clip_dur:.1f}-second video clip audio.
1. AUTO-DETECT the primary spoken language (English, Tamil, Telugu, Malayalam, Kannada, Marathi, Gujarati, Punjabi, Bengali, Japanese, Korean, Spanish, Hindi, etc.).
2. Set "is_already_hindi" to true ONLY if the spoken audio is already predominantly Hindi/Hinglish. Otherwise false.
3. Transcribe and translate EVERY spoken dialogue segment into natural, conversational, punchy Hindi (how Indians actually speak in real life / Reels — preserve comedy timing, slang, emotion; NEVER robotic literal translation!).
4. Keep each segment concise so Hindi voice dubbing fits cleanly in time without rushing.
5. For each segment provide: "start" (float sec), "end" (float sec), "gender" ("male" or "female"), "hindi" (Devanagari), "hinglish" (clean Roman Hinglish).

Return ONLY valid JSON:
{{"detected_language": "English", "is_already_hindi": false, "segments": [{{"start": 0.4, "end": 3.2, "gender": "male", "hindi": "भाई, यह क्या कर दिया तुमने?", "hinglish": "Bhai, yeh kya kar diya tumne?"}}]}}"""
        res = call_gemini_with_audio(tmp_mp3, prompt, temperature=0.35)
        if isinstance(res, dict) and isinstance(res.get("segments"), list):
            return res
    except Exception as e:
        print(f"Translate AI error: {e}")
    finally:
        if os.path.isfile(tmp_mp3):
            os.remove(tmp_mp3)
    return None

def synth_hindi_tts(text, gender, out_mp3):
    voice = "hi-IN-SwaraNeural" if str(gender).lower().startswith("f") else "hi-IN-MadhurNeural"
    try:
        import edge_tts
        async def _run():
            comm = edge_tts.Communicate(text, voice, rate="+4%")
            await comm.save(out_mp3)
        asyncio.run(_run())
        if os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 300:
            return True
    except Exception as e:
        print(f"edge-tts fallback ({e})")
    try:
        from gtts import gTTS
        gTTS(text=text, lang="hi", slow=False).save(out_mp3)
        return os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 300
    except Exception as e:
        print(f"TTS failed for segment: {e}")
        return False

def read_pcm_mono(path, sr=44100, atempo=None):
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", path, "-vn"]
    if atempo and atempo > 1.01:
        filters = []
        r = atempo
        while r > 2.0:
            filters.append("atempo=2.0")
            r /= 2.0
        filters.append(f"atempo={r:.3f}")
        cmd += ["-af", ",".join(filters)]
    cmd += ["-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or not p.stdout:
        return array.array("h")
    buf = array.array("h")
    buf.frombytes(p.stdout[:len(p.stdout) - (len(p.stdout) % 2)])
    return buf

def mix_dub_audio(clip_mp4, segments, clip_dur, out_wav):
    sr = 44100
    orig = read_pcm_mono(clip_mp4, sr=sr)
    total_s = max(len(orig), int(clip_dur * sr))
    if len(orig) < total_s:
        orig.extend([0] * (total_s - len(orig)))

    dub_f = array.array("f", [0.0] * total_s)
    active_spans, clean_segs = [], []
    for s in segments:
        txt = str(s.get("hindi", "")).strip()
        if not txt:
            continue
        st = max(0.0, min(clip_dur - 0.2, parse_ts(s.get("start", 0))))
        en = max(st + 0.4, min(clip_dur, parse_ts(s.get("end", st + 2.0))))
        clean_segs.append((st, en, txt, s.get("gender", "male")))
    clean_segs.sort(key=lambda x: x[0])

    last_end_s = 0
    for idx, (st, en, txt, gender) in enumerate(clean_segs):
        tmp_tts = f"tmp_tts_{idx}.mp3"
        if not synth_hindi_tts(txt, gender, tmp_tts):
            continue
        tts_dur = probe_duration(tmp_tts)
        next_st = clean_segs[idx + 1][0] if idx + 1 < len(clean_segs) else clip_dur
        slot = max(0.45, max(en - st, min(next_st - st - 0.06, (en - st) + 0.8)))
        atempo = min(1.42, tts_dur / max(0.35, slot)) if (tts_dur > slot and tts_dur > 0.2) else None
        pcm = read_pcm_mono(tmp_tts, sr=sr, atempo=atempo)
        if os.path.isfile(tmp_tts):
            os.remove(tmp_tts)
        if not pcm:
            continue
        peak = max(abs(x) for x in pcm) or 1
        gain = min(2.2, 26000.0 / peak)
        place_s = max(int(st * sr), last_end_s + int(0.04 * sr))
        if place_s >= total_s:
            break
        end_s = min(total_s, place_s + len(pcm))
        for k in range(end_s - place_s):
            dub_f[place_s + k] += pcm[k] * gain
        active_spans.append((place_s, end_s))
        last_end_s = end_s

    if not active_spans:
        return False

    block = 441
    n_blocks = (total_s + block - 1) // block
    duck = [0.58] * n_blocks
    for s0, s1 in active_spans:
        for b in range(max(0, (s0 // block) - 12), min(n_blocks, (s1 // block) + 12)):
            duck[b] = 0.09
    for _ in range(3):
        sm = duck[:]
        for b in range(1, n_blocks - 1):
            sm[b] = (duck[b - 1] + duck[b] * 2.0 + duck[b + 1]) * 0.25
        duck = sm

    out_pcm = array.array("h", [0] * total_s)
    for i in range(total_s):
        v = orig[i] * duck[i // block] + dub_f[i]
        out_pcm[i] = 32000 if v > 32000.0 else (-32000 if v < -32000.0 else int(v))

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_pcm.tobytes())
    return True

def wrap_sub_line(text, max_chars=34):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if len(t) > max_chars and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return r"\N".join(lines[:2])

def build_ass_subtitles(segments, W, H, box_y, box_h, frame_style, use_hinglish, out_ass):
    sc = W / 720.0
    font_size = int(round(36 * sc))
    font_name = "DejaVu Sans" if use_hinglish else "Noto Sans Devanagari"
    margin_v = int(round(210 * sc)) if frame_style.startswith("9:16") else max(int(round(80 * sc)), (H - (box_y + box_h)) + int(round(22 * sc)))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},&H0000FFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,3,2,2,36,36,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev_lines = []
    for s in segments:
        raw_txt = str(s.get("hinglish" if use_hinglish else "hindi") or s.get("hindi") or "").strip()
        if not raw_txt:
            continue
        clean_txt = raw_txt.replace("{", "(").replace("}", ")").replace("\n", " ")
        st = max(0.0, parse_ts(s.get("start", 0)))
        en = max(st + 0.5, parse_ts(s.get("end", st + 2.0)))
        wrapped = wrap_sub_line(clean_txt, max_chars=30 if use_hinglish else 34)
        ev_lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},Default,,0,0,0,,{wrapped}")

    if not ev_lines:
        return False
    open(out_ass, "w", encoding="utf-8").write(header + "\n".join(ev_lines) + "\n")
    return True

def apply_hindi_translation(clip_mp4, mode, W, H, box_y, box_h, frame_style):
    if mode == "off":
        return
    clip_dur = probe_duration(clip_mp4)
    if clip_dur < 1.0:
        return
    tr = ai_detect_and_translate_clip(clip_mp4, clip_dur)
    if not tr:
        return

    det_lang = str(tr.get("detected_language", "Unknown")).strip()
    is_hindi = bool(tr.get("is_already_hindi", False))
    segments = tr.get("segments", [])
    print(f"  -> Auto-Detected Language: {det_lang} (already_hindi={is_hindi}) | Segments: {len(segments)}")
    if not segments:
        return

    want_dub = mode in ("dub_hindi_auto", "dub_and_sub_hindi", "dub_and_sub_hinglish")
    want_sub = mode in ("dub_and_sub_hindi", "dub_and_sub_hinglish", "sub_hindi_only", "sub_hinglish_only")
    use_hinglish = "hinglish" in mode

    if want_dub and is_hindi:
        print("  -> Audio is already Hindi! Keeping original Hindi voice (skipping AI dub).")
        want_dub = False

    dub_wav, ass_file = "tmp_dub_mix.wav", "tmp_subs.ass"
    has_dub = mix_dub_audio(clip_mp4, segments, clip_dur, dub_wav) if want_dub else False
    has_sub = build_ass_subtitles(segments, W, H, box_y, box_h, frame_style, use_hinglish, ass_file) if want_sub else False
    if not (has_dub or has_sub):
        return

    tmp_out = clip_mp4 + ".tr.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", clip_mp4]
    if has_dub:
        cmd += ["-i", dub_wav]
    if has_sub:
        cmd += ["-vf", f"ass={ass_file},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-threads", "0"]
    else:
        cmd += ["-c:v", "copy"]
    if has_dub:
        cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "128k", "-shortest"]
    else:
        cmd += ["-map", "0:v:0", "-map", "0:a?", "-c:a", "copy"]
    cmd += ["-movflags", "+faststart", tmp_out]
    subprocess.run(cmd, check=True)
    os.replace(tmp_out, clip_mp4)
    for f in (dub_wav, ass_file):
        if os.path.isfile(f):
            os.remove(f)
    tags = (["Hindi AI Dub"] if has_dub else []) + (["Hinglish Subs" if use_hinglish else "Hindi Subs"] if has_sub else [])
    print(f"  -> Applied: {' + '.join(tags)} [{det_lang} -> Hindi]")

# ================= BEST VIRAL TIME SCHEDULER (IST) =================

def get_target_viral_time_ist(upload_time_mode, clip_idx=1):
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
        base = now_ist.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if base <= now_ist + datetime.timedelta(minutes=2):
            base += datetime.timedelta(days=1)
        target = base + datetime.timedelta(minutes=90 * (clip_idx - 1))
        return target, f"{label} -> {target.strftime('%d %b %I:%M %p IST')}"

    upcoming = []
    for day_offset in (0, 1, 2):
        day_dt = now_ist + datetime.timedelta(days=day_offset)
        for hh, mm, label in VIRAL_SLOTS_IST:
            cand = day_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand > now_ist + datetime.timedelta(minutes=3):
                upcoming.append((cand, label))
    upcoming.sort(key=lambda x: x[0])
    pick_idx = min(len(upcoming) - 1, max(0, clip_idx - 1))
    target, label = upcoming[pick_idx]
    return target, f"Auto Viral Slot: {label} -> {target.strftime('%d %b %I:%M %p IST')}"

def wait_until_viral_slot(target_ist, max_wait_sec=18000):
    if target_ist is None:
        return
    now_ist = datetime.datetime.now(IST)
    wait_sec = (target_ist - now_ist).total_seconds()
    if wait_sec <= 5:
        return
    if wait_sec > max_wait_sec:
        print(f"  -> NOTE: Target slot ({target_ist.strftime('%d %b %I:%M %p IST')}) is >5h away; capping wait to 5h so GitHub runner stays within limit.")
        wait_sec = max_wait_sec
    mins = int(round(wait_sec / 60))
    print(f"  -> VIRAL TIME HOLD: Waiting {mins} min(s) until {target_ist.strftime('%I:%M %p IST')} for peak reach...")
    deadline = time.time() + wait_sec
    while True:
        rem = deadline - time.time()
        if rem <= 0:
            break
        step = min(600, rem)
        time.sleep(step)
        rem_after = deadline - time.time()
        if rem_after > 30:
            cur_ist = datetime.datetime.now(IST).strftime("%I:%M %p IST")
            print(f"     [Viral Timer] Current: {cur_ist} | Uploading in {int(round(rem_after / 60))} min(s)...")

# ================= AUTO UPLOAD ENGINE (YOUTUBE + INSTAGRAM) =================

def get_youtube_access_token():
    global _YT_ACCESS_TOKEN
    if _YT_ACCESS_TOKEN:
        return _YT_ACCESS_TOKEN
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    csec = os.environ.get("YT_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        print("  -> YOUTUBE UPLOAD SKIPPED: YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN secret missing!")
        return None
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": rtok,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if r.status_code != 200:
        print(f"  -> YOUTUBE AUTH ERROR ({r.status_code}): {r.text[:250]}")
        return None
    _YT_ACCESS_TOKEN = r.json().get("access_token")
    return _YT_ACCESS_TOKEN

def upload_to_youtube(mp4_path, caption, hashtags, privacy="public", publish_at_ist=None):
    token = get_youtube_access_token()
    if not token:
        return False
    clean_title = (caption.strip() or "Viral Moment 🔥")
    if "#shorts" not in clean_title.lower():
        base_t = clean_title[:88].strip()
        title = f"{base_t} #shorts"
    else:
        title = clean_title[:98]
    tags_line = hashtags if "#shorts" in hashtags.lower() else f"#shorts {hashtags}"
    desc = f"{clean_title}\n\n{tags_line}".strip()
    tag_list = [t.lstrip("#") for t in tags_line.split() if t.startswith("#")][:12] or ["shorts", "viral", "reels"]

    status_obj = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": False,
    }
    sched_note = privacy
    if publish_at_ist is not None and privacy == "public":
        now_ist = datetime.datetime.now(IST)
        if (publish_at_ist - now_ist).total_seconds() >= 1140:
            iso_utc = publish_at_ist.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            status_obj["privacyStatus"] = "private"
            status_obj["publishAt"] = iso_utc
            sched_note = f"scheduled for {publish_at_ist.strftime('%d %b %I:%M %p IST')}"

    meta = {
        "snippet": {
            "title": title,
            "description": desc,
            "tags": tag_list,
            "categoryId": "24",
        },
        "status": status_obj,
    }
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
        print(f"  -> YOUTUBE INIT ERROR ({init_r.status_code}): {init_r.text[:250]}")
        return False
    upload_url = init_r.headers.get("Location")
    if not upload_url:
        print("  -> YOUTUBE ERROR: No resumable upload URL returned.")
        return False
    with open(mp4_path, "rb") as fh:
        up_r = requests.put(
            upload_url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "video/mp4",
                "Content-Length": str(fsize),
            },
            data=fh,
            timeout=300,
        )
    if up_r.status_code in (200, 201):
        vid_id = up_r.json().get("id", "")
        print(f"  -> YOUTUBE UPLOADED ({sched_note}): https://youtube.com/shorts/{vid_id}")
        return True
    print(f"  -> YOUTUBE UPLOAD ERROR ({up_r.status_code}): {up_r.text[:250]}")
    return False

def host_temp_public_mp4(mp4_path):
    try:
        with open(mp4_path, "rb") as fh:
            r = requests.post(
                "https://litterbox.catbox.moe/resources/internals/api.php",
                data={"reqtype": "fileupload", "time": "1h"},
                files={"fileToUpload": (os.path.basename(mp4_path), fh, "video/mp4")},
                timeout=180,
            )
        url = r.text.strip()
        if r.status_code == 200 and url.startswith("https://"):
            return url
    except Exception as e:
        print(f"  -> Temp host 1 note: {e}")
    try:
        with open(mp4_path, "rb") as fh:
            r = requests.post(
                "https://tmpfiles.org/api/v1/upload",
                files={"file": (os.path.basename(mp4_path), fh, "video/mp4")},
                timeout=180,
            )
        j = r.json()
        raw_u = j.get("data", {}).get("url", "")
        if raw_u:
            return raw_u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
    except Exception as e:
        print(f"  -> Temp host 2 note: {e}")
    return None

def upload_to_instagram(mp4_path, caption, hashtags):
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    if not (token and ig_id):
        print("  -> INSTAGRAM UPLOAD SKIPPED: IG_ACCESS_TOKEN / IG_USER_ID secret missing!")
        return False

    pub_url = host_temp_public_mp4(mp4_path)
    if not pub_url:
        print("  -> INSTAGRAM ERROR: Could not stage temporary HTTPS URL for Meta servers.")
        return False

    host = "https://graph.facebook.com/v25.0" if token.startswith("EAA") else "https://graph.instagram.com/v25.0"
    ig_cap = f"{caption.strip()}\n\n{hashtags}".strip()[:2100]

    cr = requests.post(
        f"{host}/{ig_id}/media",
        data={
            "media_type": "REELS",
            "video_url": pub_url,
            "caption": ig_cap,
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=60,
    )
    if cr.status_code != 200 or "id" not in cr.json():
        print(f"  -> INSTAGRAM CONTAINER ERROR ({cr.status_code}): {cr.text[:250]}")
        return False
    cid = cr.json()["id"]
    print(f"  -> Instagram container created ({cid}). Waiting for Meta processing...")

    status = "IN_PROGRESS"
    for _ in range(36):
        time.sleep(5)
        sr = requests.get(
            f"{host}/{cid}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        if sr.status_code == 200:
            sj = sr.json()
            status = sj.get("status_code", "")
            if status == "FINISHED":
                break
            if status in ("ERROR", "EXPIRED"):
                print(f"  -> INSTAGRAM PROCESSING FAILED: {sj}")
                return False

    if status != "FINISHED":
        print(f"  -> INSTAGRAM TIMEOUT: Container stuck at {status}")
        return False

    pr = requests.post(
        f"{host}/{ig_id}/media_publish",
        data={"creation_id": cid, "access_token": token},
        timeout=60,
    )
    if pr.status_code == 200 and "id" in pr.json():
        now_str = datetime.datetime.now(IST).strftime("%d %b %I:%M %p IST")
        print(f"  -> INSTAGRAM REEL PUBLISHED AT {now_str}! Media ID: {pr.json()['id']}")
        return True
    print(f"  -> INSTAGRAM PUBLISH ERROR ({pr.status_code}): {pr.text[:250]}")
    return False

def handle_auto_upload(mp4_path, caption, hashtags, mode, upload_time_mode, clip_idx):
    if mode == "off":
        return
    target_ist, slot_desc = get_target_viral_time_ist(upload_time_mode, clip_idx)
    print(f"  -> Upload Schedule Plan (Clip {clip_idx}): {slot_desc}")

    want_yt = mode in ("youtube_public", "youtube_unlisted", "both_public", "both_yt_unlisted")
    want_ig = mode in ("instagram", "both_public", "both_yt_unlisted")
    yt_priv = "unlisted" if "unlisted" in mode else "public"

    if want_yt and not want_ig and yt_priv == "public" and target_ist is not None:
        if (target_ist - datetime.datetime.now(IST)).total_seconds() >= 1140:
            upload_to_youtube(mp4_path, caption, hashtags, privacy="public", publish_at_ist=target_ist)
            return

    if target_ist is not None:
        wait_until_viral_slot(target_ist)
    elif clip_idx > 1:
        time.sleep(15)

    if want_yt:
        upload_to_youtube(mp4_path, caption, hashtags, privacy=yt_priv, publish_at_ist=None)
    if want_ig:
        upload_to_instagram(mp4_path, caption, hashtags)

# ================= CLIP SELECTION & VIDEO RENDERING =================

def snap_to_cut(t, cuts):
    if not cuts:
        return t
    near = min(cuts, key=lambda x: abs(x - t))
    return near if abs(near - t) <= 2.2 else t

def select_smart_clips_local(energies, cuts, total_dur, clip_type, plen, max_cnt, dynamic_only):
    step = 0.25
    win_bins = max(16, int(round(plen / step)))
    if len(energies) <= win_bins + 8:
        return [(0.0, total_dur, None)]

    skip_start, skip_end = int(min(35.0, total_dur*0.07)/step), int(min(25.0, total_dur*0.05)/step)
    start_lim = skip_start if (len(energies) - skip_start - skip_end) > win_bins else 0
    end_lim = len(energies) - skip_end - win_bins if start_lim > 0 else len(energies) - win_bins

    sorted_e = sorted(energies[start_lim:end_lim + win_bins])
    n_e = max(1, len(sorted_e))
    med = sorted_e[n_e // 2] or 1.0
    p25 = sorted_e[n_e // 4] or 1.0
    p85 = sorted_e[int(n_e * 0.85)] or (med * 1.6)

    scored, stride, hook_bins = [], max(4, int(3.0 / step)), int(3.0 / step)
    for idx in range(start_lim, max(start_lim + 1, end_lim), stride):
        if idx + win_bins > len(energies):
            continue
        seg = energies[idx:idx + win_bins]
        open3, mid, tail = seg[:hook_bins], seg[hook_bins:int(len(seg)*0.65)], seg[int(len(seg)*0.60):]
        mean_e = sum(seg) / len(seg)
        open_mean = sum(open3) / max(1, len(open3))
        open_peak = max(open3) if open3 else 0.0
        open_quiet = sum(1 for e in open3 if e < p25)

        max_dead, cur_dead = 0, 0
        for e in seg:
            cur_dead = (cur_dead + 1) if e < p25 else 0
            if cur_dead > max_dead:
                max_dead = cur_dead

        bursts = sum(1 for e in seg if e > p85)
        tail_peak = max(tail) if tail else mean_e
        tail_peak_rel = tail.index(tail_peak) if tail else 0
        pre_mean = (sum(mid) / max(1, len(mid))) or 1.0
        tail_jump = tail_peak / pre_mean
        std_e = math.sqrt(sum((e - mean_e)**2 for e in seg) / len(seg))
        quiet_ratio = sum(1 for e in seg if e < p25) / len(seg)

        if clip_type in ("viral_hook", "teaser_hook"):
            dead_pen = 3.5 if max_dead >= 10 else (1.5 if max_dead >= 6 else 0.0)
            score = ((open_mean/med)*3.6 + (open_peak/med)*2.0 - open_quiet*0.9) + ((tail_peak/med)*3.0 + (bursts/len(seg))*12.0 + (std_e/med)*2.0) - dead_pen
        elif clip_type == "comedy":
            score = (bursts/len(seg))*18.0 + (mean_e/med)*2.8 + (open_mean/med)*2.0 + (std_e/med)*2.0
        elif clip_type == "punchline":
            score = tail_jump*4.5 + (open_mean/med)*2.0 + (tail_peak/med)*1.5
        else:
            score = (sum(1 for e in seg if p25 <= e <= p85)/len(seg))*5.0 + quiet_ratio*2.0 + (open_mean/med)*1.5 - (bursts/len(seg))*6.0

        st = max(0.0, snap_to_cut(idx * step, cuts))
        en_target = min(total_dur, max(st + 28.0, min(st + plen, st + (int(len(seg)*0.60) + tail_peak_rel)*step + 2.2))) if (clip_type in ("viral_hook", "teaser_hook") and plen <= 56.0) else min(total_dur, st + plen)
        en = min(total_dur, max(st + 20.0, snap_to_cut(en_target, cuts)))

        teaser_start = None
        if clip_type == "teaser_hook":
            c_lo, c_hi = int(len(seg)*0.35), max(int(len(seg)*0.35) + 1, len(seg) - 12)
            best_c, best_ct = -1.0, st + 10.0
            for ci in range(c_lo, c_hi):
                c_val = sum(seg[ci:ci+10]) / 10.0
                if c_val > best_c:
                    best_c, best_ct = c_val, st + ci*step
            teaser_start = min(max(st + 4.0, best_ct), max(st + 4.0, en - 3.0))

        scored.append((score, st, en, teaser_start))

    scored.sort(key=lambda x: x[0], reverse=True)
    pool, min_gap = [], max(20.0, plen * 0.72)
    for sc, st, en, ts in scored:
        if all(abs(st - cst) >= min_gap for _, cst, _, _ in pool):
            pool.append((sc, st, en, ts))

    if dynamic_only and len(pool) > 3:
        sc_vals = [x[0] for x in pool]
        mean_sc = sum(sc_vals) / len(sc_vals)
        std_sc = math.sqrt(sum((v - mean_sc)**2 for v in sc_vals) / len(sc_vals))
        filtered = [x for x in pool if x[0] >= mean_sc + 0.20*std_sc] or pool[:3]
        chosen = filtered[:max_cnt]
    else:
        chosen = pool[:max_cnt]

    chosen.sort(key=lambda x: x[1])
    print(f"=== LOCAL FALLBACK ENGINE SELECTED {len(chosen)} CLIPS ===")
    return [(st, en, ts) for _, st, en, ts in chosen]

def fallback_caption(clip_type, used_set, idx):
    pools = {
        "teaser_hook": ["End me jo hua vishwas nahi hoga 🤯🔥", "Last 5 sec miss mat karna 💀🔥", "Dekho aakhir me kya scene bana 😱🤣"],
        "viral_hook": ["Yeh scene dekh kar hasi nahi rukegi 😂🔥", "End tak dekho asli maza wahi hai 💀😂", "Is reaction ka koi jawab nahi 🤣🔥"],
        "comedy": ["Hasi rok ke dikhao is scene me 😂🔥", "Dialogue sun kar pet dard ho jayega 🤣😭", "Non-stop comedy scene miss mat karna 💀😂"],
        "punchline": ["Last dialogue ne game over kar diya 💀🔥", "Wait for the savage reply 🤯😂", "Aakhiri 5 second sabse khatarnak hai 🔥😂"],
        "serious": ["Yeh baat har kisi ko sunni chahiye 🥺❤️", "Kuch baatein seedha dil pe lagti hai ❤️😔", "Aaj tak ka sabse real dialogue 💯🔥"],
        "sequential": [f"Part {idx} — Asli twist ab aayega 🤯🔥", f"Part {idx} — Aage jo hua dekho 😱💀"],
    }
    for c in pools.get(clip_type, pools["viral_hook"]):
        if c not in used_set:
            used_set.add(c)
            return c
    fb = f"Part {idx} — Wait for the end 😂🔥"
    used_set.add(fb)
    return fb

def find_font(paths):
    for p in paths:
        if os.path.isfile(p) and os.path.getsize(p) > 10000:
            return p
    return None

def is_emoji_base(cp):
    return (0x1F300 <= cp <= 0x1FAFF) or (0x2600 <= cp <= 0x27BF) or (0x1F1E6 <= cp <= 0x1F1FF) or cp in (0x231A, 0x231B, 0x23E9, 0x23EA, 0x23F0, 0x23F3, 0x25FD, 0x25FE, 0x2B50, 0x2B55, 0x3030, 0x303D, 0x3297, 0x3299)

def tokenize_text_and_emojis(text):
    tokens, i, n = [], 0, len(text)
    while i < n:
        ch, cp = text[i], ord(text[i])
        if is_emoji_base(cp):
            cluster = ch
            i += 1
            if 0x1F1E6 <= cp <= 0x1F1FF and i < n and 0x1F1E6 <= ord(text[i]) <= 0x1F1FF:
                cluster += text[i]
                i += 1
            while i < n:
                ncp = ord(text[i])
                if ncp in (0xFE0F, 0xFE0E) or (0x1F3FB <= ncp <= 0x1F3FF):
                    cluster += text[i]
                    i += 1
                elif ncp == 0x200D and i + 1 < n:
                    cluster += text[i] + text[i + 1]
                    i += 2
                else:
                    break
            tokens.append(("emoji", cluster))
        elif cp in (0xFE0F, 0xFE0E, 0x200D):
            i += 1
        else:
            tokens.append(("text", ch))
            i += 1
    return tokens

def fetch_emoji_png(cluster, style="ios"):
    cps = [f"{ord(c):x}" for c in cluster]
    full_hex = "-".join(cps)
    no_fe0f = "-".join(h for h in cps if h != "fe0f")
    cands = [full_hex] + ([no_fe0f] if no_fe0f and no_fe0f != full_hex else [])
    pkg = "emoji-datasource-apple@16.0.0/img/apple/64" if style == "ios" else "emoji-datasource-google@16.0.0/img/google/64"
    for hx in cands:
        local = os.path.join(EMOJI_CACHE, f"{style}_{hx}.png")
        if os.path.isfile(local) and os.path.getsize(local) > 200:
            try:
                return Image.open(local).convert("RGBA")
            except Exception:
                pass
        try:
            req = urllib.request.Request(f"https://cdn.jsdelivr.net/npm/{pkg}/{hx}.png", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
                if len(data) > 200:
                    open(local, "wb").write(data)
                    return Image.open(local).convert("RGBA")
        except Exception:
            continue
    return None

def make_overlay_png(out_png, W, H, box_y, box_h, caption, watermark):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    sc = W / 720.0
    fs = int(round(42 * sc))
    tp = find_font(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"])
    tf = ImageFont.truetype(tp, fs) if tp else ImageFont.load_default()
    noto_p = find_font(["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"])
    noto_f = ImageFont.truetype(noto_p, 109) if noto_p else None

    def draw_mixed(text, cx, yb, fnt, fsize, fill_rgba, shadow_rgba):
        tokens = tokenize_text_and_emojis(text)
        parts, tw = [], 0
        for kind, val in tokens:
            if kind == "emoji":
                eimg = fetch_emoji_png(val, "ios")
                if eimg is not None:
                    bb = eimg.getbbox()
                    if bb:
                        eimg = eimg.crop(bb)
                    nh = int(round(fsize * 1.12))
                    nw = max(1, int(round(eimg.width * nh / max(1, eimg.height))))
                    parts.append(("img", eimg.resize((nw, nh), Image.LANCZOS), nw))
                    tw += nw + 4
                    continue
                elif noto_f:
                    try:
                        tmp = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
                        ImageDraw.Draw(tmp).text((10, 10), val[0], font=noto_f, embedded_color=True)
                        bb = tmp.getbbox()
                        if bb:
                            cr = tmp.crop(bb)
                            nh = int(round(fsize * 1.05))
                            nw = max(1, int(round(cr.width * nh / max(1, cr.height))))
                            parts.append(("img", cr.resize((nw, nh), Image.LANCZOS), nw))
                            tw += nw + 4
                            continue
                    except Exception:
                        pass
            bb = draw.textbbox((0, 0), val, font=fnt)
            w = max(0, bb[2] - bb[0])
            parts.append(("txt", val, w))
            tw += w
        x = int(cx - tw / 2)
        for k, v, w in parts:
            if k == "img":
                img.alpha_composite(v, (x, int(yb - v.height + fsize * 0.14)))
                x += w + 4
            else:
                if shadow_rgba:
                    draw.text((x + 2, yb - fsize + 2), v, font=fnt, fill=shadow_rgba)
                draw.text((x, yb - fsize), v, font=fnt, fill=fill_rgba)
                x += w

    if caption.strip():
        lines, cur = [], ""
        for w in caption.strip().split():
            t = (cur + " " + w).strip()
            if len(t) > 25 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        lh = int(round(fs * 1.32))
        by = max(lh * len(lines) + 20, box_y - int(round(28 * sc)))
        for idx, line in enumerate(lines):
            draw_mixed(line, W // 2, by - (len(lines) - 1 - idx) * lh, tf, fs, (255, 255, 255, 255), (0, 0, 0, 210))

    if watermark.strip():
        wm_fs = int(round(30 * sc))
        wf = ImageFont.truetype(tp, wm_fs) if tp else ImageFont.load_default()
        wy = min(H - 45, box_y + box_h + int(round(38 * sc)))
        draw_mixed(watermark.strip(), W // 2, wy, wf, wm_fs, (255, 255, 255, 165), (0, 0, 0, 120))

    img.save(out_png)

def render_clip(src, vw, vh, has_audio, idx, st, en, teaser_st, caption, hashtags, watermark, hindi_mode, frame_style, upload_mode, upload_time_mode, tag):
    dur = max(1.0, en - st)
    res_h = "540" if "540" in frame_style else ("1080" if "1080" in frame_style else "720")
    W, H = {"540": (540, 960), "720": (720, 1280), "1080": (1080, 1920)}[res_h]
    face_fix = 1.0 if ("Off" in frame_style or frame_style.startswith("9:16")) else 0.84
    zoom = 1.4 if "1.4" in frame_style else (1.25 if "1.25" in frame_style else 1.0)
    eff_ar = (vw / max(1, vh)) * face_fix

    if frame_style.startswith("1:1"):
        box_h = W
    elif frame_style.startswith("4:3"):
        box_h = int(round(W * 0.75))
    elif frame_style.startswith("9:16"):
        box_h = H
    else:
        box_h = min(H, int(round(W / max(0.2, eff_ar))))
    box_h -= box_h % 2
    box_y = (H - box_h) // 2

    if eff_ar > (W / max(1, box_h)):
        bh, bw = box_h, box_h * eff_ar
    else:
        bw, bh = W, W / max(0.2, eff_ar)

    grade = "eq=contrast=1.06:saturation=1.12:brightness=0.01,unsharp=3:3:0.35:3:3:0.0"

    def scale_crop_chain(z_val):
        dw = max(W, int(round(bw * z_val)))
        dh = max(box_h, int(round(bh * z_val)))
        dw += dw % 2
        dh += dh % 2
        cx, cy = max(0, (dw - W) // 2), max(0, (dh - box_h) // 2)
        return f"scale={dw}:{dh}:flags=lanczos,crop={W}:{box_h}:{cx}:{cy},{grade},pad={W}:{H}:0:{box_y}:black,setsar=1"

    base_chain = scale_crop_chain(zoom)
    out_mp4 = os.path.join(OUT_DIR, f"{tag}_{idx:02d}.mp4")
    use_ov = bool(caption.strip() or watermark.strip())
    ov = f"ov_{idx}.png"
    if use_ov:
        make_overlay_png(ov, W, H, box_y, box_h, caption, watermark)

    fade_out_t = max(0.2, dur - 0.25)
    audio_fx = f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100,afade=t=in:d=0.15,afade=t=out:st={fade_out_t:.2f}:d=0.20"

    if teaser_st is not None and has_audio:
        t_chain = scale_crop_chain(min(1.6, zoom * 1.10))
        tot_out = max(1.0, dur + 2.5 - 0.25)
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{teaser_st:.3f}", "-t", "2.5", "-i", src, "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", src]
        fc_parts = [
            f"[0:v]{t_chain},fps=30,setpts=PTS-STARTPTS[v0]",
            "[0:a]aresample=async=1,asetpts=PTS-STARTPTS[a0]",
            f"[1:v]{base_chain},fps=30,setpts=PTS-STARTPTS[v1]",
            "[1:a]aresample=async=1,asetpts=PTS-STARTPTS[a1]",
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[vc][ac_raw]",
            f"[ac_raw]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100,afade=t=in:d=0.15,afade=t=out:st={tot_out:.2f}:d=0.20[ac]"
        ]
        if use_ov:
            cmd += ["-i", ov]
            fc_parts.append("[vc][2:v]overlay=0:0:format=auto,format=yuv420p[vout]")
        else:
            fc_parts.append("[vc]format=yuv420p[vout]")
        cmd += ["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", "[ac]"]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", src]
        if use_ov:
            fc = f"[0:v]{base_chain}[bg];[bg][1:v]overlay=0:0:format=auto,format=yuv420p[vout]"
            if has_audio:
                fc += f";[0:a]{audio_fx}[aout]"
                cmd += ["-i", ov, "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]"]
            else:
                cmd += ["-i", ov, "-filter_complex", fc, "-map", "[vout]"]
        else:
            cmd += ["-vf", f"{base_chain},format=yuv420p", "-map", "0:v:0"]
            if has_audio:
                cmd += ["-af", audio_fx, "-map", "0:a:0"]

    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-threads", "0", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    if use_ov and os.path.isfile(ov):
        os.remove(ov)
    if has_audio and hindi_mode != "off":
        apply_hindi_translation(out_mp4, hindi_mode, W, H, box_y, box_h, frame_style)
    print(f"Done: {out_mp4} ({fmt_ts(st)} -> {fmt_ts(en)}) | Caption: {caption}")
    handle_auto_upload(out_mp4, caption, hashtags, upload_mode, upload_time_mode, idx)

def parse_clip_type_and_len(raw_ct):
    s = raw_ct.strip().lower()
    if "manual" in s:
        return "manual", None
    if "sequential" in s:
        plen = 60.0 if "1 min" in s else 45.0
        return "sequential", plen
    for key in ("teaser_hook", "viral_hook", "comedy", "punchline", "serious"):
        if key in s:
            plen = 60.0 if "1 min" in s else 45.0
            return key, plen
    return "viral_hook", 45.0

def main():
    url = os.environ["VIDEO_URL"]
    ctype, plen_opt = parse_clip_type_and_len(os.environ.get("CLIP_TYPE", "viral_hook (Auto 35-55s)"))
    craw = os.environ.get("CLIP_COUNT", "best hooks only").strip().lower()
    clips_raw = os.environ.get("CLIPS", "")
    cap_def = os.environ.get("CAPTION", "auto").strip()
    wm = os.environ.get("WATERMARK", "")
    hindi_mode = os.environ.get("HINDI_TRANSLATE", "off").strip().lower()
    frame_style = os.environ.get("FRAME_STYLE", "1:1 (Face Fix 0.84)")
    upload_mode = os.environ.get("AUTO_UPLOAD", "off").strip().lower()
    upload_time_mode = os.environ.get("UPLOAD_TIME", "auto_viral_ist").strip().lower()

    src = download_source(url)
    vw, vh, total_dur, has_audio = probe_info(src)
    auto_cap_mode = cap_def.lower() in ("", "auto")
    no_cap_mode = cap_def.lower() in ("off", "none")
    default_tags = "#shorts #reels #viral #trending"

    jobs = []
    if ctype == "manual":
        for i, item in enumerate([x.strip() for x in clips_raw.split(";") if x.strip()], 1):
            p = [s.strip() for s in item.split("|", 1)]
            cap = p[1].replace("{part}", str(i)) if len(p) > 1 else ("__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i))))
            t0, t1 = p[0].split("-", 1)
            jobs.append((parse_ts(t0), parse_ts(t1), None, cap, default_tags))
    elif ctype in ("viral_hook", "teaser_hook", "comedy", "punchline", "serious"):
        dynamic_only = craw in ("best hooks only", "all")
        max_cnt = 30 if dynamic_only else max(1, min(30, int(re.sub(r"\D", "", craw) or "15")))
        plen = plen_opt or 45.0

        ai_picked = ai_analyze_episode_audio(src, total_dur, ctype, plen, max_cnt, dynamic_only) if has_audio else None
        if ai_picked:
            for i, (st, en, ts, ai_cap, ai_tags) in enumerate(ai_picked, 1):
                cap = ai_cap if (auto_cap_mode and ai_cap) else ("__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i))))
                jobs.append((st, en, ts, cap, ai_tags))
        else:
            energies = analyze_audio(src, step=0.25)
            cuts = detect_scene_cuts(src)
            picked = select_smart_clips_local(energies, cuts, total_dur, ctype, plen, max_cnt, dynamic_only)
            for i, (st, en, ts) in enumerate(picked, 1):
                cap = "__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i)))
                jobs.append((st, en, ts, cap, default_tags))
    else:
        plen = plen_opt or 45.0
        max_cnt = 999 if craw in ("all", "best hooks only") else max(1, min(30, int(re.sub(r"\D", "", craw) or "20")))
        for i in range(max_cnt):
            st = i * plen
            if st >= total_dur - 2.0:
                break
            en = min(total_dur, st + plen)
            if (en - st) < 2.0 and i > 0:
                break
            cap = "__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i + 1)))
            jobs.append((st, en, None, cap, default_tags))

    tag = ctype if ctype in ("viral_hook", "teaser_hook", "comedy", "punchline", "serious") else "part"
    used_hooks = set()
    for i, (st, en, ts, cap, hashtags) in enumerate(jobs, 1):
        if cap == "__AUTO__":
            ai_c = ai_caption_from_clip_audio(src, st, en, ctype, used_hooks) if has_audio else None
            if ai_c and ai_c not in used_hooks:
                cap = ai_c
                used_hooks.add(cap)
            else:
                cap = fallback_caption(ctype, used_hooks, i)
        else:
            used_hooks.add(cap)
        render_clip(src, vw, vh, has_audio, i, st, en, ts, cap, hashtags, wm, hindi_mode, frame_style, upload_mode, upload_time_mode, tag)

if __name__ == "__main__":
    main()
