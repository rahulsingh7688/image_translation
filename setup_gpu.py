#!/usr/bin/env python3
"""
GPU Setup Script for PDF Translation
Helps users install and configure GPU dependencies
"""

import subprocess
import sys
import torch
import platform
from pathlib import Path

def run_command(cmd, check=True):
    """Run a command and return the result"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=check)
        return result.stdout.strip(), result.stderr.strip()
    except subprocess.CalledProcessError as e:
        return None, e.stderr

def check_gpu_availability():
    """Check GPU availability and CUDA installation"""
    print("🔍 Checking GPU availability...")
    
    # Check if CUDA is available
    cuda_available = torch.cuda.is_available()
    print(f"CUDA available: {'✅ Yes' if cuda_available else '❌ No'}")
    
    if cuda_available:
        gpu_count = torch.cuda.device_count()
        print(f"GPU count: {gpu_count}")
        
        for i in range(gpu_count):
            gpu_name = torch.cuda.get_device_name(i)
            gpu_memory = torch.cuda.get_device_properties(i).total_memory / (1024**3)
            print(f"  GPU {i}: {gpu_name} ({gpu_memory:.1f} GB)")
    
    return cuda_available

def install_pytorch_gpu():
    """Install PyTorch with GPU support"""
    print("\n🚀 Installing PyTorch with GPU support...")
    
    system = platform.system().lower()
    
    if system == "linux":
        # For Linux with CUDA 11.8
        cmd = "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
    elif system == "windows":
        # For Windows with CUDA 11.8
        cmd = "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
    else:
        # For macOS or other systems (CPU only)
        print("⚠️  GPU acceleration not available on this platform, installing CPU version")
        cmd = "pip install torch torchvision torchaudio"
    
    print(f"Running: {cmd}")
    stdout, stderr = run_command(cmd)
    
    if stdout is not None:
        print("✅ PyTorch installation completed")
        return True
    else:
        print(f"❌ PyTorch installation failed: {stderr}")
        return False

def install_transformers():
    """Install transformers and related packages"""
    print("\n📦 Installing transformers and dependencies...")
    
    packages = [
        "transformers>=4.21.0",
        "sentencepiece",
        "sacremoses",
        "accelerate",
        "tqdm"
    ]
    
    for package in packages:
        print(f"Installing {package}...")
        stdout, stderr = run_command(f"pip install {package}")
        if stdout is not None:
            print(f"✅ {package} installed")
        else:
            print(f"❌ Failed to install {package}: {stderr}")
            return False
    
    return True

def download_models():
    """Download translation models"""
    print("\n🤖 Downloading translation models...")
    
    try:
        from transformers import MarianMTModel, MarianTokenizer, M2M100ForConditionalGeneration, M2M100Tokenizer
        
        models_to_download = [
            ("Helsinki-NLP/opus-mt-en-hi", "English to Hindi"),
            ("Helsinki-NLP/opus-mt-hi-en", "Hindi to English"),
            ("facebook/m2m100_418M", "Multilingual M2M100")
        ]
        
        for model_name, description in models_to_download:
            print(f"Downloading {description} ({model_name})...")
            try:
                if "m2m100" in model_name:
                    tokenizer = M2M100Tokenizer.from_pretrained(model_name)
                    model = M2M100ForConditionalGeneration.from_pretrained(model_name)
                else:
                    tokenizer = MarianTokenizer.from_pretrained(model_name)
                    model = MarianMTModel.from_pretrained(model_name)
                print(f"✅ {description} downloaded successfully")
            except Exception as e:
                print(f"⚠️  Failed to download {description}: {e}")
                print("   Model will be downloaded on first use")
        
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import transformers: {e}")
        return False

def test_gpu_translation():
    """Test GPU translation functionality"""
    print("\n🧪 Testing GPU translation...")
    
    try:
        from PDF_Translate.gpu_translator import GPUTranslator
        
        # Test with a simple text
        translator = GPUTranslator()
        test_text = "Hello, this is a test."
        
        print("Testing English to Hindi translation...")
        result = translator.translate_single(test_text, "en", "hi")
        print(f"Input: {test_text}")
        print(f"Output: {result}")
        
        # Get stats
        stats = translator.get_stats()
        print(f"Translation took: {stats.get('avg_time_per_text', 0):.3f}s")
        print(f"GPU used: {'✅ Yes' if torch.cuda.is_available() else '❌ No'}")
        
        return True
        
    except Exception as e:
        print(f"❌ GPU translation test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 PDF Translation GPU Setup")
    print("=" * 40)
    
    # Check current GPU status
    gpu_available = check_gpu_availability()
    
    if not gpu_available:
        print("\n⚠️  No GPU detected. You can still use CPU translation, but it will be slower.")
        response = input("Continue with CPU-only setup? (y/n): ").lower().strip()
        if response != 'y':
            print("Setup cancelled.")
            return
    
    # Install PyTorch
    if not install_pytorch_gpu():
        print("❌ Failed to install PyTorch. Please install manually.")
        return
    
    # Re-check GPU after PyTorch installation
    print("\n🔄 Re-checking GPU availability after PyTorch installation...")
    gpu_available = check_gpu_availability()
    
    # Install transformers
    if not install_transformers():
        print("❌ Failed to install transformers. Please install manually.")
        return
    
    # Download models
    download_models()
    
    # Test functionality
    test_gpu_translation()
    
    print("\n✅ Setup completed!")
    print("\nNext steps:")
    print("1. Run the Streamlit app: streamlit run app.py")
    print("2. Or use batch processing: python batch_translate.py input_folder output_folder")
    print("3. Enable 'Use GPU Acceleration' in the sidebar for faster processing")
    
    if gpu_available:
        print("\n🚀 GPU acceleration is ready!")
    else:
        print("\n💡 For GPU acceleration, ensure you have:")
        print("   - NVIDIA GPU with CUDA support")
        print("   - CUDA toolkit installed")
        print("   - Compatible PyTorch version")

if __name__ == "__main__":
    main()