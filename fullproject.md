# Personal Visual AI Companion — Complete Architecture & Development Roadmap

## 1. Project Overview

Build a personal AI companion system that allows the user to capture a real-world visual item—such as a highlighted sentence, paragraph, question, book page, document, mathematical problem, diagram, or other content—and receive an intelligent spoken response.

The long-term system will use a dedicated camera and dedicated audio output device. The AI processing will happen in the backend.

The project is intentionally divided into two major phases:

* **Phase 1 — AI Pipeline Validation:** Prove the complete image-to-AI-to-audio pipeline using ordinary development hardware.
* **Phase 2 — Dedicated Device Gateway:** Replace development hardware with dedicated camera, microphone/audio, wireless connectivity, and dedicated earbuds/speaker without redesigning the AI backend.

The project is a personal single-user system. Multi-user account infrastructure, marketplace features, complex device management, voice customization, and production-scale SaaS architecture are unnecessary.

---

# 2. Core Product Concept

The user points a camera at something they want the system to understand.

Examples:

* A question in a textbook
* A highlighted sentence
* A paragraph
* A document
* A mathematical problem
* A diagram
* A table
* A piece of code
* A foreign-language sentence
* A definition
* A concept that needs explanation

The camera captures an image.

The image is sent to the backend.

The backend:

1. Receives the image.
2. Preprocesses it.
3. Extracts/understands visual content.
4. Determines what content the user has captured.
5. Determines the likely intent.
6. Sends the structured information to the LLM.
7. Generates a textual answer.
8. Sends the answer to a lightweight TTS engine.
9. Generates audio.
10. Returns or plays the audio.

The final user experience should eventually be:

```text
User
  ↓
Capture
  ↓
AI understands
  ↓
AI answers
  ↓
User hears answer
```

---

# 3. Fundamental Architecture

## Phase 1

```text
                    PHASE 1

             📷 Development Camera
                       │
                       │ image
                       ▼
              ┌─────────────────┐
              │   Backend API   │
              └────────┬────────┘
                       │
                       ▼
              Image Preprocessing
                       │
                       ▼
                 Vision / OCR
                       │
                       ▼
              Content Extraction
                       │
                       ▼
              Intent Understanding
                       │
                       ▼
                    LLM
                       │
                       ▼
                 Answer Text
                       │
                       ▼
                 Lightweight TTS
                       │
                       ▼
                  Audio File
                       │
                       ▼
                 🔊 Speaker
```

The Phase 1 implementation should be runnable from a laptop/desktop.

The camera may initially be:

* laptop webcam
* phone camera uploading an image
* USB camera
* manually selected image

The speaker may initially be:

* laptop speaker
* wired headphones
* Bluetooth headphones

The purpose is to validate the AI pipeline rather than hardware integration.

---

# 4. Phase 2 Architecture

After Phase 1 is stable:

```text
                 DEDICATED CAMERA
                        │
                        │
                 Wireless / USB
                        │
                        ▼
                DEVICE GATEWAY
                        │
                        │ Internet
                        ▼
                ┌───────────────┐
                │    BACKEND    │
                │               │
                │ Vision        │
                │ OCR           │
                │ Intent        │
                │ LLM           │
                │ TTS           │
                └───────┬───────┘
                        │
                        │ Audio
                        ▼
                DEVICE GATEWAY
                        │
                   Bluetooth
                        │
                        ▼
                 🎧 DEDICATED
                    EARBUD
```

The gateway could eventually be:

* Android-based dedicated device
* ESP32-S3-based system
* ESP32-S3 + cellular modem
* small Linux/IoT board
* custom hardware

The exact hardware is intentionally deferred.

The AI backend must remain hardware-independent.

---

# 5. Backend Responsibilities

The backend is the intelligence layer.

It should contain the following logical components.

```text
Backend
│
├── API Layer
│
├── Image Processing
│
├── Vision/OCR
│
├── Content Understanding
│
├── Intent Engine
│
├── LLM Service
│
├── Response Processing
│
├── TTS Service
│
├── Audio Service
│
├── Session/Request Manager
│
├── Configuration
│
└── Logging/Diagnostics
```

---

# 6. API Layer

The API layer should expose a simple interface to external clients.

