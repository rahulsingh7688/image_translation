# 📋 Commands Reference - Quick Copy & Paste

All commands you need for your GPU-accelerated PDF translation app.

---

## 🚀 Starting the Application

### Web Interface (Primary Method)
```bash
streamlit run app.py
```

### Alternative (If streamlit not in PATH)
```bash
/Users/rahul/miniconda3/bin/python -m streamlit run app.py
```

### Access URLs
- Local: http://localhost:8501
- Network: http://10.66.1.236:8501

---

## 🧪 Testing

### Quick Test
```bash
python -c "from PDF_Translate.gpu_translator import GPUTranslator; t = GPUTranslator(); print(t.translate_single('Hello world', 'en', 'hi'))"
```

### Full Test Suite
```bash
python test_gpu_setup.py
```

### Expected Output
```
4/5 tests passed
✅ Basic Imports: PASS
❌ GPU Availability: FAIL (normal on macOS)
✅ Translation Models: PASS
✅ GPU Translator: PASS
✅ PDF Processing: PASS
```

---

## 📄 Single PDF Translation

### Using Web Interface
1. Open http://localhost:8501
2. Upload PDF
3. Configure and translate

### Using Command Line (if available)
```bash
python pdf_translate_unified.py \
  --input samples/Test3.pdf \
  --output output_pdfs/result.pdf \
  --mode hybrid \
  --translate en->hi
```

---

## 📦 Batch Processing

### Basic Batch Processing
```bash
python batch_translate.py input_folder output_folder
```

### With Custom Settings
```bash
python batch_translate.py input_folder output_folder \
    --mode hybrid \
    --translate-dir en->hi \
    --batch-size 8 \
    --verbose
```

### All Options
```bash
python batch_translate.py input_folder output_folder \
    --mode hybrid \
    --translate-dir en->hi \
    --erase-mode redact \
    --batch-size 8 \
    --skip-ocr \
    --lang hin+eng \
    --dpi 1000 \
    --optimize 3 \
    --verbose
```

### View Batch Report
```bash
cat output_folder/batch_report.json
```

---

## 🔧 Troubleshooting Commands

### Check Python Version
```bash
python --version
```

### Check Python Path
```bash
which python
```

### Check Installed Packages
```bash
pip list | grep -E "torch|transformers|pymupdf|streamlit"
```

### Check GPU Availability
```bash
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
```

### Verify PyMuPDF
```bash
python -c "import fitz; print('PyMuPDF OK')"
```

### Test Translation
```bash
python -c "
from PDF_Translate.gpu_translator import GPUTranslator
t = GPUTranslator()
result = t.translate_single('Test', 'en', 'hi')
print(f'Translation: {result}')
stats = t.get_stats()
print(f'Speed: {stats[\"texts_per_second\"]:.1f} texts/sec')
"
```

---

## 📊 Performance Monitoring

### Check Running Processes
```bash
ps aux | grep streamlit
```

### Monitor System Resources
```bash
top -o cpu
```

### Check Disk Space
```bash
df -h
```

### Check Model Cache Size
```bash
du -sh ~/.cache/huggingface
```

---

## 🛠️ Maintenance Commands

### Update Dependencies
```bash
pip install --upgrade streamlit torch transformers
```

### Clear Model Cache (if needed)
```bash
rm -rf ~/.cache/huggingface/hub
```

### Reinstall Package
```bash
pip uninstall googletrans -y
pip install googletrans==4.0.0rc1
pip install legacy-cgi
```

### Clean Temporary Files
```bash
rm -rf temp/*.pdf
rm -rf work/output_pdfs/*.pdf
```

---

## 📝 Common Workflows

### Workflow 1: Quick Single PDF
```bash
# Start app
streamlit run app.py

# In browser:
# 1. Upload PDF
# 2. Mode: hybrid
# 3. Batch size: 8
# 4. Click "Run translation"
```

### Workflow 2: Batch Process Folder
```bash
# Process all PDFs in folder
python batch_translate.py ./my_pdfs ./translated \
    --mode hybrid \
    --batch-size 8 \
    --verbose

# Check results
ls -lh translated/
cat translated/batch_report.json
```

### Workflow 3: Test Different Modes
```bash
# Use "all" mode to compare
python batch_translate.py ./test_pdf ./output \
    --mode all \
    --batch-size 8

# Compare results
ls -lh output/
```

