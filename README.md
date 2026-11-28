# OPD Setu

A voice-first bridge between Indian government hospital OPDs and patients who speak Tamil or Hindi: speak your problem at the kiosk, reach the right doctor, and understand their advice.

> OPD Setu does not diagnose. It helps you reach the right doctor and understand their advice.

## Quick start

```bash
docker compose up
```

Then open **http://localhost:8000** in **Chrome**. Use `localhost`, because browsers only allow the microphone on `localhost` or HTTPS.

- No `.env` file and no API keys are needed. Without keys, speech recognition runs in the browser (Web Speech API, needs internet), understanding uses rules, and spoken replies use the bundled offline Piper voices (falling back to the browser's voices).
- API keys are optional. To enable Sarvam, Gemini or OpenAI, run `cp .env.example .env`, fill in only the keys you have, and run `docker compose up` again. Features that need a missing key show a "key not set" message.
- Run the tests inside the container with `docker compose run --rm app pytest`.

The first build downloads about 140 MB of offline voices. If that download fails, the build still succeeds and the app uses browser voices instead.

## Screens

| URL | Who uses it |
|---|---|
| `/kiosk` | Patient: speaks in Tamil, Hindi or English and gets a token |
| `/doctor` | Doctor: queue, English summary, consult mode, prescription teach-back |
| `/desk` | Hospital desk: red-flag alerts, review queue, schemes, grievances |
| `/board` | Waiting hall: token calls announced in Tamil, Hindi and English |

## Features

TODO

## Architecture

TODO. The build contract is [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): FastAPI + SQLite backend, React (Vite, TypeScript, Tailwind) frontend, one container on port 8000.

## Demo

TODO

## Local development (optional)

```bash
# Backend (Python 3.12), from backend/
pip install -r requirements.txt
python -m app                 # http://127.0.0.1:8000

# Frontend, from frontend/ (proxies /api and /ws to :8000)
npm install
npm run dev                   # http://localhost:5173
```

## Licences

TODO: list Piper (GPL-3.0, used as a library) and the voice licences (`ta_IN-google-medium`: CC BY-SA 4.0 dataset; `hi_IN-priyamvada-medium`: CC BY-NC-SA 4.0, non-commercial).
