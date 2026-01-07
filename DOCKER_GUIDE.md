# 🐳 Docker Deployment Guide

Complete guide for deploying the GPU-accelerated PDF translation application using Docker.

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Docker Files Overview](#docker-files-overview)
3. [Building Images](#building-images)
4. [Running Containers](#running-containers)
5. [Docker Compose](#docker-compose)
6. [GPU Support](#gpu-support)
7. [Volume Mounts](#volume-mounts)
8. [Environment Variables](#environment-variables)
9. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### CPU-Only Deployment (Recommended for most users)

```bash
# Build and run with Docker Compose
docker-compose up pdf-translator-cpu

# Or build and run manually
docker build -t pdf-translator:cpu .
docker run -p 7860:7860 -v $(pwd)/work:/app/work pdf-translator:cpu
```

Access the app at: **http://localhost:7860**

### GPU-Enabled Deployment (Requires NVIDIA GPU)

```bash
# Build and run with Docker Compose
docker-compose --profile gpu up pdf-translator-gpu

# Or build and run manually
docker build -f Dockerfile.gpu -t pdf-translator:gpu .
docker run --gpus all -p 7861:7860 -v $(pwd)/work:/app/work pdf-translator:gpu
```

Access the app at: **http://localhost:7861**

---

## 📁 Docker Files Overview

### Dockerfile (CPU Version)
- **Base**: Python 3.12-slim
- **Features**: CPU-accelerated translation, OCR support
- **Size**: ~2-3 GB
- **Performance**: 10-20x faster than Google Translate
- **Use Case**: General purpose, no GPU required

### Dockerfile.gpu (GPU Version)
- **Base**: nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04
- **Features**: GPU-accelerated translation, CUDA support
- **Size**: ~5-6 GB
- **Performance**: 30-50x faster than Google Translate
- **Use Case**: High-performance, requires NVIDIA GPU

### docker-compose.yml
- **Services**: CPU, GPU, and batch processing variants
- **Features**: Easy deployment, volume management, health checks
- **Use Case**: Production deployments

---

## 🔨 Building Images

### Build CPU Version
```bash
# Standard build
docker build -t pdf-translator:cpu .

# Build with custom tag
docker build -t myorg/pdf-translator:v1.0-cpu .

# Build with no cache (clean build)
docker build --no-cache -t pdf-translator:cpu .
```

### Build GPU Version
```bash
# Standard build
docker build -f Dockerfile.gpu -t pdf-translator:gpu .

# Build with custom tag
docker build -f Dockerfile.gpu -t myorg/pdf-translator:v1.0-gpu .

# Build with build args
docker build -f Dockerfile.gpu \
  --build-arg CUDA_VERSION=11.8.0 \
  -t pdf-translator:gpu .
```

### Build Both Versions
```bash
# Using docker-compose
docker-compose build pdf-translator-cpu
docker-compose build pdf-translator-gpu
```

---

## 🏃 Running Containers

### Basic Run (CPU)
```bash
docker run -p 7860:7860 pdf-translator:cpu
```

### Run with Volume Mounts
```bash
docker run -p 7860:7860 \
  -v $(pwd)/work:/app/work \
  -v $(pwd)/output_pdfs:/app/output_pdfs \
  -v $(pwd)/temp:/app/temp \
  pdf-translator:cpu
```

### Run with Environment Variables
```bash
docker run -p 7860:7860 \
  -e USE_GPU_TRANSLATION=false \
  -e DEFAULT_BATCH_SIZE=8 \
  -v $(pwd)/work:/app/work \
  pdf-translator:cpu
```

### Run in Background (Detached)
```bash
docker run -d \
  --name pdf-translator \
  -p 7860:7860 \
  -v $(pwd)/work:/app/work \
  --restart unless-stopped \
  pdf-translator:cpu
```

### Run GPU Version
```bash
docker run --gpus all \
  -p 7861:7860 \
  -v $(pwd)/work:/app/work \
  -e USE_GPU_TRANSLATION=true \
  -e DEFAULT_BATCH_SIZE=16 \
  pdf-translator:gpu
```

---

## 🎼 Docker Compose

### Start Services

#### CPU Version (Default)
```bash
# Start in foreground
docker-compose up pdf-translator-cpu

# Start in background
docker-compose up -d pdf-translator-cpu

# View logs
docker-compose logs -f pdf-translator-cpu
```

#### GPU Version
```bash
# Start GPU service
docker-compose --profile gpu up pdf-translator-gpu

# Start in background
docker-compose --profile gpu up -d pdf-translator-gpu
```

#### Batch Processing
```bash
# CPU batch processor
docker-compose --profile batch up batch-processor-cpu

# GPU batch processor
docker-compose --profile batch-gpu up batch-processor-gpu
```

### Stop Services
```bash
# Stop specific service
docker-compose stop pdf-translator-cpu

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### View Logs
```bash
# Follow logs
docker-compose logs -f pdf-translator-cpu

# Last 100 lines
docker-compose logs --tail=100 pdf-translator-cpu

# All services
docker-compose logs -f
```

### Restart Services
```bash
# Restart specific service
docker-compose restart pdf-translator-cpu

# Restart all
docker-compose restart
```

---

## 🎮 GPU Support

### Prerequisites

1. **NVIDIA GPU** with CUDA support
2. **NVIDIA Drivers** installed on host
3. **nvidia-docker2** or **Docker with GPU support**

### Install nvidia-docker (Ubuntu/Debian)
```bash
# Add NVIDIA package repositories
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

# Install nvidia-docker2
sudo apt-get update
sudo apt-get install -y nvidia-docker2

# Restart Docker
sudo systemctl restart docker
```

### Verify GPU Access
```bash
# Test GPU access
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Test with your image
docker run --rm --gpus all pdf-translator:gpu \
  python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### GPU Configuration

#### Specify GPU Device
```bash
# Use specific GPU
docker run --gpus '"device=0"' pdf-translator:gpu

# Use multiple GPUs
docker run --gpus '"device=0,1"' pdf-translator:gpu

# Use all GPUs
docker run --gpus all pdf-translator:gpu
```

#### Limit GPU Memory
```bash
docker run --gpus all \
  --memory=8g \
  --memory-swap=8g \
  pdf-translator:gpu
```

---

## 💾 Volume Mounts

### Recommended Volume Structure
```bash
docker run -p 7860:7860 \
  -v $(pwd)/work:/app/work \              # Input/output PDFs
  -v $(pwd)/output_pdfs:/app/output_pdfs \ # Translated PDFs
  -v $(pwd)/temp:/app/temp \               # Temporary files
  -v $(pwd)/assets:/app/assets \           # Custom fonts (optional)
  pdf-translator:cpu
```

### Volume Purposes

| Volume | Purpose | Required |
|--------|---------|----------|
| `/app/work` | Input PDFs and batch processing | Recommended |
| `/app/output_pdfs` | Translated PDF outputs | Recommended |
| `/app/temp` | Temporary OCR files | Optional |
| `/app/assets` | Custom fonts | Optional |

### Using Named Volumes
```bash
# Create named volumes
docker volume create pdf-work
docker volume create pdf-output

# Use named volumes
docker run -p 7860:7860 \
  -v pdf-work:/app/work \
  -v pdf-output:/app/output_pdfs \
  pdf-translator:cpu
```

---

## ⚙️ Environment Variables

### Available Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `STREAMLIT_SERVER_PORT` | 7860 | Web interface port |
| `USE_GPU_TRANSLATION` | true | Enable GPU acceleration |
| `DEFAULT_BATCH_SIZE` | 8 (CPU) / 16 (GPU) | Translation batch size |
| `CUDA_VISIBLE_DEVICES` | 0 | GPU device ID |
| `PYTHONUNBUFFERED` | 1 | Python output buffering |

### Setting Environment Variables

#### Command Line
```bash
docker run -p 7860:7860 \
  -e USE_GPU_TRANSLATION=false \
  -e DEFAULT_BATCH_SIZE=4 \
  pdf-translator:cpu
```

#### Environment File
```bash
# Create .env file
cat > .env << EOF
USE_GPU_TRANSLATION=false
DEFAULT_BATCH_SIZE=8
STREAMLIT_SERVER_PORT=7860
EOF

# Use with docker run
docker run --env-file .env -p 7860:7860 pdf-translator:cpu

# Use with docker-compose
docker-compose --env-file .env up
```

---

## 🔧 Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Error: port 7860 is already allocated

# Solution: Use different port
docker run -p 8080:7860 pdf-translator:cpu

# Or stop conflicting container
docker ps
docker stop <container_id>
```

#### 2. Permission Denied on Volumes
```bash
# Error: Permission denied writing to /app/work

# Solution: Fix permissions
chmod -R 777 work output_pdfs temp

# Or run with user
docker run --user $(id -u):$(id -g) -p 7860:7860 pdf-translator:cpu
```

#### 3. GPU Not Detected
```bash
# Error: CUDA not available

# Check GPU access
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Verify nvidia-docker
docker run --rm --gpus all ubuntu nvidia-smi

# Check Docker GPU support
docker info | grep -i runtime
```

#### 4. Out of Memory
```bash
# Error: CUDA out of memory

# Solution: Reduce batch size
docker run -e DEFAULT_BATCH_SIZE=4 pdf-translator:gpu

# Or limit memory
docker run --memory=8g --memory-swap=8g pdf-translator:gpu
```

#### 5. Models Not Downloading
```bash
# Error: Failed to download models

# Solution: Pre-download models
docker run --rm -v model-cache:/root/.cache pdf-translator:cpu \
  python -c "from transformers import MarianTokenizer, MarianMTModel; \
  MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-en-hi'); \
  MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-en-hi')"
```

### Debugging Commands

#### Check Container Logs
```bash
# View logs
docker logs pdf-translator

# Follow logs
docker logs -f pdf-translator

# Last 100 lines
docker logs --tail=100 pdf-translator
```

#### Execute Commands in Container
```bash
# Open shell
docker exec -it pdf-translator bash

# Run Python command
docker exec pdf-translator python -c "import torch; print(torch.cuda.is_available())"

# Check disk space
docker exec pdf-translator df -h

# Check processes
docker exec pdf-translator ps aux
```

#### Inspect Container
```bash
# View container details
docker inspect pdf-translator

# View resource usage
docker stats pdf-translator

# View port mappings
docker port pdf-translator
```

---

## 📊 Performance Optimization

### CPU Version Optimization
```bash
# Increase batch size for more RAM
docker run -e DEFAULT_BATCH_SIZE=16 \
  --memory=16g \
  pdf-translator:cpu

# Use multiple workers (if supported)
docker run -e STREAMLIT_SERVER_MAX_UPLOAD_SIZE=1000 \
  pdf-translator:cpu
```

### GPU Version Optimization
```bash
# Maximize GPU usage
docker run --gpus all \
  -e DEFAULT_BATCH_SIZE=32 \
  -e CUDA_VISIBLE_DEVICES=0 \
  --memory=16g \
  pdf-translator:gpu

# Use multiple GPUs
docker run --gpus '"device=0,1"' \
  -e CUDA_VISIBLE_DEVICES=0,1 \
  pdf-translator:gpu
```

---

## 🚀 Production Deployment

### Using Docker Compose (Recommended)
```bash
# Production deployment
docker-compose -f docker-compose.yml up -d pdf-translator-cpu

# With GPU
docker-compose --profile gpu -f docker-compose.yml up -d pdf-translator-gpu

# Scale services (if needed)
docker-compose up -d --scale pdf-translator-cpu=3
```

### Behind Reverse Proxy (Nginx)
```nginx
server {
    listen 80;
    server_name pdf-translator.example.com;

    location / {
        proxy_pass http://localhost:7860;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Health Monitoring
```bash
# Check health status
docker inspect --format='{{.State.Health.Status}}' pdf-translator

# View health check logs
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' pdf-translator
```

---

## 📝 Example Workflows

### Workflow 1: Quick Test
```bash
# Build and run
docker build -t pdf-translator:cpu .
docker run -p 7860:7860 pdf-translator:cpu

# Access at http://localhost:7860
```

### Workflow 2: Production Deployment
```bash
# Build
docker build -t pdf-translator:cpu .

# Run with volumes and restart policy
docker run -d \
  --name pdf-translator-prod \
  -p 7860:7860 \
  -v /data/pdf-work:/app/work \
  -v /data/pdf-output:/app/output_pdfs \
  --restart unless-stopped \
  --memory=8g \
  pdf-translator:cpu
```

### Workflow 3: GPU Batch Processing
```bash
# Build GPU image
docker build -f Dockerfile.gpu -t pdf-translator:gpu .

# Run batch processor
docker run --gpus all \
  -v /data/input:/app/work/input \
  -v /data/output:/app/work/output \
  -e DEFAULT_BATCH_SIZE=32 \
  pdf-translator:gpu \
  python batch_translate.py /app/work/input /app/work/output --use-gpu --verbose
```

---

## 🎉 Success!

Your Docker deployment is ready. Choose the appropriate method:

- **Quick Test**: `docker run -p 7860:7860 pdf-translator:cpu`
- **Production**: `docker-compose up -d pdf-translator-cpu`
- **GPU**: `docker-compose --profile gpu up -d pdf-translator-gpu`

Access your app at **http://localhost:7860** and start translating! 🚀
