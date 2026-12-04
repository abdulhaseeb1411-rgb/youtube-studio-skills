# Third-party pieces

Checked 2026-12-04. This is a plain summary, not legal advice.

## Shipped inside this kit

**None.** No third-party code, models, fonts, music, images or footage is included. The scripts
import only Python's standard library.

## Used, but not shipped

| Piece | How it is used | Terms | Redistributed here? |
|---|---|---|---|
| Python | runs the scripts; you install it | PSF License | No |
| Claude Code | runs the skills; you install it | Anthropic's terms | No |
| YouTube Data API v3 | `research` and `stats`, with your own key | [YouTube API Services Terms](https://developers.google.com/youtube/terms/api-services-terms-of-service) and developer policies | No data included |
| `tzdata` (optional) | exact US Pacific day for quota counting, if your Python has it; otherwise an approximation | its own license | No |

The API terms limit how long API data may be stored and how it may be shared. These terms were
**not reviewed in detail** for this kit. Read them, and keep `research/` and `stats/` private.

## Not used: noted for a possible future video tool

This kit has no video engine. If you add one, these were looked at. Recheck each before relying on
it: several come from web search summaries or package details, not a full license review.

| Piece | Terms found | Note |
|---|---|---|
| Three.js | MIT | |
| Playwright (`playwright-core`) | Apache 2.0 | |
| Lemo-Opuscar | code MIT, documents CC BY-NC 4.0 | documents may not be sold or put in commercial products without a separate license |
| Kokoro voice model | Apache 2.0 | voice files and training data not separately confirmed |
| `kokoro-onnx` | MIT | needs the two pieces below |
| `phonemizer-fork` | GPL 3 or later | |
| `espeakng-loader` | not stated in the package | likely bundles eSpeak NG, which is GPL 3 |
| faster-whisper and `base.en` model | MIT | |
| librosa | ISC | |
| ffmpeg | LGPL or GPL, depending on the build | common full builds are GPL |
| Remotion | source-available, not open source | free for individuals and very small teams |
| Wan 2.2 | Apache 2.0 | needs a capable graphics card |
| Pexels and Pixabay media | their own content licenses | not for resale or bulk collection |
| Higgsfield | paid service | no sign it is open source |
