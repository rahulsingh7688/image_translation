# 🐳 Docker Quick Start - Copy & Paste Commands

Quick reference for deploying the PDF translation application with Docker.

---

## ⚡ Fastest Start (CPU)

```bash
# One command to rule them all
docker-compose up -d pdf-translator-cpu && echo "✅ App running at http://localhost:7860"
```

---

## 🚀 Quick Commands

### Build & Run (CPU)
```bash
# Build
docker build -t pdf-translator .

# Run
docker run -d --name pdf-translator -p 7860:7860 \
  -v $(pwd)/work:/app/work \
  --restart unless-stopped \
  pdf-translator

# Access
open http://localhost:7860
```

### Build & Run (GPU)
```bash
# Build
docker build -f Dockerfile.gpu -t pdf-translator-gpu .

# Run
docker run -d --name pdf-translator-gpu --gpus all -p 7861:7860 \
  -v $(pwd)/work:/app/work \
  --restart unless-stopped \
  pdf-translator-gpu

# Access
open http://localhost:7861
```

---

## 🎼 Docker Compose Commands

### Start Services
```bash
# CPU version
docker-compose up -d pdf-translator-cpu

# GPU version
docker-compose --profile gpu up -d pdf-translator-gpu

# View logs
docker-compose logs -f
```

### Stop Services
```bash
# Stop
docker-compose stop

# Stop and remove
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Restart Services
```bash
docker-compose restart
```

---

## 📊 Management Commands

### View Status
```bash
# List running containers
docker ps

# View logs
docker logs -f pdf-translator

# Check resource usage
docker stats pdf-translator

# Health check
docker inspect --format='{{.State.Health.Status}}' pdf-translator
```

### Control Container
```bash
# Stop
docker stop pdf-translator

# Start
docker start pdf-translator

# Restart
docker restart pdf-translator

# Remove
docker rm -f pdf-translator
```

### Execute Commands
```bash
# Open shell
docker exec -it pdf-translator bash

# Run Python command
docker exec pdf-translator python -c "import torch; print(torch.cuda.is_available())"

# Check GPU
docker exec pdf-translator nvidia-smi
```

---

## 🔧 Troubleshooting

### Port Already in Use
```bash
# Use different port
docker run -p 8080:7860 pdf-translator

# Or stop conflicting container
docker stop $(docker ps -q --filter "publish=7860")
```

### Permission Issues
```bash
# Fix permissions
chmod -R 777 work output_pdfs temp

# Or run as current user
docker run --user $(id -u):$(id -g) -p 7860:7860 pdf-translator
```

### Out of Memory
```bash
# Limit memory
docker run --memory=8g --memory-swap=8g pdf-translator

# Or reduce batch size
docker run -e DEFAULT_BATCH_SIZE=4 pdf-translator
```

### GPU Not Working
```bash
# Test GPU
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Check nvidia-docker
docker run --rm --gpus all ubuntu nvidia-smi
```

### Clean Up
```bash
# Remove stopped containers
docker container prune -f

# Remove unused images
docker image prune -a -f

# Remove unused volumes
docker volume prune -f

# Clean everything
docker system prune -a -f --volumes
```

---

## 📦 Batch Processing

### CPU Batch
```bash
# Start batch processor
docker-compose --profile batch up -d batch-processor-cpu

# Run batch translation
docker exec batch-processor-cpu python batch_translate.py \
  /app/work/input /app/work/output --verbose

# View results
ls -lh work/output/
```

### GPU Batch
```bash
# Start GPU batch processor
docker-compose --profile batch-gpu up -d batch-processor-gpu

# Run batch translation
docker exec batch-processor-gpu python batch_translate.py \
  /app/work/input /app/work/output --use-gpu --batch-size 32 --verbose
```

---

## 🎯 Common Workflows

### Development
```bash
# Build and run with live code
docker run -p 7860:7860 \
  -v $(pwd):/app \
  -v $(pwd)/work:/app/work \
  pdf-translator
```

### Production
```bash
# Build
docker build -t pdf-translator:v1.0 .

# Run with restart policy
docker run -d \
  --name pdf-translator-prod \
  -p 7860:7860 \
  -v /data/work:/app/work \
  --restart unless-stopped \
  --memory=8g \
  pdf-translator:v1.0
```

### Testing
```bash
# Build
docker build -t pdf-translator:test .

# Run tests
docker run --rm pdf-translator:test python test_gpu_setup.py

# Interactive testing
docker run -it --rm pdf-translator:test bash
```

---

## 🌐 Access URLs

| Service | URL | Port |
|---------|-----|------|
| CPU App | http://localhost:7860 | 7860 |
| GPU App | http://localhost:7861 | 7861 |
| Health Check | http://localhost:7860/_stcore/health | 7860 |

---

## 📝 Environment Variables

```bash
# Set environment variables
docker run -p 7860:7860 \
  -e USE_GPU_TRANSLATION=false \
  -e DEFAULT_BATCH_SIZE=8 \
  -e STREAMLIT_SERVER_PORT=7860 \
  pdf-translator
```

| Variable | Default | Description |
|----------|---------|-------------|
| `USE_GPU_TRANSLATION` | true | Enable GPU |
| `DEFAULT_BATCH_SIZE` | 8/16 | Batch size |
| `STREAMLIT_SERVER_PORT` | 7860 | Port |
| `CUDA_VISIBLE_DEVICES` | 0 | GPU ID |

---

## 🎉 Success Checklist

✅ **Build image**: `docker build -t pdf-translator .`  
✅ **Run container**: `docker run -p 7860:7860 pdf-translator`  
✅ **Access app**: http://localhost:7860  
✅ **Upload PDF**: Test with sample file  
✅ **Download result**: Verify translation works  

---

## 📞 Quick Help

```bash
# View all commands
docker --help

# View run options
docker run --help

# View compose commands
docker-compose --help

# Check Docker version
docker --version
docker-compose --version
```

---

## 🚀 One-Liner Deployments

### CPU (Quick Test)
```bash
docker run -d --name pdf-translator -p 7860:7860 -v $(pwd)/work:/app/work --restart unless-stopped $(docker build -q .) && echo "✅ Running at http://localhost:7860"
```

### GPU (Quick Test)
```bash
docker run -d --name pdf-translator-gpu --gpus all -p 7861:7860 -v $(pwd)/work:/app/work --restart unless-stopped $(docker build -q -f Dockerfile.gpu .) && echo "✅ Running at http://localhost:7861"
```

### Production (Docker Compose)
```bash
docker-compose up -d && docker-compose logs -f
```

---

**Ready to go!** 🎊

Choose your deployment method and start translating PDFs in Docker! 🚀
