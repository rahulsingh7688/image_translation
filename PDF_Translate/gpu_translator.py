import torch
import time
from typing import List, Dict, Optional, Tuple
from transformers import MarianMTModel, MarianTokenizer, M2M100ForConditionalGeneration, M2M100Tokenizer
from tqdm import tqdm
import threading
import queue
import logging
import warnings

# Suppress the pynvml deprecation warning
warnings.filterwarnings("ignore", message=".*pynvml.*deprecated.*")

class GPUTranslator:
    """GPU-accelerated translator with batch processing and timing metrics"""
    
    def __init__(self, model_type: str = "marian", device: Optional[str] = None):
        # On macOS, force CPU usage since CUDA is not available
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            else:
                self.device = "cpu"
        else:
            self.device = device
            
        self.model_type = model_type
        self.model = None
        self.tokenizer = None
        self.translation_stats = {
            "total_texts": 0,
            "total_time": 0.0,
            "gpu_time": 0.0,
            "batch_count": 0
        }
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        if self.device == "cpu":
            self.logger.info("GPU not available, using CPU for translation")
        else:
            self.logger.info(f"Initializing GPU Translator on device: {self.device}")
        
    def load_model(self, src_lang: str, dest_lang: str):
        """Load appropriate model based on language pair"""
        start_time = time.time()
        
        if self.model_type == "marian":
            self._load_marian_model(src_lang, dest_lang)
        elif self.model_type == "m2m100":
            self._load_m2m100_model()
        else:
            raise ValueError(f"Unsupported model type: {self.model_type}")
            
        load_time = time.time() - start_time
        self.logger.info(f"Model loaded in {load_time:.2f} seconds")
        
    def _load_marian_model(self, src_lang: str, dest_lang: str):
        """Load MarianMT model for specific language pair"""
        # Map language codes to model names
        lang_map = {
            ("en", "hi"): "Helsinki-NLP/opus-mt-en-hi",
            ("hi", "en"): "Helsinki-NLP/opus-mt-hi-en",
            ("en", "de"): "Helsinki-NLP/opus-mt-en-de",
            ("de", "en"): "Helsinki-NLP/opus-mt-de-en",
        }
        
        model_name = lang_map.get((src_lang, dest_lang))
        if not model_name:
            # Fallback to generic multilingual model
            self.logger.warning(f"No specific model for {src_lang}->{dest_lang}, using M2M100")
            self._load_m2m100_model()
            return
            
        try:
            self.tokenizer = MarianTokenizer.from_pretrained(model_name)
            self.model = MarianMTModel.from_pretrained(model_name).to(self.device)
            self.model.eval()
            self.logger.info(f"Loaded MarianMT model: {model_name}")
        except Exception as e:
            self.logger.error(f"Failed to load MarianMT model: {e}")
            self._load_m2m100_model()
            
    def _load_m2m100_model(self):
        """Load M2M100 multilingual model"""
        try:
            model_name = "facebook/m2m100_418M"  # Smaller model for faster loading
            self.tokenizer = M2M100Tokenizer.from_pretrained(model_name)
            self.model = M2M100ForConditionalGeneration.from_pretrained(model_name).to(self.device)
            self.model.eval()
            self.model_type = "m2m100"
            self.logger.info(f"Loaded M2M100 model: {model_name}")
        except Exception as e:
            self.logger.error(f"Failed to load M2M100 model: {e}")
            raise
            
    def translate_batch(self, texts: List[str], src_lang: str, dest_lang: str, 
                       batch_size: int = 8, max_length: int = 512) -> List[str]:
        """Translate a batch of texts with GPU acceleration"""
        if not self.model or not self.tokenizer:
            self.load_model(src_lang, dest_lang)
            
        start_time = time.time()
        gpu_start = time.time()
        
        # Filter out empty texts
        non_empty_texts = [(i, text) for i, text in enumerate(texts) if text.strip()]
        if not non_empty_texts:
            return texts
            
        results = [""] * len(texts)
        
        # Process in batches
        with torch.no_grad():
            for i in tqdm(range(0, len(non_empty_texts), batch_size), 
                         desc="Translating batches", leave=False):
                batch_items = non_empty_texts[i:i + batch_size]
                batch_texts = [item[1] for item in batch_items]
                batch_indices = [item[0] for item in batch_items]
                
                try:
                    if self.model_type == "marian":
                        translated = self._translate_marian_batch(batch_texts, max_length)
                    else:  # m2m100
                        translated = self._translate_m2m100_batch(batch_texts, src_lang, dest_lang, max_length)
                        
                    # Map results back to original positions
                    for idx, translation in zip(batch_indices, translated):
                        results[idx] = translation
                        
                except Exception as e:
                    self.logger.error(f"Batch translation failed: {e}")
                    # Fallback to original texts
                    for idx in batch_indices:
                        results[idx] = texts[idx]
                        
        gpu_time = time.time() - gpu_start
        total_time = time.time() - start_time
        
        # Update stats
        self.translation_stats["total_texts"] += len(texts)
        self.translation_stats["total_time"] += total_time
        self.translation_stats["gpu_time"] += gpu_time
        self.translation_stats["batch_count"] += 1
        
        return results
        
    def _translate_marian_batch(self, texts: List[str], max_length: int) -> List[str]:
        """Translate batch using MarianMT model"""
        inputs = self.tokenizer(texts, return_tensors="pt", padding=True, 
                               truncation=True, max_length=max_length).to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(**inputs, max_length=max_length, 
                                        num_beams=4, early_stopping=True)
            
        translations = self.tokenizer.batch_decode(outputs, skip_special_tokens=True)
        return translations
        
    def _translate_m2m100_batch(self, texts: List[str], src_lang: str, dest_lang: str, max_length: int) -> List[str]:
        """Translate batch using M2M100 model"""
        # Set source language
        lang_code_map = {"en": "en", "hi": "hi", "de": "de", "fr": "fr"}
        src_code = lang_code_map.get(src_lang, "en")
        dest_code = lang_code_map.get(dest_lang, "hi")
        
        self.tokenizer.src_lang = src_code
        
        inputs = self.tokenizer(texts, return_tensors="pt", padding=True, 
                               truncation=True, max_length=max_length).to(self.device)
        
        # Generate with target language
        generated_tokens = self.model.generate(**inputs, 
                                             forced_bos_token_id=self.tokenizer.get_lang_id(dest_code),
                                             max_length=max_length, num_beams=4, early_stopping=True)
        
        translations = self.tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)
        return translations
        
    def translate_single(self, text: str, src_lang: str, dest_lang: str) -> str:
        """Translate a single text (wrapper for batch translation)"""
        if not text.strip():
            return text
            
        results = self.translate_batch([text], src_lang, dest_lang, batch_size=1)
        return results[0] if results else text
        
    def get_stats(self) -> Dict[str, float]:
        """Get translation performance statistics"""
        stats = self.translation_stats.copy()
        if stats["total_texts"] > 0:
            stats["avg_time_per_text"] = stats["total_time"] / stats["total_texts"]
            stats["texts_per_second"] = stats["total_texts"] / max(stats["total_time"], 0.001)
        else:
            stats["avg_time_per_text"] = 0.0
            stats["texts_per_second"] = 0.0
            
        return stats
        
    def reset_stats(self):
        """Reset translation statistics"""
        self.translation_stats = {
            "total_texts": 0,
            "total_time": 0.0,
            "gpu_time": 0.0,
            "batch_count": 0
        }
        
    def clear_cache(self):
        """Clear GPU cache to free memory"""
        if torch.cuda.is_available() and self.device == "cuda":
            torch.cuda.empty_cache()
            
    def __del__(self):
        """Cleanup GPU resources"""
        if hasattr(self, 'device') and self.device == "cuda":
            self.clear_cache()


