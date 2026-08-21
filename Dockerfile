FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DOCTR_MULTIPROCESSING_DISABLE=TRUE \
    ONEDNN_PRIMITIVE_CACHE_CAPACITY=1 \
    HF_HOME=/opt/huggingface \
    HUGGINGFACE_HUB_CACHE=/opt/huggingface/hub \
    XDG_CACHE_HOME=/opt/cache \
    HF_HUB_DISABLE_TELEMETRY=1 \
    HF_HUB_DISABLE_PROGRESS_BARS=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       espeak-ng \
       libgomp1 \
       libgl1 \
       libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

RUN mkdir -p /opt/huggingface /opt/cache \
    && python -c "from pocket_tts import TTSModel; model = TTSModel.load_model(language='english'); model.get_state_for_audio_prompt('alba')" \
    && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')" \
    && rm -rf /opt/cache/*

COPY backend /app/backend
COPY samples /app/samples

ENV PYTHONPATH=/app/backend

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