Initial core endpoint:

```text
POST /api/v1/capture
```

Input:

```text
multipart/form-data
image=<image>
```

Optional metadata:

```text
device_id
request_id
timestamp
```

Response should contain structured information such as:

```json
{
  "request_id": "uuid",
  "status": "completed",
  "detected_content": "...",
  "intent": "question",
  "answer": "...",
  "audio_url": "...",
  "processing_time_ms": 1420
}
```

For future streaming/device communication, WebSocket support can be added without changing the AI pipeline.

---

# 7. Image Processing Layer

The image processing layer prepares the captured image for AI.

Possible operations:

* image validation
* resizing
* rotation correction
* orientation detection
* cropping
* contrast enhancement
* noise reduction
* sharpening
* document detection
* perspective correction
* region extraction

Do not over-engineer this initially.

Start with:

```text
Image
 ↓
Validate
 ↓
Resize if necessary
 ↓
Normalize
 ↓
Vision/OCR
```

More advanced preprocessing can be added after real images expose weaknesses.

---

# 8. Vision/OCR Layer

The system needs to understand what appears in the image.

The layer should extract:

```text
detected_text
content_type
visual_elements
confidence
```

Example:

```json
{
  "detected_text": "What is supervised learning?",
  "content_type": "question",
  "confidence": 0.96
}
```

Another example:

```json
{
  "detected_text": "Supervised learning is a machine learning approach...",
  "content_type": "paragraph",
  "confidence": 0.91
}
```

For diagrams:

```json
{
  "detected_text": "...",
  "content_type": "diagram",
  "visual_description": "...",
  "confidence": 0.88
}
```

The architecture should allow both OCR and multimodal vision models.

---

# 9. Intent Understanding

The system should not blindly send raw OCR text to the LLM.

It should construct a structured representation.

Example:

```json
{
  "content_type": "question",
  "text": "What is supervised learning?",
  "visual_context": null,
  "user_intent": "answer_question"
}
```

Potential intent categories:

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

The system should allow an `unknown` intent.

It must not force every image into a predefined category.

---

# 10. LLM Layer

The LLM receives the structured content.

Example:

```text
Content type:
question

Detected text:
"What is supervised learning?"

Intent:
answer_question
```

The LLM produces concise spoken-friendly text.

The response should be optimized for listening rather than displaying a long essay.

Example:

```text
"Supervised learning is a type of machine learning where a model learns from labeled examples. The model uses those examples to predict the correct output for new data."
```

The LLM should avoid unnecessary formatting.

Do not generate:

* Markdown tables
* excessive headings
* emojis
* citations unless explicitly required
* long introductions
* unnecessary repetition

The output is intended for TTS.

---

# 11. Evidence and Uncertainty

The system should avoid pretending that it understands something when the image is unclear.

If OCR/vision confidence is low:

```text
confidence < threshold
```

the system should return a clarification request rather than inventing content.

Example:

> "I couldn't clearly read the highlighted text. Please capture it again."

This is especially important for photographs of books and documents.

---

# 12. TTS Layer

Use a lightweight TTS engine.

The project does not require:

* voice marketplace
* multiple voice models
* voice cloning
* complex voice settings
* voice selection UI

The primary requirement is:

```text
Text
 ↓
Lightweight TTS
 ↓
Audio
```

The generated audio should preferably be a standard format such as WAV or PCM suitable for low-latency playback.

---

# 13. Playback Speed

Playback speed is a client/device concern rather than a TTS-model configuration.

Conceptually:

```text
LLM text
 ↓
TTS
 ↓
audio
 ↓
Playback engine
 ↓
speed multiplier
 ↓
speaker
```

Possible settings:

```text
0.75x
1.00x
1.25x
1.50x
1.75x
2.00x
```

Changing speed should not require regenerating the TTS audio whenever possible.

The speed setting should eventually be persisted by the dedicated gateway/device.

---

# 14. Audio Architecture

Phase 1:

```text
Backend
 ↓
TTS
 ↓
Audio
 ↓
Development computer
 ↓
Speaker
```

Phase 2:

```text
Backend
 ↓
TTS
 ↓
Audio
 ↓
Wireless gateway
 ↓
Bluetooth audio
 ↓
Dedicated earbuds
```

