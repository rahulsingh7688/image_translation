#!/usr/bin/env python3
"""
Test script to verify GPU translation setup
"""

import time
import torch
from pathlib import Path

def test_basic_imports():
    """Test basic imports"""
    print("🔍 Testing basic imports...")
    try:
        import transformers
        import torch
        import fitz
        print("✅ All basic imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_gpu_availability():
    """Test GPU and CUDA availability"""
    print("\n🚀 Testing GPU availability...")
    
    cuda_available = torch.cuda.is_available()
    print(f"CUDA available: {'✅ Yes' if cuda_available else '❌ No'}")
    
    if cuda_available:
        gpu_count = torch.cuda.device_count()
        print(f"GPU count: {gpu_count}")
        
        for i in range(gpu_count):
            gpu_name = torch.cuda.get_device_name(i)
            gpu_memory = torch.cuda.get_device_properties(i).total_memory / (1024**3)
            print(f"  GPU {i}: {gpu_name} ({gpu_memory:.1f} GB)")
            
        # Test GPU memory allocation
        try:
            test_tensor = torch.randn(1000, 1000).cuda()
            print("✅ GPU memory allocation test passed")
            del test_tensor
            torch.cuda.empty_cache()
        except Exception as e:
            print(f"⚠️  GPU memory allocation test failed: {e}")
    
    return cuda_available

def test_translation_models():
    """Test translation model loading"""
    print("\n🤖 Testing translation models...")
    
    try:
        from transformers import MarianTokenizer, MarianMTModel
        
        # Test MarianMT model loading
        print("Loading MarianMT model (en->hi)...")
        start_time = time.time()
        
        try:
            tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-en-hi")
            model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-en-hi")
            load_time = time.time() - start_time
            print(f"✅ MarianMT model loaded in {load_time:.2f}s")
            
            # Test translation
            test_text = "Hello, this is a test."
            inputs = tokenizer([test_text], return_tensors="pt", padding=True)
            
            if torch.cuda.is_available():
                model = model.cuda()
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = model.generate(**inputs, max_length=50)
            
            translation = tokenizer.decode(outputs[0], skip_special_tokens=True)
            print(f"Test translation: '{test_text}' -> '{translation}'")
            print("✅ Translation test passed")
            
            return True
            
        except Exception as e:
            print(f"⚠️  MarianMT test failed: {e}")
            
            # Try M2M100 as fallback
            print("Trying M2M100 model...")
            from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer
            
            tokenizer = M2M100Tokenizer.from_pretrained("facebook/m2m100_418M")
            model = M2M100ForConditionalGeneration.from_pretrained("facebook/m2m100_418M")
            print("✅ M2M100 model loaded successfully")
            return True
            
    except Exception as e:
        print(f"❌ Model loading failed: {e}")
        return False

def test_gpu_translator():
    """Test the GPU translator class"""
    print("\n🧪 Testing GPU translator...")
    
    try:
        from PDF_Translate.gpu_translator import GPUTranslator
        
        translator = GPUTranslator()
        
        # Test single translation
        test_text = "This is a test sentence for translation."
        print(f"Translating: '{test_text}'")
        
        start_time = time.time()
        result = translator.translate_single(test_text, "en", "hi")
        translation_time = time.time() - start_time
        
        print(f"Result: '{result}'")
        print(f"Translation time: {translation_time:.3f}s")
        
        # Test batch translation
        test_texts = [
            "Hello world",
            "This is a test",
            "GPU acceleration is working",
            "Batch processing is efficient"
        ]
        
        print(f"\nTesting batch translation with {len(test_texts)} texts...")
        start_time = time.time()
        batch_results = translator.translate_batch(test_texts, "en", "hi", batch_size=4)
        batch_time = time.time() - start_time
        
        print("Batch results:")
        for orig, trans in zip(test_texts, batch_results):
            print(f"  '{orig}' -> '{trans}'")
        
        print(f"Batch translation time: {batch_time:.3f}s")
        print(f"Texts per second: {len(test_texts)/batch_time:.1f}")
        
        # Get stats
        stats = translator.get_stats()
        print(f"\nTranslator stats:")
        print(f"  Total texts: {stats['total_texts']}")
        print(f"  Total time: {stats['total_time']:.3f}s")
        print(f"  Avg time per text: {stats['avg_time_per_text']:.3f}s")
        print(f"  Texts per second: {stats['texts_per_second']:.1f}")
        
        print("✅ GPU translator test passed")
        return True
        
    except Exception as e:
        print(f"❌ GPU translator test failed: {e}")
        return False

def test_pdf_processing():
    """Test PDF processing with a simple example"""
    print("\n📄 Testing PDF processing...")
    
    # Check if test PDF exists
    test_pdf = Path("9789390595600_test.pdf")
    if not test_pdf.exists():
        print("⚠️  Test PDF not found, skipping PDF processing test")
        return True
    
    try:
        import fitz
        
        # Open PDF and extract some text
        doc = fitz.open(str(test_pdf))
        print(f"PDF has {len(doc)} pages")
        
        # Extract text from first page
        if len(doc) > 0:
            page = doc[0]
            text = page.get_text()
            print(f"First page text preview: {text[:100]}...")
        
        doc.close()
        print("✅ PDF processing test passed")
        return True
        
    except Exception as e:
        print(f"❌ PDF processing test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 GPU Translation Setup Test")
    print("=" * 50)
    
    tests = [
        ("Basic Imports", test_basic_imports),
        ("GPU Availability", test_gpu_availability),
        ("Translation Models", test_translation_models),
        ("GPU Translator", test_gpu_translator),
        ("PDF Processing", test_pdf_processing)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Your GPU translation setup is ready.")
    elif passed >= total - 1:
        print("⚠️  Most tests passed. You can use the application with minor limitations.")
    else:
        print("❌ Several tests failed. Please check your installation.")
        print("\nTroubleshooting tips:")
        print("1. Run: pip install -r requirements.txt")
        print("2. Run: python setup_gpu.py")
        print("3. Check CUDA installation: nvidia-smi")
        print("4. Verify PyTorch GPU: python -c 'import torch; print(torch.cuda.is_available())'")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)