# Bengali Story Voice Studio

A simple Bengali text-to-speech web app. Paste a story with dialogue lines formatted as `Character: dialogue`. Unlabelled lines are treated as Narrator.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Requires FFmpeg. The app uses Microsoft Edge TTS Bengali voices via the `edge-tts` package. It offers nine role presets but currently uses two underlying Bengali neural voices with pitch/rate variations, not nine unique voices.

## Deployment note

This app needs a Python server and FFmpeg; a static hosting plan cannot run it. Long jobs may be interrupted by free hosts that sleep, restart, or impose request/runtime limits. Do not upload private stories if you do not want them processed by the hosting service.
