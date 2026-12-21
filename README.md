# Google Videos: Download, Transcribe and Create Notes

Collect the YouTube videos from a Google video search and get the spoken text of each video.

## How the process works

```
Google search (Videos tab)
        │  1. browser console script copies all YouTube links
        ▼
Human_metapneumovirus_google_videos_urls.txt   (one URL per line)
        │  2. python3 get_transcripts.py
        ▼
transcripts/   (one .txt per video)
```

## Step 1: Get the video URLs from Google

1. Search Google, e.g. `human metapneumovirus`, and open the **Videos** tab.
2. Scroll down and click **More results** until all the videos you want are loaded.
3. Open the browser console: `F12` (or `Ctrl+Shift+I`), then the **Console** tab.
   If Chrome blocks pasting, type `allow pasting` and press Enter first.
4. Paste this script and press Enter:

```javascript
const urls = [...new Set(
  [...document.querySelectorAll(
    'a[href*="youtube.com/watch"], a[href*="youtube.com/shorts/"], a[href*="youtu.be/"]'
  )].map(a => a.href.split('&')[0])
)];
copy(urls.join('\n'));
console.log(`Copied ${urls.length} YouTube URLs to clipboard.`);
```

5. The console prints how many URLs were found and copies them to the clipboard.
   Paste them into `Human_metapneumovirus_google_videos_urls.txt` and save it.

Only YouTube links are collected; Facebook, Instagram and TikTok results are skipped.

## Step 2: Install (once)

```bash
sudo apt install ffmpeg
pip install --user yt-dlp youtube-transcript-api openai-whisper
```

An NVIDIA GPU with CUDA PyTorch is recommended. It also runs on CPU, but slower.

## Step 3: Run

```bash
python3 get_transcripts.py
```

For each URL the script:

1. reads the video's YouTube captions, if it has any;
2. if there are none, downloads the audio to a temporary folder and converts speech to text with Whisper. The audio is deleted afterwards.

Videos already done are skipped, so you can re-run the script any time, for example after adding new URLs.

### Forcing the language

If a video comes out as nonsense text, put a language code after its URL in the input file and re-run (delete its old file in `transcripts/` first):

```
https://www.youtube.com/watch?v=03RcR0eVcBg bn
```

`bn` = Bangla, `en` = English, `hi` = Hindi.

## Files

| File | Purpose |
|---|---|
| `Human_metapneumovirus_google_videos_urls.txt` | input: YouTube URLs from Step 1 |
| `get_transcripts.py` | the script |
| `transcripts/` | output folder; `_log.tsv` lists OK/FAIL per video |

## License

MIT. See [LICENSE](LICENSE).

---
_README drafted by {Claude} 2026-12-21_
