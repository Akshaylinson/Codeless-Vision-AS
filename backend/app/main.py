from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.responses import Response

from .api.capture import router as capture_router
from .api.health import router as health_router
from .api.kb import router as kb_router
from .core.config import get_settings
from .core.logging_config import configure_logging

configure_logging()
settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(capture_router)
app.include_router(kb_router)


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=204)


@app.get("/", response_class=HTMLResponse)
def demo_page() -> str:
    html = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>__APP_NAME__</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f4efe6;
      --panel: #fff9f0;
      --ink: #1d232a;
      --muted: #5e6872;
      --accent: #0f766e;
      --accent-2: #c2410c;
      --border: rgba(29, 35, 42, 0.14);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at top left, rgba(194, 65, 12, 0.18), transparent 28%),
        radial-gradient(circle at bottom right, rgba(15, 118, 110, 0.18), transparent 32%),
        var(--bg);
      color: var(--ink);
      min-height: 100vh;
    }
    .shell {
      max-width: 980px;
      margin: 0 auto;
      padding: 40px 20px 56px;
    }
    .hero {
      display: grid;
      gap: 12px;
      margin-bottom: 28px;
    }
    .eyebrow {
      letter-spacing: .18em;
      text-transform: uppercase;
      color: var(--accent-2);
      font-size: 12px;
      font-weight: 700;
    }
    h1 {
      margin: 0;
      font-size: clamp(2.5rem, 6vw, 4.8rem);
      line-height: .94;
      max-width: 12ch;
    }
    .sub {
      color: var(--muted);
      max-width: 64ch;
      font-size: 1.02rem;
      line-height: 1.6;
    }
    .grid {
      display: grid;
      grid-template-columns: 1.1fr .9fr;
      gap: 20px;
    }
    .card {
      background: rgba(255, 249, 240, .86);
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 20px;
      box-shadow: 0 16px 50px rgba(29, 35, 42, 0.08);
      backdrop-filter: blur(8px);
    }
    .drop {
      border: 1.5px dashed rgba(15, 118, 110, .5);
      border-radius: 20px;
      padding: 22px;
      background: rgba(255,255,255,.62);
    }
    .row {
      display: grid;
      gap: 12px;
      margin-top: 14px;
    }
    input[type=file], button {
      width: 100%;
      border-radius: 14px;
      border: 1px solid var(--border);
      padding: 14px 16px;
      font: inherit;
    }
    textarea {
      width: 100%;
      border-radius: 14px;
      border: 1px solid var(--border);
      padding: 14px 16px;
      font: inherit;
      resize: vertical;
      min-height: 80px;
      background: rgba(255,255,255,.8);
      color: var(--ink);
    }
    textarea:focus, input[type=file]:focus {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }
    button {
      background: linear-gradient(135deg, var(--accent), #115e59);
      color: white;
      font-weight: 700;
      cursor: pointer;
    }
    button:hover { filter: brightness(1.03); }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      margin: 0;
      font-size: .94rem;
      line-height: 1.55;
      color: #27313a;
    }
    audio {
      width: 100%;
      margin-top: 12px;
    }
    .status {
      color: var(--muted);
      font-size: .92rem;
    }
    .pipeline {
      display: grid;
      gap: 14px;
    }
    .stage {
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 14px 16px;
      background: rgba(255, 255, 255, 0.72);
    }
    .stage-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
      margin-bottom: 10px;
    }
    .stage-title {
      font-weight: 800;
      font-size: 0.94rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
    }
    .badge {
      display: inline-flex;
      align-items: center;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(15, 118, 110, 0.12);
      color: #0f5a54;
      font-size: 0.78rem;
      font-weight: 700;
    }
    .value {
      white-space: pre-wrap;
      word-break: break-word;
      color: #27313a;
      line-height: 1.55;
      font-size: 0.95rem;
    }
    .meta {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-top: 8px;
    }
    .meta-item {
      padding: 10px 12px;
      border-radius: 14px;
      background: rgba(255, 249, 240, 0.75);
      border: 1px solid rgba(29, 35, 42, 0.08);
    }
    .meta-label {
      display: block;
      font-size: 0.78rem;
      color: var(--muted);
      margin-bottom: 4px;
    }
    .meta-value {
      font-weight: 700;
      color: var(--ink);
      font-size: 0.92rem;
      word-break: break-word;
    }
    .timing-list {
      display: grid;
      gap: 8px;
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .timing-list li {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 8px 0;
      border-bottom: 1px solid rgba(29, 35, 42, 0.08);
      font-size: 0.92rem;
    }
    .timing-list li:last-child {
      border-bottom: 0;
    }
    .audio-link {
      display: inline-block;
      margin-top: 8px;
      color: var(--accent);
      text-decoration: none;
      font-weight: 700;
    }
    @media (max-width: 860px) {
      .grid { grid-template-columns: 1fr; }
      h1 { max-width: 100%; }
      .meta { grid-template-columns: 1fr; }
    }
    /* KB section */
    .kb-section { margin-top: 32px; }
    .kb-section h2 { font-size: 1.1rem; font-weight: 800; text-transform: uppercase; letter-spacing: .08em; color: var(--accent); margin: 0 0 14px; }
    .kb-form { display: grid; gap: 10px; margin-bottom: 18px; }
    .kb-form input, .kb-form textarea { width: 100%; border-radius: 14px; border: 1px solid var(--border); padding: 12px 14px; font: inherit; background: rgba(255,255,255,.8); color: var(--ink); }
    .kb-form textarea { min-height: 80px; resize: vertical; }
    .kb-form button { width: auto; padding: 12px 24px; border-radius: 14px; background: linear-gradient(135deg, var(--accent), #115e59); color: white; font-weight: 700; cursor: pointer; border: none; font: inherit; }
    .kb-list { display: grid; gap: 10px; }
    .kb-entry { border: 1px solid var(--border); border-radius: 16px; padding: 14px 16px; background: rgba(255,255,255,.72); display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
    .kb-entry-body { flex: 1; min-width: 0; }
    .kb-entry-title { font-weight: 700; font-size: .95rem; margin-bottom: 4px; word-break: break-word; }
    .kb-entry-content { font-size: .88rem; color: var(--muted); white-space: pre-wrap; word-break: break-word; }
    .kb-delete { background: none; border: 1px solid rgba(194,65,12,.4); color: var(--accent-2); border-radius: 10px; padding: 6px 12px; cursor: pointer; font: inherit; font-size: .82rem; font-weight: 700; white-space: nowrap; }
    .kb-delete:hover { background: rgba(194,65,12,.08); }
    .kb-empty { color: var(--muted); font-size: .92rem; }
  </style>
</head>
<body>
  <main class="shell">
    <section class="hero">
      <div class="eyebrow">Phase 1 demo</div>
      <h1>Visual AI Companion</h1>
      <p class="sub">
        Upload an image of a question, paragraph, document, or diagram. The backend will OCR it, infer intent, generate a response, and return speech audio that plays in your browser.
      </p>
    </section>
    <section class="grid">
      <div class="card">
        <div class="drop">
          <form id="capture-form">
            <div class="row">
              <input type="file" name="image" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp" required />
              <textarea name="prompt" placeholder="Optional: tell the AI what to do — e.g. 'Solve this step by step' or 'Summarize this paragraph'"></textarea>
              <button id="submit-button" type="submit">Analyze image</button>
            </div>
          </form>
          <div class="status" id="status">Ready.</div>
        </div>
      </div>
      <div class="card">
        <div class="pipeline">
          <div class="stage">
            <div class="stage-head">
              <div class="stage-title">Vision Output</div>
              <div class="badge" id="ocr-badge">Waiting</div>
            </div>
            <div class="value" id="ocr-text">No OCR result yet.</div>
          </div>

          <div class="stage">
            <div class="stage-head">
              <div class="stage-title">Intent Layer</div>
              <div class="badge" id="intent-badge">Waiting</div>
            </div>
            <div class="value" id="intent-text">No intent detected yet.</div>
          </div>

          <div class="stage">
            <div class="stage-head">
              <div class="stage-title">AI Response</div>
              <div class="badge" id="llm-badge">Waiting</div>
            </div>
            <div class="value" id="llm-answer">No AI response yet.</div>
          </div>

          <div class="stage">
            <div class="stage-head">
              <div class="stage-title">Audio Artifact</div>
              <div class="badge" id="audio-badge">Waiting</div>
            </div>
            <div class="value" id="audio-path">No audio file yet.</div>
            <a id="audio-link" class="audio-link" href="#" style="display:none;">Open audio file</a>
            <audio id="player" controls></audio>
          </div>

          <div class="stage">
            <div class="stage-head">
              <div class="stage-title">Timing</div>
              <div class="badge" id="timing-badge">Waiting</div>
            </div>
            <ul class="timing-list" id="timing-list">
              <li><span>total_ms</span><strong>-</strong></li>
            </ul>
          </div>
        </div>
      </div>
    </section>
    <section class="card kb-section">
      <h2>Knowledge Base</h2>
      <div class="kb-form">
        <input id="kb-title" type="text" placeholder="Title (e.g. What is supervised learning?)" />
        <textarea id="kb-content" placeholder="Content / answer / explanation..."></textarea>
        <button onclick="addKBEntry()">Add to Knowledge Base</button>
      </div>
      <div class="kb-list" id="kb-list"><p class="kb-empty">No entries yet.</p></div>
    </section>
  </main>
  <script>
    const form = document.getElementById("capture-form");
    const submitButton = document.getElementById("submit-button");
    const statusEl = document.getElementById("status");
    const ocrBadge = document.getElementById("ocr-badge");
    const intentBadge = document.getElementById("intent-badge");
    const llmBadge = document.getElementById("llm-badge");
    const audioBadge = document.getElementById("audio-badge");
    const timingBadge = document.getElementById("timing-badge");
    const ocrText = document.getElementById("ocr-text");
    const intentText = document.getElementById("intent-text");
    const llmAnswer = document.getElementById("llm-answer");
    const audioPath = document.getElementById("audio-path");
    const audioLink = document.getElementById("audio-link");
    const timingList = document.getElementById("timing-list");
    const player = document.getElementById("player");

    function setBadge(el, text) {
      el.textContent = text;
    }

    function setWaitingState() {
      setBadge(ocrBadge, "Waiting");
      setBadge(intentBadge, "Waiting");
      setBadge(llmBadge, "Waiting");
      setBadge(audioBadge, "Waiting");
      setBadge(timingBadge, "Waiting");
      ocrText.textContent = "No vision result yet.";
      intentText.textContent = "No intent detected yet.";
      llmAnswer.textContent = "No AI response yet.";
      audioPath.textContent = "No audio file yet.";
      audioLink.style.display = "none";
      audioLink.href = "#";
      timingList.innerHTML = '<li><span>total_ms</span><strong>-</strong></li>';
    }

    function renderTimings(timing) {
      const entries = Object.entries(timing || {});
      if (!entries.length) {
        timingList.innerHTML = '<li><span>total_ms</span><strong>-</strong></li>';
        return;
      }
      timingList.innerHTML = entries
        .map(([key, value]) => `<li><span>${key}</span><strong>${value} ms</strong></li>`)
        .join("");
    }

    setWaitingState();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fileInput = form.querySelector('input[type="file"]');
      const promptInput = form.querySelector('textarea[name="prompt"]');
      if (!fileInput.files.length) return;
      const formData = new FormData();
      formData.append("image", fileInput.files[0]);
      formData.append("request_id", crypto.randomUUID());
      if (promptInput && promptInput.value.trim()) {
        formData.append("prompt", promptInput.value.trim());
      }
      statusEl.textContent = "Processing image...";
      submitButton.disabled = true;
      submitButton.textContent = "Analyzing...";
      setWaitingState();
      player.removeAttribute("src");
      player.load();

      try {
        const response = await fetch("/api/v1/capture", {
          method: "POST",
          body: formData
        });
        const payload = await response.json();
        if (!response.ok) {
          statusEl.textContent = payload?.detail?.error?.message || "Request failed.";
          setBadge(ocrBadge, "Error");
          setBadge(intentBadge, "Error");
          setBadge(llmBadge, "Error");
          setBadge(audioBadge, "Error");
          setBadge(timingBadge, "Error");
          ocrText.textContent = payload?.detail?.error?.message || "The pipeline failed.";
          return;
        }
        statusEl.textContent = "Completed. Playing audio.";
        setBadge(ocrBadge, "Complete");
        setBadge(intentBadge, "Complete");
        setBadge(llmBadge, "Complete");
        setBadge(audioBadge, "Complete");
        setBadge(timingBadge, "Complete");
        ocrText.textContent = payload?.content?.text || "(no text extracted)";
        intentText.textContent = `${payload?.intent?.type || "-"} (confidence: ${payload?.intent?.confidence ?? "-"})`;
        llmAnswer.textContent = payload?.answer || "";
        audioPath.textContent = payload?.audio?.path || "No audio file yet.";
        if (payload?.audio?.url) {
          audioLink.href = payload.audio.url;
          audioLink.style.display = "inline-block";
          audioLink.textContent = "Open audio file";
          player.src = payload.audio.url;
        }
        renderTimings(payload?.timing);
        await player.play();
      } catch (error) {
        statusEl.textContent = "Request failed.";
        setBadge(ocrBadge, "Error");
        setBadge(intentBadge, "Error");
        setBadge(llmBadge, "Error");
        setBadge(audioBadge, "Error");
        setBadge(timingBadge, "Error");
        ocrText.textContent = String(error);
      } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Analyze image";
      }
    });
    // ── Knowledge Base ────────────────────────────────────────────────────
    async function loadKB() {
      const list = document.getElementById("kb-list");
      const entries = await fetch("/api/v1/kb").then(r => r.json()).catch(() => []);
      if (!entries.length) { list.innerHTML = '<p class="kb-empty">No entries yet.</p>'; return; }
      list.innerHTML = entries.map(e => `
        <div class="kb-entry" id="kb-${e.id}">
          <div class="kb-entry-body">
            <div class="kb-entry-title">${escHtml(e.title)}</div>
            <div class="kb-entry-content">${escHtml(e.content)}</div>
          </div>
          <button class="kb-delete" onclick="deleteKBEntry('${e.id}')">Delete</button>
        </div>`).join("");
    }
    async function addKBEntry() {
      const title = document.getElementById("kb-title").value.trim();
      const content = document.getElementById("kb-content").value.trim();
      if (!title || !content) { alert("Both title and content are required."); return; }
      await fetch("/api/v1/kb", { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({ title, content }) });
      document.getElementById("kb-title").value = "";
      document.getElementById("kb-content").value = "";
      loadKB();
    }
    async function deleteKBEntry(id) {
      await fetch(`/api/v1/kb/${id}`, { method: "DELETE" });
      loadKB();
    }
    function escHtml(s) {
      return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    }
    loadKB();
  </script>
</body>
</html>
"""
    return html.replace("__APP_NAME__", settings.app_name)
