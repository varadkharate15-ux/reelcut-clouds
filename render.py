import os, re, glob, json, math, array, asyncio, subprocess, urllib.request
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "exports"
EMOJI_CACHE = "emoji_cache"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(EMOJI_CACHE, exist_ok=True)
_WHISPER_MODEL = None

def parse_ts(t):
    t = str(t).strip()
    if t.replace(".", "", 1).isdigit():
        return float(t)
    p = [float(x) for x in t.split(":")]
    return p[0]*3600 + p[1]*60 + p[2] if len(p) == 3 else (p[0]*60 + p[1] if len(p) == 2 else p[0])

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
    for f in [out] + glob.glob("source.*.vtt"):
        if os.path.isfile(f):
            os.remove(f)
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
        subprocess.run(["yt-dlp", "--no-playlist", "--no-warnings", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "en,hi,hi-en", "--sub-format", "vtt", *cargs, "-o", "source", url], capture_output=True)
    else:
        subprocess.run(["curl", "-fsSL", "-L", "-o", out, url], check=True)
    if not os.path.isfile(out) or os.path.getsize(out) < 50000:
        raise RuntimeError("Video download failed.")
    return out

def load_vtt_subtitles():
    vtts = sorted(glob.glob("source*.vtt"))
    if not vtts:
        return []
    chosen = next((f for f in vtts if ".en." in f), vtts[0])
    cues = []
    try:
        raw = open(chosen, "r", encoding="utf-8", errors="ignore").read()
        for blk in re.split(r"\n\s*\n", raw):
            m = re.search(r"(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})", blk)
            if not m:
                continue
            st, en = parse_ts(m.group(1)), parse_ts(m.group(2))
            lines = [ln for ln in blk.splitlines() if "-->" not in ln and not ln.strip().isdigit() and not ln.startswith("WEBVTT")]
            txt = re.sub(r"<[^>]+>", "", " ".join(lines)).strip()
            if txt:
                cues.append((st, en, txt))
    except Exception:
        return []
    return cues

def get_clip_transcript(src, st, en, vtt_cues):
    if vtt_cues:
        parts = [txt for cst, cen, txt in vtt_cues if cen >= st and cst <= en]
        if parts:
            return " ".join(parts).lower()
    global _WHISPER_MODEL
    try:
        from faster_whisper import WhisperModel
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = WhisperModel("tiny", device="cpu", compute_type="int8")
        tmp_wav = "tmp_clip_audio.wav"
        dur = min(35.0, max(5.0, en - st))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{st:.2f}", "-t", f"{dur:.2f}", "-i", src, "-vn", "-ac", "1", "-ar", "16000", tmp_wav], check=True)
        segs, _ = _WHISPER_MODEL.transcribe(tmp_wav, task="translate", beam_size=1, vad_filter=True)
        text = " ".join(s.text.strip() for s in segs).strip().lower()
        if os.path.isfile(tmp_wav):
            os.remove(tmp_wav)
        return text
    except Exception:
        return ""

