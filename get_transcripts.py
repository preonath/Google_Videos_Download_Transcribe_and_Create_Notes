"""Get the spoken text of YouTube videos.

Input : Human_metapneumovirus_google_videos_urls.txt
        one URL per line; optionally a language code after it to force Whisper's
        language, e.g.  https://www.youtube.com/watch?v=03RcR0eVcBg bn
Output: transcripts/<videoID>__<channel - title>.txt   (one file per video)
        transcripts/_log.tsv                           (OK / FAIL per video)

For each video: 1) use YouTube captions if available,
                2) otherwise download the audio and transcribe it with Whisper (GPU).
Videos that already have a transcript file are skipped; delete a file to redo it.

Run:  python3 get_transcripts.py
Needs: pip install --user yt-dlp youtube-transcript-api openai-whisper ; ffmpeg
"""
import os, re, glob, time, datetime, tempfile, shutil
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi

INPUT = "Human_metapneumovirus_google_videos_urls.txt"
OUT = "transcripts"
WHISPER_MODEL = "turbo"
CAPTION_LANGS = ["en", "en-US", "en-GB", "bn", "hi", "ur"]

os.makedirs(OUT, exist_ok=True)
_whisper = None
TMP = tempfile.mkdtemp(prefix="yt_audio_")  # audio is temporary, never kept in the project


def video_id(url):
    m = re.search(r"(?:v=|shorts/|youtu\.be/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None


def video_info(url):
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as y:
            i = y.extract_info(url, download=False)
        return i.get("channel") or "unknown", i.get("title") or "unknown"
    except Exception:
        return "unknown", "unknown"


def from_captions(vid):
    tl = YouTubeTranscriptApi().list(vid)
    try:
        t = tl.find_transcript(CAPTION_LANGS)
    except Exception:
        t = next(iter(tl))
    text = " ".join(s.text.strip().replace("\n", " ") for s in t.fetch())
    return text, f"{t.language_code} (YouTube {'auto-' if t.is_generated else ''}captions)"


def from_whisper(url, vid, lang):
    global _whisper
    import torch, whisper
    files = glob.glob(f"{TMP}/{vid}.*")
    if not files:
        for client in (None, ["tv", "web_safari"]):  # 2nd try if YouTube says 403
            opts = {"quiet": True, "no_warnings": True, "format": "bestaudio[ext=m4a]/bestaudio",
                    "outtmpl": f"{TMP}/{vid}.%(ext)s"}
            if client:
                opts["extractor_args"] = {"youtube": {"player_client": client}}
            try:
                with yt_dlp.YoutubeDL(opts) as y:
                    y.download([url])
                break
            except Exception:
                if client:
                    raise
        files = glob.glob(f"{TMP}/{vid}.*")
    if _whisper is None:
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        _whisper = whisper.load_model(WHISPER_MODEL, device=dev)
    res = _whisper.transcribe(files[0], language=lang, fp16=(_whisper.device.type == "cuda"))
    os.remove(files[0])
    return res["text"].strip(), f"{res['language']} (Whisper {WHISPER_MODEL})"


lines = [l.split() for l in open(INPUT, encoding="utf-8") if l.strip()]
done = {f.split("__")[0] for f in os.listdir(OUT)}
log = open(f"{OUT}/_log.tsv", "a", encoding="utf-8")
seen = set()

for parts in lines:
    url, lang = parts[0], (parts[1] if len(parts) > 1 else None)
    vid = video_id(url)
    if not vid or vid in seen:
        continue
    seen.add(vid)
    if vid in done:
        continue
    url = f"https://www.youtube.com/watch?v={vid}"
    channel, title = video_info(url)
    try:
        try:
            if lang:  # language given -> go straight to Whisper
                raise RuntimeError
            text, source = from_captions(vid)
        except Exception:
            text, source = from_whisper(url, vid, lang)
        safe = re.sub(r"[^\w\- ]", "", f"{channel} - {title}")[:100].strip()
        with open(f"{OUT}/{vid}__{safe}.txt", "w", encoding="utf-8") as f:
            f.write(f"Title: {title}\nChannel: {channel}\nURL: {url}\nSource: {source}\n\n{text}\n")
        status = f"OK\t{source}"
    except Exception as e:
        status = f"FAIL\t{type(e).__name__}: {str(e)[:100]}"
    print(vid, status, channel, sep="\t", flush=True)
    log.write(f"{datetime.date.today()}\t{vid}\t{status}\t{channel}\t{title}\n"); log.flush()
    time.sleep(5)

shutil.rmtree(TMP, ignore_errors=True)  # remove temporary audio