### Workflow 4: High-Quality OCR
```bash
python batch_translate.py ./scanned_pdfs ./output \
    --mode hybrid \
    --lang hin+eng \
    --dpi 1000 \
    --optimize 3 \
    --batch-size 4 \
    --verbose
```

---

## 🔍 Debugging Commands

### Check App Logs
```bash
# If running in terminal, logs appear there
# Or check Streamlit logs
tail -f ~/.streamlit/logs/*.log
```

### Test Individual Components

#### Test PDF Reading
```bash
python -c "
import fitz
doc = fitz.open('9789390595600_test.pdf')
print(f'Pages: {len(doc)}')
print(f'First page text: {doc[0].get_text()[:100]}')
"
```

#### Test Translation
```bash
python -c "
from PDF_Translate.textlayer import translate_text
result = translate_text('Hello world', 'en', 'hi')
print(f'Result: {result}')
"
```

#### Test OCR (if installed)
```bash
ocrmypdf --version
tesseract --version
```

---

## 📦 Installation Commands (Reference)

### Core Dependencies
```bash
pip install streamlit pymupdf pillow googletrans nest_asyncio
```

### GPU/Translation Dependencies
```bash
pip install torch torchvision torchaudio
pip install transformers sentencepiece sacremoses accelerate tqdm
```

### Python 3.13 Compatibility
```bash
pip install legacy-cgi
```

### All at Once
```bash
pip install -r requirements.txt
pip install legacy-cgi
```

---

## 🎯 Quick Reference

### Start App
```bash
streamlit run app.py
```

### Test Setup
```bash
python test_gpu_setup.py
```

### Batch Process
```bash
python batch_translate.py input output --verbose
```

### Check Status
```bash
python -c "import torch; from PDF_Translate.gpu_translator import GPUTranslator; print('✅ Ready')"
```

---

## 💡 Pro Tips

### Tip 1: Faster Subsequent Runs
Models are cached after first download. Subsequent runs are much faster.

### Tip 2: Optimal Batch Size
```bash
# For 8GB RAM
--batch-size 8

# For 16GB+ RAM
--batch-size 16

# For 4GB RAM
--batch-size 4
```

### Tip 3: Skip OCR for Text PDFs
```bash
python batch_translate.py input output --skip-ocr
```

### Tip 4: Monitor Progress
```bash
# Use --verbose flag
python batch_translate.py input output --verbose
```

### Tip 5: Compare Modes
```bash
# Use "all" mode to see which works best
python batch_translate.py input output --mode all
```

---

## 🚨 Emergency Commands

### Kill Streamlit Process
```bash
pkill -f streamlit
```

### Force Stop All Python
```bash
pkill -9 python
```

### Restart Fresh
```bash
pkill -f streamlit
sleep 2
streamlit run app.py
```

### Clear Everything and Restart
```bash
pkill -f streamlit
rm -rf ~/.streamlit/cache
rm -rf temp/*.pdf
streamlit run app.py
```

---

## 📞 Support Commands

### Get System Info
```bash
python -c "
import sys, platform, torch
print(f'Python: {sys.version}')
print(f'Platform: {platform.system()} {platform.machine()}')
print(f'PyTorch: {torch.__version__}')
print(f'CUDA: {torch.cuda.is_available()}')
"
```

### Get Package Versions
```bash
pip list | grep -E "torch|transformers|streamlit|pymupdf"
```

### Export Environment
```bash
pip freeze > installed_packages.txt
```

---

## ✅ Verification Checklist

Run these to verify everything works:

```bash
# 1. Check Python
python --version

# 2. Check imports
python -c "import fitz, torch, transformers, streamlit; print('✅ All imports OK')"

# 3. Check GPU translator
python -c "from PDF_Translate.gpu_translator import GPUTranslator; print('✅ GPU translator OK')"

# 4. Test translation
python -c "from PDF_Translate.gpu_translator import GPUTranslator; t = GPUTranslator(); print(t.translate_single('Test', 'en', 'hi'))"

# 5. Start app
streamlit run app.py
```

If all commands succeed, you're ready to go! 🚀

---

**Last Updated**: January 7, 2026  
**Status**: Production Ready ✅