The backend should not depend on a particular speaker.

It should generate audio in a device-independent format.

---

# 15. Request Lifecycle

A complete request should follow this pipeline:

```text
1. Capture image
       ↓
2. Upload image
       ↓
3. Validate image
       ↓
4. Preprocess image
       ↓
5. Vision/OCR
       ↓
6. Extract content
       ↓
7. Determine content type
       ↓
8. Determine intent
       ↓
9. Construct LLM request
       ↓
10. Generate answer
       ↓
11. Clean response for speech
       ↓
12. Generate TTS
       ↓
13. Create audio
       ↓
14. Deliver/play audio
       ↓
15. Log request metrics
```

---

# 16. Latency Is a First-Class Requirement

The system should measure every stage.

Track:

```text
capture_to_upload_ms
image_processing_ms
vision_ms
intent_ms
llm_ms
tts_ms
audio_delivery_ms
total_ms
```

Example:

```json
{
  "capture_to_upload_ms": 210,
  "vision_ms": 420,
  "intent_ms": 80,
  "llm_ms": 620,
  "tts_ms": 140,
  "audio_delivery_ms": 70,
  "total_ms": 1540
}
```

The exact numbers are not predetermined.

The purpose is to identify bottlenecks.

---

# 17. Phase 1 Goal

Phase 1 is complete when the following works reliably:

```text
📷 Capture image
        ↓
Backend receives image
        ↓
System reads/understands image
        ↓
System identifies likely intent
        ↓
LLM generates answer
        ↓
TTS generates audio
        ↓
🔊 User hears answer
```

No wearable hardware is required to declare Phase 1 successful.

---

# 18. Phase 2 Goal

Phase 2 begins only after Phase 1 is stable.

Replace development hardware with:

```text
Dedicated Camera
       ↓
Wireless/IoT Gateway
       ↓
Internet
       ↓
Existing Backend
       ↓
TTS
       ↓
Wireless Audio
       ↓
Dedicated Earbud
```

The backend should require minimal or zero modification.

The gateway becomes an adapter between physical hardware and the existing API.

---

# 19. Future Hardware Abstraction

The backend should never contain logic such as:

```text
if device == ESP32:
```

or:

```text
if device == Android:
```

Instead use a generic protocol.

Conceptually:

```text
CaptureDevice
    ↓
CaptureRequest
    ↓
Backend
    ↓
AudioResponse
    ↓
OutputDevice
```

Possible future devices:

```text
Camera
├── USB Camera
├── Wi-Fi Camera
├── ESP32 Camera
├── Dedicated Camera
└── Custom Camera

Gateway
├── Android
├── ESP32-S3
├── ESP32-S3 + 4G
├── Linux SBC
└── Custom Hardware

Output
├── Speaker
├── Bluetooth Earbuds
├── Bluetooth Headphones
└── Custom Audio Device
```

---

# 20. Explicit Non-Goals

Do NOT build these during Phase 1:

* Mobile application
* Multi-user authentication
* User registration
* Voice marketplace
* Multiple voice models
* Complex voice customization
* Production hardware
* ESP32 firmware
* 4G modem integration
* Bluetooth camera integration
* Bluetooth earbud integration
* Custom PCB
* Cloud autoscaling
* Kubernetes
* Multi-region deployment
* SaaS billing
* Enterprise authentication

These are distractions at this stage.

---

# 21. Development Philosophy

Build the AI pipeline first.

The hardware should eventually become an interchangeable transport layer.

The core intelligence must survive hardware changes.

The most important invariant is:

```text
IMAGE
 ↓
UNDERSTANDING
 ↓
INTENT
 ↓
LLM
 ↓
TEXT
 ↓
TTS
 ↓
AUDIO
```

Everything else is infrastructure around that pipeline.

---

# 22. Final Target

The eventual personal system should feel like:

```text
User sees something
       ↓
Captures it
       ↓
AI understands it
       ↓
AI determines what is needed
       ↓
AI answers
       ↓
User hears the answer
```

The user should not need to interact with a phone or dashboard during normal operation.

The final hardware should eventually behave like a dedicated personal AI peripheral.

But that is Phase 2.

The immediate priority is proving the intelligence pipeline.
