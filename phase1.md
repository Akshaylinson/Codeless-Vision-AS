# Phase 1 Implementation Specification — Visual AI to Spoken Response Pipeline

## 1. Objective

Build the first working version of the Personal Visual AI Companion.

The implementation must prove this complete pipeline:

```text
IMAGE
  ↓
BACKEND API
  ↓
IMAGE PROCESSING
  ↓
VISION / OCR
  ↓
CONTENT UNDERSTANDING
  ↓
INTENT UNDERSTANDING
  ↓
LLM
  ↓
ANSWER TEXT
  ↓
LIGHTWEIGHT TTS
  ↓
AUDIO
  ↓
SPEAKER
```

The implementation should be hardware-independent.

Do not implement the dedicated camera, ESP32, 4G, Bluetooth device gateway, or mobile application in Phase 1.

---

# 2. Phase 1 Success Criteria

The system must allow the developer to provide an image and receive a spoken response.

Example:

Input image:

```text
"What is supervised learning?"
```

Expected processing:

```text
Image
 ↓
OCR/Vision
 ↓
Detected question
 ↓
Intent = answer_question
 ↓
LLM
 ↓
Answer
 ↓
TTS
 ↓
Audio playback
```

The final answer must be audible through the development machine's speaker or connected headphones.

---

# 3. Recommended Development Structure

Use a modular backend.

Suggested structure:

```text
visual-ai-companion/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── api/
│   │   │   ├── capture.py
│   │   │   └── health.py
│   │   │
│   │   ├── services/
│   │   │   ├── image_processor.py
│   │   │   ├── vision_service.py
│   │   │   ├── intent_service.py
│   │   │   ├── llm_service.py
│   │   │   ├── tts_service.py
│   │   │   └── audio_service.py
│   │   │
│   │   ├── models/
│   │   │   ├── requests.py
│   │   │   └── responses.py
│   │   │
│   │   ├── config.py
│   │   └── logging_config.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── client/
│   └── capture_test.py
│
├── audio/
│
├── samples/
│   ├── questions/
│   ├── paragraphs/
│   ├── documents/
│   ├── math/
│   └── diagrams/
│
├── logs/
│
└── README.md
```

The exact framework can be chosen by the coding agent, but the architecture must remain modular.

---

# 4. Backend API

Implement:

```text
POST /api/v1/capture
```

Input:

```text
multipart/form-data
```

Required:

```text
image
```

Optional:

```text
request_id
device_id
```

Response:

```json
{
  "request_id": "uuid",
  "status": "completed",
  "content": {
    "text": "What is supervised learning?",
    "type": "question",
    "confidence": 0.96
  },
  "intent": {
    "type": "answer_question",
    "confidence": 0.94
  },
  "answer": "Supervised learning is...",
  "audio": {
    "format": "wav",
    "path": "/audio/uuid.wav"
  },
  "timing": {
    "total_ms": 1430
  }
}
```

For errors:

```json
{
  "request_id": "uuid",
  "status": "error",
  "error": {
    "code": "VISION_FAILED",
    "message": "Unable to understand the captured image."
  }
}
```

---

# 5. Image Processing Service

Create an isolated image-processing service.

Responsibilities:

```text
validate image
 ↓
check file type
 ↓
check file size
 ↓
correct orientation
 ↓
resize when necessary
 ↓
normalize
 ↓
send to vision layer
```

Supported initial formats:

```text
JPEG
PNG
WEBP
```

Avoid excessive preprocessing until real test images demonstrate a need.

---

# 6. Vision/OCR Service

The service should have an abstraction such as:

```text
VisionProvider
```

with an implementation such as:

```text
VisionProvider
    ├── OCR/Vision API
    └── Local Vision Model
```

Do not hard-code the entire application to a single AI provider.

The vision service should return structured information.

Example:

```json
{
  "text": "What is supervised learning?",
  "content_type": "question",
  "visual_description": null,
  "confidence": 0.96
}
```

For a paragraph:

