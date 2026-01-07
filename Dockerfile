# Multi-stage Dockerfile for GPU-Accelerated PDF Translation
# Supports both CPU and GPU modes

# ============================================
# Stage 1: Base Image with System Dependencies
# ============================================
FROM python:3.12-slim AS base

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# -------------------------------
# System build dependencies
# -------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    autoconf \
    automake \
    libtool \
    pkg-config \
    libleptonica-dev \
    ca-certificates \
    wget \
    curl \
 && rm -rf /var/lib/apt/lists/*

# -------------------------------
# Build jbig2enc from source
# -------------------------------
RUN git clone https://github.com/agl/jbig2enc.git && \
    cd jbig2enc && \
    ./autogen.sh && \
    ./configure && \
    make -j$(nproc) && \
    make install && \
    ldconfig && \
    cd / && rm -rf jbig2enc

# -------------------------------
# OCR & runtime dependencies
# -------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    ocrmypdf \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-hin \
    ghostscript \
    qpdf \
    pngquant \
    unpaper \
    fonts-noto \
    fonts-noto-cjk \
    fonts-noto-unhinted \
    fonts-noto-color-emoji \
    fonts-noto-extra \
    libglib2.0-0 \
    libgl1 \
    libgomp1 \
 && rm -rf /var/lib/apt/lists/*

# ============================================
# Stage 2: Python Dependencies
# ============================================
FROM base AS dependencies

WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install Python packages
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir legacy-cgi

# Pre-download translation models (optional, speeds up first run)
RUN python -c "from transformers import MarianTokenizer, MarianMTModel; \
    print('Downloading en->hi model...'); \
    MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-en-hi'); \
    MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-en-hi'); \
    print('Downloading hi->en model...'); \
    MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-hi-en'); \
    MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-hi-en'); \
    print('Models downloaded successfully')" || echo "Model download failed, will download on first use"

# ============================================
# Stage 3: Final Application Image
# ============================================
FROM base AS final

WORKDIR /app

# Copy Python packages from dependencies stage
COPY --from=dependencies /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=dependencies /usr/local/bin /usr/local/bin
COPY --from=dependencies /root/.cache /root/.cache

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p output_pdfs temp work/output_pdfs Notebook/temp && \
    chmod -R 777 output_pdfs temp work Notebook

# -------------------------------
# Streamlit configuration
# -------------------------------
ENV STREAMLIT_SERVER_PORT=7860 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_ENABLE_CORS=false \
    STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=true

# -------------------------------
# Application configuration
# -------------------------------
ENV PYTHONPATH=/app \
    USE_GPU_TRANSLATION=true \
    DEFAULT_BATCH_SIZE=8

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:7860/_stcore/health || exit 1

# Expose port
EXPOSE 7860

# Default command
CMD ["streamlit", "run", "app.py", "--server.port=7860", "--server.address=0.0.0.0"]