def generate_auto_hook(clip_type, transcript, clip_meta, used_set, idx):
    txt = (transcript or "").lower()
    bursts = clip_meta.get("bursts", 0)
    tail_jump = clip_meta.get("tail_jump", 1.0)
    is_quiet_serious = clip_meta.get("is_serious", False)

    chars = [
        ("Jethalal", ["jetha", "jethalal", "gada", "जेठा", "जेठालाल"]),
        ("Bapuji", ["bapuji", "champak", "बापूजी", "चंपक"]),
        ("Daya", ["daya", "दया", "tapu ke papa", "टप्पू के पापा"]),
        ("Bhide", ["bhide", "bhidu", "secretary", "भिड़े", "भिडे"]),
        ("Popatlal", ["popat", "popatlal", "पोपट", "पोपटलाल"]),
        ("Babita", ["babita", "बबीता"]),
        ("Iyer", ["iyer", "अय्यर"]),
        ("Sodhi", ["sodhi", "सोढ़ी", "roshan"]),
        ("Mehta", ["mehta", "taarak", "मेहता", "तारक"]),
        ("Bagha", ["bagha", "nattu", "बाघा", "नट्टू"]),
        ("Tappu", ["tapu", "tappu", "goli", "टप्पू", "गोली"]),
        ("Sundar", ["sundar", "सुंदर"]),
    ]
    found_char = next((name for name, kws in chars if any(k in txt for k in kws)), None)

    themes = [
        ("shaadi", ["shaadi", "shadi", "wedding", "marry", "marriage", "bride", "rishta", "शादी", "रिश्ता"]),
        ("paise", ["money", "paise", "paisa", "bill", "payment", "rupees", "lakh", "crore", "udhaar", "पैसे", "पैसा", "बिल"]),
        ("police", ["police", "jail", "thief", "chor", "chori", "inspector", "chaloo", "pandey", "पुलिस", "जेल", "चोरी"]),
        ("gussa", ["angry", "shut up", "nonsense", "stupid", "pagal", "fight", "slap", "gussa", "गुस्सा", "पागल", "चुप"]),
        ("jhoot", ["lie", "lying", "caught", "truth", "secret", "jhoot", "sach", "झूठ", "सच", "पकड़ा"]),
        ("party", ["party", "food", "eat", "hungry", "jalebi", "fafda", "dinner", "khana", "खाना", "पार्टी", "जलेबी"]),
        ("sorry", ["sorry", "forgive", "mistake", "maaf", "galti", "माफ", "गलती", "सॉरी"]),
        ("plan", ["plan", "idea", "trick", "mission", "smart", "प्लान", "आइडिया"]),
        ("darr", ["ghost", "scared", "fear", "bhoot", "dar", "भूत", "डर"]),
        ("love", ["love", "pyar", "crush", "romantic", "date", "प्यार"]),
    ]
    found_theme = next((tname for tname, kws in themes if any(k in txt for k in kws)), None)

    candidates = []
    if found_char and found_theme:
        theme_map = {
            "shaadi": [f"{found_char} ki shaadi ka twist 😂💀", f"{found_char} aur shaadi ka siyappa 🤣🔥"],
            "paise": [f"{found_char} aur paison ka jhol 💀😂", f"{found_char} ka bill dekh kar halat 😭🔥"],
            "police": [f"{found_char} police ke chakkar me 😱😂", f"Ab {found_char} gaya kaam se 💀🚨"],
            "gussa": [f"{found_char} ka gussa dekh 🔥😂", f"{found_char} fir bhadak gaya 😱💀"],
            "jhoot": [f"{found_char} ka jhoot pakda gaya 💀😂", f"{found_char} ki pol khul gayi 🤯🔥"],
            "party": [f"{found_char} ki party me hungama 😂🔥", f"Khane ke chakkar me {found_char} 🤣💀"],
            "sorry": [f"{found_char} ki galti bhari pad gayi 🥺🔥", f"{found_char} ka emotional moment ❤️😔"],
            "plan": [f"{found_char} ka master plan fail 💀😂", f"{found_char} ka naya idea dekh 🤯😂"],
            "darr": [f"{found_char} ki halat kharab 😱😂", f"{found_char} dar ke bhaag gaya 💀🤣"],
            "love": [f"{found_char} ka alag hi scene hai 😂❤️", f"{found_char} ko dekho zara 🫣🔥"],
        }
        candidates.extend(theme_map.get(found_theme, []))

    if found_char:
        if clip_type == "serious" or is_quiet_serious:
            candidates += [f"{found_char} ki is baat ne chup kar diya 🥺🔥", f"{found_char} ka yeh scene dil chu lega ❤️😔", f"{found_char} aaj bahut serious hai 😶🔥"]
        elif clip_type in ("punchline", "teaser_hook"):
            candidates += [f"{found_char} ka end wala punch 💀😂", f"{found_char} ne end me kya bola 🤯😂", f"Wait for {found_char} ka reaction 😂🔥"]
        else:
            candidates += [f"{found_char} ki comedy next level 😂🔥", f"{found_char} ki halat dekh kar hasi nahi rukegi 🤣💀", f"{found_char} fir phas gaya 💀😂", f"Aaj {found_char} nahi bachega 😂🔥"]

    if found_theme and not found_char:
        generic_theme = {
            "shaadi": ["Shaadi ke chakkar me bura phasa 😂💀", "Rishte ka sabse funny twist 🤣🔥"],
            "paise": ["Paison ke chakkar me sab ulta pad gaya 💀😂", "Bill dekh kar hosh udd gaye 😱😂"],
            "police": ["Police aate hi scene badal gaya 😱🚨", "Ab koi nahi bacha sakta 💀🔥"],
            "gussa": ["Gussa itna badh gaya ki end dekho 😱🔥", "Yeh behes khatarnak ho gayi 💀🔥"],
            "jhoot": ["Jhoot aise pakda gaya ki sab chup 💀😂", "Pol khulne wala scene miss mat karna 🤯🔥"],
            "party": ["Party ke naam pe bada kaand ho gaya 😂🔥", "Khane ke liye itna drama 🤣💀"],
            "sorry": ["Yeh baat sun kar aankhein bhar aayengi 🥺❤️", "Galti ka ehsaas sabko chup kar gaya 😔🔥"],
            "plan": ["Plan banaya kuch aur, hua kuch aur 💀😂", "Master plan ka end dekho 🤯🤣"],
            "darr": ["Dar ke maare halat kharab ho gayi 😱😂", "Yeh scene dekh kar hasi rukegi nahi 🤣💀"],
            "love": ["Yeh scene kuch zyada hi cute hai 🥺❤️", "Aankhon aankhon me scene ban gaya 🫣🔥"],
        }
        candidates.extend(generic_theme.get(found_theme, []))

    type_pools = {
        "teaser_hook": ["End me jo hua vishwas nahi hoga 🤯🔥", "Wait for this exact moment 😱😂", "Last 5 sec miss mat karna 💀🔥", "Yeh twist kisi ne expect nahi kiya tha 🤯💀", "Dekho aakhir me kya scene bana 😱🤣"],
        "viral_hook": ["Yeh scene dekh kar hasi nahi rukegi 😂🔥", "End tak dekho asli maza wahi hai 💀😂", "Is reaction ka koi jawab nahi 🤣🔥", "Bura phasa yaar end dekho 😱💀", "Comedy ki height paar ho gayi 😂💀", "Aakhir me sab ulta pad gaya 😱🔥"],
        "comedy": ["Hasi rok ke dikhao is scene me 😂🔥", "Full comedy scene miss mat karna 🤣💀", "Aaj ka sabse funny moment 😂🔥", "Dialogue sun kar pet dard ho jayega 🤣😭", "Non-stop hasi guaranteed 😂🔥"],
        "punchline": ["Last dialogue ne sab khatam kar diya 💀🔥", "End wala punchline suno 🤯😂", "Ek line me game over kar diya 💀🤣", "Wait for the savage reply 🔥😂", "Itna savage jawab expect nahi kiya tha 💀🔥"],
        "serious": ["Yeh baat har kisi ko sunni chahiye 🥺❤️", "Is scene ne sabko chup kar diya 😶🔥", "Kuch baatein seedha dil pe lagti hai ❤️😔", "Yeh sach sun kar soch badal jayegi 🔥🥺", "Aaj tak ka sabse real dialogue 💯🔥"],
        "sequential": [f"Part {idx} — End miss mat karna 😂🔥", f"Part {idx} — Asli twist ab aayega 🤯🔥", f"Part {idx} — Aage jo hua dekho 😱💀"],
    }
    if tail_jump >= 1.7 and clip_type != "serious":
        candidates.insert(0, "End wala twist dekh kar shock ho jaoge 🤯🔥")
    if bursts >= 12 and clip_type != "serious":
        candidates.append("Is scene me hasi rukegi hi nahi 😂🤣")
    candidates.extend(type_pools.get(clip_type, type_pools["viral_hook"]))

    for c in candidates:
        if c not in used_set:
            used_set.add(c)
            return c
    fallback = f"Part {idx} — Wait for the end 😂🔥"
    used_set.add(fallback)
    return fallback