```json
{
  "text": "Supervised learning is...",
  "content_type": "paragraph",
  "visual_description": null,
  "confidence": 0.93
}
```

For an image:

```json
{
  "text": "",
  "content_type": "image",
  "visual_description": "A diagram showing...",
  "confidence": 0.89
}
```

---

# 7. Intent Service

Implement a separate intent layer.

Input:

```text
detected text
content type
visual description
```

Output:

```json
{
  "intent": "answer_question",
  "confidence": 0.95
}
```

Initial supported intents:

```text
answer_question
explain
summarize
translate
define
solve
describe
analyze
read_aloud
identify
compare
unknown
```

The service should be able to return:

```text
unknown
```

when it cannot confidently determine the user's intent.

Do not fabricate an intent.

---

# 8. LLM Service

Create:

```text
LLMProvider
```

with the ability to switch between providers/models.

Input should be structured rather than just raw OCR text.

Example:

```json
{
  "content_type": "question",
  "text": "What is supervised learning?",
  "visual_description": null,
  "intent": "answer_question"
}
```

The LLM prompt should instruct the model to:

* answer the detected request
* use the supplied visual information
* remain concise
* avoid unnecessary introductory language
* produce speech-friendly output
* avoid Markdown
* avoid tables
* avoid excessive formatting
* avoid pretending to know unreadable content
* acknowledge uncertainty when necessary

Example output:

```text
Supervised learning is a type of machine learning where a model learns from labeled examples. It uses those examples to make predictions on new data.
```

---

# 9. Speech Response Processing

Before sending the answer to TTS, run a lightweight speech-cleaning stage.

Remove or normalize:

```text
Markdown
code fences
unnecessary headings
excessive whitespace
decorative symbols
```

Do not aggressively modify mathematical or technical expressions if doing so would change meaning.

The objective is:

```text
LLM Response
      ↓
Speech-friendly Response
```

---

# 10. TTS Service

Create:

```text
TTSProvider
```

Initial implementation:

```text
PocketTTS / selected lightweight TTS engine
```

The TTS provider should accept:

```text
text
```

and return:

```text
audio
```

Prefer:

```text
WAV
PCM
```

or another format that provides simple low-latency playback.

Do not implement:

* voice marketplace
* voice selection
* voice cloning
* multiple voice configuration
* complex voice profiles

These are outside Phase 1.

---

# 11. Audio Playback

For Phase 1, use the development machine's audio output.

Possible outputs:

```text
Laptop Speaker
Wired Headphones
Bluetooth Headphones
```

The backend should generate the audio.

A local Phase 1 client can then play it.

Conceptually:

```text
Backend
 ↓
audio.wav
 ↓
Phase 1 client
 ↓
system audio
 ↓
🔊 speaker
```

The future gateway will replace this client.

---

# 12. Important Separation

Do not make the backend responsible for directly controlling a particular speaker.

Instead:

```text
Backend
    ↓
Audio Artifact
    ↓
Audio Transport
    ↓
Output Device
```

This allows Phase 2 to replace:

```text
Laptop Speaker
```

with:

```text
Bluetooth Earbud
```

without modifying the AI pipeline.

---

# 13. Playback Speed

Implement a configurable playback speed abstraction.

Initial default:

```text
1.0x
```

Allow:

```text
0.75x
1.0x
1.25x
1.5x
1.75x
2.0x
```

Prefer changing playback speed after TTS generation.

Do not regenerate TTS audio just because the playback speed changes.

For example:

```text
LLM
 ↓
TTS
 ↓
answer.wav
 ↓
Playback speed = 1.25x
 ↓
Speaker
```

---

# 14. Request State

Each capture should receive a unique ID.

Example:

```text
request_id = UUID
```

Track states:

```text
RECEIVED
PROCESSING
VISION_COMPLETE
INTENT_COMPLETE
LLM_COMPLETE
TTS_COMPLETE
COMPLETED
FAILED
```

This will make debugging and later real-time gateway integration much easier.

---

# 15. Logging

Every request should log:

