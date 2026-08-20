# Visual AI Companion

Phase 1 of the Personal Visual AI Companion: a Dockerized, modular Python backend that accepts an image, extracts text or visual context, infers intent, generates a spoken-friendly response, and returns WAV audio.

## What is included

- FastAPI backend with `POST /api/v1/capture`
- docTR-based OCR vision layer with local preprocessing
- Intent classification layer
- Pluggable LLM client for OpenAI-compatible endpoints
- Lightweight TTS layer with Pocket TTS as the primary provider and eSpeak fallback
- Browser-based demo UI at `/` so the returned audio plays on the development machine
- Docker Compose setup for a one-command start
- `.env.example` with provider-agnostic configuration

## Phase 1 scope

This build covers the image-to-answer-to-audio pipeline only.

Not included yet:

- Dedicated camera firmware
- ESP32 gateway
- Bluetooth device integration
- Mobile app
- Multi-user auth
- Production deployment features

## Project structure

```text
visual-ai-companion/
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── ...
├── client/
├── audio/
├── logs/
├── samples/
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Environment setup

1. Copy `.env.example` to `.env`.
2. Set your preferred providers.

Key variables:

- `VISION_PROVIDER`: `local_doctr` for built-in OCR, or a future provider name
- `LLM_PROVIDER`: `mock` for local demo mode, or `openai_compatible`
- `LLM_BASE_URL`: OpenAI-compatible chat-completions base URL
- `LLM_API_KEY`: API key for the selected provider
- `LLM_MODEL`: model name
- `DOCTR_DET_ARCH` / `DOCTR_RECO_ARCH`: OCR model architecture choices
- `TTS_PROVIDER`: `pocket_tts` or `espeak`
- `TTS_MODEL_ID`: Pocket TTS model family baked into the image, usually `english`
- `TTS_VOICE_PROMPT`: Pocket TTS voice name or local prompt file path

## Run with Docker

```bash
docker compose up --build
```

Then open:

- `http://localhost:8000/` for the demo UI
- `http://localhost:8000/health` for health checks

The demo page lets you upload an image from your computer, then it displays the structured pipeline output and plays the generated audio in the browser.

## API usage

`POST /api/v1/capture`

Form fields:

- `image` required
- `request_id` optional
- `device_id` optional

Successful response shape:

```json
{
  "request_id": "uuid",
  "status": "completed",
  "content": {
    "text": "What is supervised learning?",
    "type": "question",
    "confidence": 0.96,
    "visual_description": "An image containing a readable question."
  },
  "intent": {
    "type": "answer_question",
    "confidence": 0.94
  },
  "answer": "Supervised learning is...",
  "audio": {
    "format": "wav",
    "path": "/app/audio/uuid.wav",
    "url": "/api/v1/audio/uuid.wav"
  },
  "timing": {
    "total_ms": 1430
  }
}
```

If the image cannot be read clearly, the API returns a structured error payload with `VISION_FAILED`.

## Local client

You can also call the API from the included script:

```bash
python client/capture_test.py --image /path/to/image.png
```

Use `--open-browser` if you want the demo page opened automatically.

## LLM provider notes

The project is intentionally provider-agnostic. The backend only depends on generic configuration:

- `LLM_BASE_URL`
- `LLM_API_KEY`
- `LLM_MODEL`

That keeps vendor changes simple. If a provider changes or disappears, you can swap the `.env` values without touching the code.

## TTS notes

Phase 1 uses a lightweight TTS abstraction. Pocket TTS is the primary provider. The Docker image preloads the Pocket TTS `english` model during build so runtime does not need to fetch weights from Hugging Face. If Pocket TTS cannot be loaded in a given environment, the app can fall back to `espeak` so the phase-one pipeline still runs on a CPU-only machine.

## Next step

Once Phase 1 is stable, the same backend can stay in place while a dedicated capture/output gateway is added in Phase 2.