class TranslationManager:
    """Manages multiple GPU translators for different language pairs"""
    
    def __init__(self, device: Optional[str] = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.translators: Dict[Tuple[str, str], GPUTranslator] = {}
        self.logger = logging.getLogger(__name__)
        
    def get_translator(self, src_lang: str, dest_lang: str) -> GPUTranslator:
        """Get or create translator for language pair"""
        key = (src_lang, dest_lang)
        if key not in self.translators:
            self.translators[key] = GPUTranslator(device=self.device)
            self.translators[key].load_model(src_lang, dest_lang)
        return self.translators[key]
        
    def translate_texts(self, texts: List[str], src_lang: str, dest_lang: str, 
                       batch_size: int = 8) -> List[str]:
        """Translate multiple texts using appropriate translator"""
        translator = self.get_translator(src_lang, dest_lang)
        return translator.translate_batch(texts, src_lang, dest_lang, batch_size)
        
    def get_all_stats(self) -> Dict[Tuple[str, str], Dict[str, float]]:
        """Get statistics for all translators"""
        return {key: translator.get_stats() for key, translator in self.translators.items()}
        
    def clear_all_cache(self):
        """Clear cache for all translators"""
        for translator in self.translators.values():
            translator.clear_cache()


# Global translation manager instance
_translation_manager = None

def get_translation_manager() -> TranslationManager:
    """Get global translation manager instance"""
    global _translation_manager
    if _translation_manager is None:
        _translation_manager = TranslationManager()
    return _translation_manager