```text
request_id
timestamp
image size
image processing duration
vision duration
intent duration
LLM duration
TTS duration
audio duration
total duration
success/failure
error code
```

Example:

```text
[request: abc123]

Capture received
Image processing: 80ms
Vision: 410ms
Intent: 60ms
LLM: 620ms
TTS: 130ms
Audio preparation: 40ms

TOTAL: 1340ms
```

Never log sensitive image contents unnecessarily.

---

# 16. Error Handling

Implement clear failures.

Examples:

```text
INVALID_IMAGE
IMAGE_TOO_LARGE
IMAGE_PROCESSING_FAILED
VISION_FAILED
LOW_CONFIDENCE
INTENT_FAILED
LLM_FAILED
TTS_FAILED
AUDIO_FAILED
TIMEOUT
```

If vision confidence is too low:

```text
"I couldn't clearly read the captured content. Please try taking the image again."
```

The system should never silently pass unreliable OCR into the LLM.

---

# 17. Development Test Client

Build a very simple client for Phase 1.

It should allow:

```text
Select image
      ↓
Upload
      ↓
Show processing status
      ↓
Display detected text
      ↓
Display detected intent
      ↓
Display LLM response
      ↓
Play generated audio
```

This does NOT need to be a mobile application.

A simple web page, Python client, command-line client, or desktop interface is sufficient.

---

# 18. Test Dataset

Create a small local dataset.

Include:

```text
samples/
│
├── questions/
│   ├── question_01.jpg
│   └── question_02.jpg
│
├── paragraphs/
│   ├── paragraph_01.jpg
│   └── paragraph_02.jpg
│
├── documents/
│   ├── document_01.jpg
│   └── document_02.jpg
│
├── math/
│   └── math_01.jpg
│
├── diagrams/
│   └── diagram_01.jpg
│
└── difficult/
    ├── low_light.jpg
    ├── angled_page.jpg
    └── blurry_text.jpg
```

The goal is not to create a huge benchmark.

The goal is to expose obvious weaknesses in the pipeline.

---

# 19. Initial Test Cases

## Test 1 — Question

Input:

```text
What is machine learning?
```

Expected:

```text
content_type = question
intent = answer_question
```

The LLM should answer the question.

---

## Test 2 — Paragraph

Input:

A paragraph from a textbook.

Expected:

```text
content_type = paragraph
```

The system should determine a reasonable response behavior.

If no explicit intent is available, the system may ask for clarification or use the configured default behavior.

---

## Test 3 — Definition

Input:

```text
Photosynthesis
```

Expected intent:

```text
define
```

---

## Test 4 — Translation

Input:

A foreign-language sentence.

Expected:

```text
translate
```

---

## Test 5 — Mathematics

Input:

```text
2x + 5 = 15
```

Expected:

```text
solve
```

---

## Test 6 — Diagram

Input:

A simple technical diagram.

Expected:

```text
content_type = diagram
```

The vision layer should provide a useful visual description.

---

## Test 7 — Poor Image

Input:

Blurred photograph.

Expected:

```text
LOW_CONFIDENCE
```

and a spoken/text clarification response.

---

# 20. Performance Target

Do not optimize prematurely.

First make the system correct.

Then measure.

Target a useful initial range such as:

```text
Image upload
        +
Vision
        +
LLM
        +
TTS
        +
Playback
```

with an overall perceived response time around a few seconds or less.

The exact target depends heavily on the selected vision and LLM providers.

The system must report actual timings rather than assuming performance.

---

# 21. Configuration

Use environment variables for provider configuration.

Example:

```text
VISION_PROVIDER=
VISION_API_KEY=

LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=

TTS_PROVIDER=
TTS_MODEL=

MAX_IMAGE_SIZE=
VISION_TIMEOUT=
LLM_TIMEOUT=
TTS_TIMEOUT=

DEFAULT_PLAYBACK_SPEED=1.0
```

Do not hard-code API keys.

---

# 22. Local vs API Models

The architecture must support both:

```text
External AI API
```

and:

```text
Local model
```

without rewriting the entire application.

Use provider abstractions:

