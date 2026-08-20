from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from .api.capture import router as capture_router
from .api.health import router as health_router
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
    :root {{
      color-scheme: light;
      --bg: #f4efe6;
      --panel: #fff9f0;
      --ink: #1d232a;
      --muted: #5e6872;
      --accent: #0f766e;
      --accent-2: #c2410c;
      --border: rgba(29, 35, 42, 0.14);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at top left, rgba(194, 65, 12, 0.18), transparent 28%),
        radial-gradient(circle at bottom right, rgba(15, 118, 110, 0.18), transparent 32%),
        var(--bg);
      color: var(--ink);
      min-height: 100vh;
    }}
    .shell {{
      max-width: 980px;
      margin: 0 auto;
      padding: 40px 20px 56px;
    }}
    .hero {{
      display: grid;
      gap: 12px;
      margin-bottom: 28px;
    }}
    .eyebrow {{
      letter-spacing: .18em;
      text-transform: uppercase;
      color: var(--accent-2);
      font-size: 12px;
      font-weight: 700;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(2.5rem, 6vw, 4.8rem);
      line-height: .94;
      max-width: 12ch;
    }}
    .sub {{
      color: var(--muted);
      max-width: 64ch;
      font-size: 1.02rem;
      line-height: 1.6;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1.1fr .9fr;
      gap: 20px;
    }}
    .card {{
      background: rgba(255, 249, 240, .86);
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 20px;
      box-shadow: 0 16px 50px rgba(29, 35, 42, 0.08);
      backdrop-filter: blur(8px);
    }}
    .drop {{
      border: 1.5px dashed rgba(15, 118, 110, .5);
      border-radius: 20px;
      padding: 22px;
      background: rgba(255,255,255,.62);
    }}
    .row {{
      display: grid;
      gap: 12px;
      margin-top: 14px;
    }}
    input[type=file], button {{
      width: 100%;
      border-radius: 14px;
      border: 1px solid var(--border);
      padding: 14px 16px;
      font: inherit;
    }}
    button {{
      background: linear-gradient(135deg, var(--accent), #115e59);
      color: white;
      font-weight: 700;
      cursor: pointer;
    }}
    button:hover {{ filter: brightness(1.03); }}
    pre {{
      white-space: pre-wrap;
      word-break: break-word;
      margin: 0;
      font-size: .94rem;
      line-height: 1.55;
      color: #27313a;
    }}
    audio {{
      width: 100%;
      margin-top: 12px;
    }}
    .status {{
      color: var(--muted);
      font-size: .92rem;
    }}
    @media (max-width: 860px) {{
      .grid {{ grid-template-columns: 1fr; }}
      h1 {{ max-width: 100%; }}
    }}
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
              <button type="submit">Analyze image</button>
            </div>
          </form>
          <div class="status" id="status">Ready.</div>
        </div>
      </div>
      <div class="card">
        <strong>Result</strong>
        <pre id="result">No response yet.</pre>
        <audio id="player" controls></audio>
      </div>
    </section>
  </main>
  <script>
    const form = document.getElementById("capture-form");
    const statusEl = document.getElementById("status");
    const resultEl = document.getElementById("result");
    const player = document.getElementById("player");

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fileInput = form.querySelector('input[type="file"]');
      if (!fileInput.files.length) return;
      const formData = new FormData();
      formData.append("image", fileInput.files[0]);
      formData.append("request_id", crypto.randomUUID());
      statusEl.textContent = "Processing image...";
      resultEl.textContent = "Working...";
      player.removeAttribute("src");
      player.load();

      try {
        const response = await fetch("/api/v1/capture", {
          method: "POST",
          body: formData
        });
        const payload = await response.json();
        resultEl.textContent = JSON.stringify(payload, null, 2);
        if (!response.ok) {
          statusEl.textContent = payload?.detail?.error?.message || "Request failed.";
          return;
        }
        statusEl.textContent = "Completed. Playing audio.";
        player.src = payload.audio.url;
        await player.play();
      } catch (error) {
        statusEl.textContent = "Request failed.";
        resultEl.textContent = String(error);
      }
    });
  </script>
</body>
</html>
"""
    return html.replace("__APP_NAME__", settings.app_name)