def probe_info(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", src], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v_st = next(s for s in d["streams"] if s.get("codec_type") == "video")
    has_audio = any(s.get("codec_type") == "audio" for s in d["streams"])
    dur = float(d.get("format", {}).get("duration") or v_st.get("duration") or 0)
    return int(v_st["width"]), int(v_st["height"]), dur, has_audio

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

def snap_start_to_hook(energies, idx, step, med, p75):
    lo, hi = max(0, idx - int(2.5/step)), min(len(energies) - 12, idx + int(3.0/step))
    best_i, best_val = idx, -1.0
    for j in range(lo, max(lo + 1, hi)):
        pre = energies[j - 1] if j > 0 else 0.0
        cur3 = sum(energies[j:j + 12]) / 12.0
        jump = max(0.0, energies[j] - pre)
        val = (cur3 / med)*2.2 + (jump / med)*1.8 + (1.2 if energies[j] >= p75 else 0.0)
        if val > best_val:
            best_val, best_i = val, j
    return best_i

def select_smart_clips(src, total_dur, clip_type, plen, max_cnt, dynamic_only):
    step = 0.25
    energies = analyze_audio(src, step=step)
    win_bins = max(16, int(round(plen / step)))
    if len(energies) <= win_bins + 8:
        return [(0.0, total_dur, None, {"bursts": 0, "tail_jump": 1.0, "is_serious": False})]

    skip_start, skip_end = int(min(35.0, total_dur*0.07)/step), int(min(25.0, total_dur*0.05)/step)
    start_lim = skip_start if (len(energies) - skip_start - skip_end) > win_bins else 0
    end_lim = len(energies) - skip_end - win_bins if start_lim > 0 else len(energies) - win_bins

    sorted_e = sorted(energies[start_lim:end_lim + win_bins])
    n_e = max(1, len(sorted_e))
    med = sorted_e[n_e // 2] or 1.0
    p25 = sorted_e[n_e // 4] or 1.0
    p75 = sorted_e[int(n_e * 0.75)] or (med * 1.3)
    p85 = sorted_e[int(n_e * 0.85)] or (med * 1.6)

    scored = []
    stride, hook_bins = max(4, int(3.0 / step)), int(3.0 / step)
    for idx in range(start_lim, max(start_lim + 1, end_lim), stride):
        s_idx = snap_start_to_hook(energies, idx, step, med, p75)
        if s_idx + win_bins > len(energies):
            continue
        seg = energies[s_idx:s_idx + win_bins]
        open3 = seg[:hook_bins]
        mid = seg[hook_bins:int(len(seg)*0.65)]
        tail = seg[int(len(seg)*0.60):]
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
            score = ((open_mean/med)*3.8 + (open_peak/med)*2.2 - open_quiet*0.9) + ((tail_peak/med)*3.0 + (bursts/len(seg))*12.0 + (std_e/med)*2.0) - dead_pen
        elif clip_type == "comedy":
            score = (bursts/len(seg))*18.0 + (mean_e/med)*3.0 + (open_mean/med)*2.0 + (std_e/med)*2.0
        elif clip_type == "punchline":
            score = tail_jump*4.5 + (open_mean/med)*2.0 + (tail_peak/med)*1.5
        else:
            score = (sum(1 for e in seg if p25 <= e <= p85)/len(seg))*5.0 + quiet_ratio*2.5 + (open_mean/med)*1.5 - (bursts/len(seg))*6.0

        st = s_idx * step
        en = min(total_dur, max(st + 28.0, min(st + plen, st + (int(len(seg)*0.60) + tail_peak_rel)*step + 2.5))) if (clip_type in ("viral_hook", "teaser_hook") and plen <= 56.0) else min(total_dur, st + plen)

        teaser_start = None
        if clip_type == "teaser_hook":
            c_lo, c_hi = int(len(seg)*0.35), max(int(len(seg)*0.35) + 1, len(seg) - 12)
            best_c, best_ct = -1.0, st + 10.0
            for ci in range(c_lo, c_hi):
                c_val = sum(seg[ci:ci+10]) / 10.0
                if c_val > best_c:
                    best_c, best_ct = c_val, st + ci*step
            teaser_start = min(max(st + 4.0, best_ct), max(st + 4.0, en - 3.0))

        scored.append((score, st, en, teaser_start, {"bursts": bursts, "tail_jump": tail_jump, "is_serious": (quiet_ratio > 0.28 and bursts < 4)}))

    if not scored:
        return [(0.0, min(total_dur, plen), None, {"bursts": 0, "tail_jump": 1.0, "is_serious": False})]

    scored.sort(key=lambda x: x[0], reverse=True)
    pool, min_gap = [], max(20.0, plen * 0.72)
    for sc, st, en, ts, meta in scored:
        if all(abs(st - cst) >= min_gap for _, cst, _, _, _ in pool):
            pool.append((sc, st, en, ts, meta))

    if dynamic_only and len(pool) > 3:
        sc_vals = [x[0] for x in pool]
        mean_sc = sum(sc_vals) / len(sc_vals)
        std_sc = math.sqrt(sum((v - mean_sc)**2 for v in sc_vals) / len(sc_vals))
        filtered = [x for x in pool if x[0] >= mean_sc + 0.20*std_sc] or pool[:3]
        chosen = filtered[:max_cnt]
    else:
        chosen = pool[:max_cnt]

    chosen.sort(key=lambda x: x[1])
    print(f"Selected {len(chosen)} high-hook clips from {len(pool)} candidates.")
    return [(st, en, ts, meta) for _, st, en, ts, meta in chosen]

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

def fetch_emoji_png(cluster, style):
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

def make_overlay_png(out_png, W, H, box_y, box_h, caption, watermark, emoji_style):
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
                eimg = fetch_emoji_png(val, emoji_style)
                if eimg is not None:
                    bb = eimg.getbbox()
                    if bb:
                        eimg = eimg.crop(bb)
                    nh = int(round(fsize * 1.10))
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
            if len(t) > 26 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        lh = int(round(fs * 1.30))
        by = max(lh * len(lines) + 20, box_y - int(round(28 * sc)))
        for idx, line in enumerate(lines):
            draw_mixed(line, W // 2, by - (len(lines) - 1 - idx) * lh, tf, fs, (255, 255, 255, 255), (0, 0, 0, 180))

    if watermark.strip():
        wm_fs = int(round(30 * sc))
        wf = ImageFont.truetype(tp, wm_fs) if tp else ImageFont.load_default()
        wy = min(H - 45, box_y + box_h + int(round(38 * sc)))
        draw_mixed(watermark.strip(), W // 2, wy, wf, wm_fs, (255, 255, 255, 165), (0, 0, 0, 120))

    img.save(out_png)

def render_clip(src, vw, vh, has_audio, idx, st, en, teaser_st, caption, watermark, emoji_style, aspect_raw, face_zoom_raw, tag):
    dur = max(1.0, en - st)
    res_h = "540" if "540" in aspect_raw else ("1080" if "1080" in aspect_raw else "720")
    W, H = {"540": (540, 960), "720": (720, 1280), "1080": (1080, 1920)}[res_h]
    face_fix = 0.75 if "0.75" in face_zoom_raw else (1.0 if "1.0" in face_zoom_raw else 0.84)
    zoom = 1.4 if "1.4" in face_zoom_raw else (1.25 if "1.25" in face_zoom_raw else 1.0)
    eff_ar = (vw / max(1, vh)) * face_fix

    if aspect_raw.startswith("1:1"):
        box_h = W
    elif aspect_raw.startswith("4:3"):
        box_h = int(round(W * 0.75))
    elif aspect_raw.startswith("9:16"):
        box_h = H
    else:
        box_h = min(H, int(round(W / max(0.2, eff_ar))))
    box_h -= box_h % 2
    box_y = (H - box_h) // 2

    if eff_ar > (W / max(1, box_h)):
        bh, bw = box_h, box_h * eff_ar
    else:
        bw, bh = W, W / max(0.2, eff_ar)

    def scale_crop_chain(z_val):
        dw = max(W, int(round(bw * z_val)))
        dh = max(box_h, int(round(bh * z_val)))
        dw += dw % 2
        dh += dh % 2
        cx, cy = max(0, (dw - W) // 2), max(0, (dh - box_h) // 2)
        return f"scale={dw}:{dh}:flags=lanczos,crop={W}:{box_h}:{cx}:{cy},pad={W}:{H}:0:{box_y}:black,setsar=1"

    base_chain = scale_crop_chain(zoom)
    out_mp4 = os.path.join(OUT_DIR, f"{tag}_{idx:02d}.mp4")
    use_ov = bool(caption.strip() or watermark.strip())
    ov = f"ov_{idx}.png"
    if use_ov:
        make_overlay_png(ov, W, H, box_y, box_h, caption, watermark, emoji_style)

    if teaser_st is not None and has_audio:
        t_chain = scale_crop_chain(min(1.6, zoom * 1.08))
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{teaser_st:.3f}", "-t", "2.5", "-i", src, "-ss", f"{st:.3f}", "-t", f"{dur:.3f}", "-i", src]
        fc_parts = [
            f"[0:v]{t_chain},fps=30,setpts=PTS-STARTPTS[v0]",
            f"[0:a]aresample=async=1,asetpts=PTS-STARTPTS[a0]",
            f"[1:v]{base_chain},fps=30,setpts=PTS-STARTPTS[v1]",
            f"[1:a]aresample=async=1,asetpts=PTS-STARTPTS[a1]",
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[vc][ac]"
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
            cmd += ["-i", ov, "-filter_complex", f"[0:v]{base_chain}[bg];[bg][1:v]overlay=0:0:format=auto,format=yuv420p[vout]", "-map", "[vout]", "-map", "0:a?"]
        else:
            cmd += ["-vf", f"{base_chain},format=yuv420p", "-map", "0:v:0", "-map", "0:a?"]

    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-threads", "0", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    if use_ov and os.path.isfile(ov):
        os.remove(ov)
    print(f"Done: {out_mp4} ({st:.1f}s -> {en:.1f}s) | Hook: {caption}")

def main():
    url = os.environ["VIDEO_URL"]
    ctype = os.environ.get("CLIP_TYPE", "viral_hook").strip().lower()
    clen = os.environ.get("CLIP_LENGTH", "auto (35-55s)").strip().lower()
    craw = os.environ.get("CLIP_COUNT", "best hooks only").strip().lower()
    clips_raw = os.environ.get("CLIPS", "")
    cap_def = os.environ.get("CAPTION", "auto").strip()
    wm = os.environ.get("WATERMARK", "")
    em_style = os.environ.get("EMOJI_STYLE", "ios").strip().lower()
    am = os.environ.get("ASPECT_MODE", "1:1")
    fz = os.environ.get("FACE_ZOOM", "0.84 (Default)")

    src = download_source(url)
    vw, vh, total_dur, has_audio = probe_info(src)
    vtt_cues = load_vtt_subtitles()
    dur_map = {"30 sec": 30.0, "45 sec": 45.0, "1 min": 60.0, "2 min": 120.0}
    jobs = []
    auto_cap_mode = cap_def.lower() in ("", "auto")
    no_cap_mode = cap_def.lower() in ("off", "none")

    if ctype == "manual":
        for i, item in enumerate([x.strip() for x in clips_raw.split(";") if x.strip()], 1):
            p = [s.strip() for s in item.split("|", 1)]
            cap = p[1].replace("{part}", str(i)) if len(p) > 1 else ("__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i))))
            t0, t1 = p[0].split("-", 1)
            jobs.append((parse_ts(t0), parse_ts(t1), None, cap, {}))
    elif ctype in ("viral_hook", "teaser_hook", "comedy", "punchline", "serious"):
        dynamic_only = craw in ("best hooks only", "all")
        max_cnt = 30 if dynamic_only else max(1, min(30, int(re.sub(r"\D", "", craw) or "15")))
        plen = dur_map.get(clen, 45.0)
        picked = select_smart_clips(src, total_dur, ctype, plen, max_cnt, dynamic_only)
        for i, (st, en, ts, meta) in enumerate(picked, 1):
            cap = "__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i)))
            jobs.append((st, en, ts, cap, meta))
    else:
        if clen in dur_map:
            plen = dur_map[clen]
            max_cnt = 999 if craw in ("all", "best hooks only") else max(1, min(30, int(re.sub(r"\D", "", craw) or "20")))
            for i in range(max_cnt):
                st = i * plen
                if st >= total_dur - 2.0:
                    break
                en = min(total_dur, st + plen)
                if (en - st) < 2.0 and i > 0:
                    break
                cap = "__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i + 1)))
                jobs.append((st, en, None, cap, {}))
        else:
            cnt = 20 if craw in ("all", "best hooks only") else max(1, min(30, int(re.sub(r"\D", "", craw) or "20")))
            plen = total_dur / cnt
            for i in range(cnt):
                cap = "__AUTO__" if auto_cap_mode else ("" if no_cap_mode else cap_def.replace("{part}", str(i + 1)))
                jobs.append((i*plen, total_dur if i == cnt - 1 else (i + 1)*plen, None, cap, {}))

    tag = ctype if ctype in ("viral_hook", "teaser_hook", "comedy", "punchline", "serious") else "part"
    used_hooks = set()
    for i, (st, en, ts, cap, meta) in enumerate(jobs, 1):
        if cap == "__AUTO__":
            transcript = get_clip_transcript(src, st, en, vtt_cues)
            cap = generate_auto_hook(ctype, transcript, meta, used_hooks, i)
        render_clip(src, vw, vh, has_audio, i, st, en, ts, cap, wm, em_style, am, fz, tag)

if __name__ == "__main__":
    main()