```text
VisionProvider
LLMProvider
TTSProvider
```

Possible future implementations:

```text
VisionProvider
├── Cloud Vision
└── Local Vision

LLMProvider
├── Cloud LLM
└── Local LLM

TTSProvider
├── PocketTTS
└── Alternative Local TTS
```

---

# 23. Phase 1 Development Order

Implement in this order:

### Step 1

Create backend skeleton.

### Step 2

Create `/api/v1/capture`.

### Step 3

Accept and validate image.

### Step 4

Implement image preprocessing.

### Step 5

Integrate vision/OCR.

### Step 6

Return structured content.

### Step 7

Implement intent understanding.

### Step 8

Integrate LLM.

### Step 9

Generate speech-friendly answer.

### Step 10

Integrate PocketTTS.

### Step 11

Generate audio file.

### Step 12

Implement Phase 1 audio playback.

### Step 13

Add latency logging.

### Step 14

Build test client.

### Step 15

Run the complete test dataset.

### Step 16

Fix accuracy and latency problems.

Only after these steps are stable should Phase 1 be considered complete.

---

# 24. Phase 1 Completion Checklist

* [ ] Backend starts successfully
* [ ] Image upload works
* [ ] Image validation works
* [ ] Image preprocessing works
* [ ] Vision/OCR works
* [ ] Structured content extraction works
* [ ] Intent detection works
* [ ] LLM integration works
* [ ] LLM response is speech-friendly
* [ ] PocketTTS integration works
* [ ] Audio generation works
* [ ] Audio playback works
* [ ] Playback speed works
* [ ] Errors are handled
* [ ] Request IDs are implemented
* [ ] Latency metrics are recorded
* [ ] Test images are processed successfully
* [ ] Poor-quality images are handled safely
* [ ] Provider configuration is externalized
* [ ] API keys are not hard-coded
* [ ] Backend remains hardware-independent

---

# 25. What NOT to Implement Yet

Do not implement:

```text
ESP32
ESP32-S3
4G
5G
SIM/eSIM
Bluetooth camera
Bluetooth earbuds integration
Custom firmware
Custom PCB
Wearable enclosure
Battery management
Mobile application
Production device provisioning
```

Those belong to Phase 2.

---

# 26. Phase 1 Architectural Contract

The most important contract is:

```text
INPUT:

image

OUTPUT:

structured understanding
+
intent
+
answer text
+
audio
```

The hardware implementation must eventually conform to this contract.

Phase 2 should therefore be able to replace:

```text
Phase 1 Test Client
```

with:

```text
Dedicated Device Gateway
```

without modifying:

```text
Vision
Intent
LLM
TTS
```

---

# 27. Final Phase 1 Flow

The finished Phase 1 system should behave like this:

```text
                 USER
                  │
                  │ captures image
                  ▼
             📷 IMAGE
                  │
                  ▼
          ┌───────────────┐
          │   BACKEND API │
          └───────┬───────┘
                  │
                  ▼
        ┌───────────────────┐
        │ IMAGE PROCESSING  │
        └─────────┬─────────┘
                  │
                  ▼
        ┌───────────────────┐
        │ VISION / OCR       │
        └─────────┬─────────┘
                  │
                  ▼
        ┌───────────────────┐
        │ CONTENT + CONTEXT  │
        └─────────┬─────────┘
                  │
                  ▼
        ┌───────────────────┐
        │ INTENT UNDERSTAND  │
        └─────────┬─────────┘
                  │
                  ▼
             ┌─────────┐
             │   LLM   │
             └────┬────┘
                  │
                  ▼
             ANSWER TEXT
                  │
                  ▼
            ┌───────────┐
            │ PocketTTS │
            └─────┬─────┘
                  │
                  ▼
              AUDIO.WAV
                  │
                  ▼
            🔊 SPEAKER
```

This is the **only architecture that needs to work right now**.

Once this pipeline is reliable, Phase 2 becomes an engineering problem of replacing the input/output mechanism with dedicated hardware rather than rebuilding the AI system.
