import time
from typing import List, Dict, Any, Optional, Tuple
import fitz
from tqdm import tqdm
from .pipeline import run_mode as original_run_mode
from .textlayer import translate_texts_batch, translate_text
from .utils import Span, _dominant_script
from .gpu_translator import get_translation_manager
import logging

class TimingContext:
    """Context manager for timing operations"""
    def __init__(self, name: str, logger: Optional[logging.Logger] = None):
        self.name = name
        self.logger = logger or logging.getLogger(__name__)
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = time.time() - self.start_time
        self.logger.info(f"[TIMING] {self.name}: {elapsed:.2f}s")

class EnhancedPipeline:
    """Enhanced pipeline with GPU acceleration and detailed timing"""
    
    def __init__(self, use_gpu: bool = True, batch_size: int = 16):
        self.use_gpu = use_gpu
        self.batch_size = batch_size
        self.logger = logging.getLogger(__name__)
        self.timing_stats = {}
        
    def run_enhanced_mode(self, mode: str, src: fitz.Document, out: fitz.Document,
                         orig_index: Dict[int, List[Dict[str, Any]]],
                         translate_dir: str, **kwargs) -> Dict[str, Any]:
        """Enhanced version of run_mode with GPU acceleration and timing"""
        
        total_start = time.time()
        stats = {
            "mode": mode,
            "total_time": 0.0,
            "translation_time": 0.0,
            "text_extraction_time": 0.0,
            "rendering_time": 0.0,
            "texts_translated": 0,
            "gpu_used": self.use_gpu and mode != "overlay"
        }
        
        if mode == "all":
            return self._run_all_modes_enhanced(src, out, orig_index, translate_dir, stats, **kwargs)
        
        # For non-overlay modes, use batch translation
        if mode in ("span", "line", "block", "hybrid") and self.use_gpu:
            return self._run_batch_translation_mode(mode, src, out, orig_index, translate_dir, stats, **kwargs)
        else:
            # Fallback to original implementation with timing
            with TimingContext("Original pipeline", self.logger):
                original_run_mode(mode, src, out, orig_index, translate_dir, **kwargs)
            
            stats["total_time"] = time.time() - total_start
            return stats
            
    def _run_batch_translation_mode(self, mode: str, src: fitz.Document, out: fitz.Document,
                                   orig_index: Dict[int, List[Dict[str, Any]]],
                                   translate_dir: str, stats: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Run translation mode with batch processing"""
        
        from .textlayer import (extract_spans_from_textlayer, extract_lines_from_textlayer, 
                               extract_blocks_from_textlayer, transfer_color_size_from_original,
                               derive_line_styles_from_spans, derive_block_styles_from_spans)
        from .hybrid import extract_blocks_with_segments
        from .utils import insert_text_fit
        
        # Extract text elements based on mode
        with TimingContext("Text extraction", self.logger):
            if mode == "span":
                elements = extract_spans_from_textlayer(src)
                transfer_color_size_from_original(elements, orig_index)
            elif mode == "line":
                spans = extract_spans_from_textlayer(src)
                transfer_color_size_from_original(spans, orig_index)
                elements = extract_lines_from_textlayer(src)
                derive_line_styles_from_spans(elements, spans)
            elif mode == "block":
                spans = extract_spans_from_textlayer(src)
                transfer_color_size_from_original(spans, orig_index)
                elements = extract_blocks_from_textlayer(src)
                derive_block_styles_from_spans(elements, spans)
            elif mode == "hybrid":
                spans = extract_spans_from_textlayer(src)
                transfer_color_size_from_original(spans, orig_index)
                elements = extract_blocks_with_segments(src)
                derive_block_styles_from_spans(elements, spans)
                
        stats["text_extraction_time"] = time.time() - stats.get("_temp_start", time.time())
        
        # Prepare texts for batch translation
        texts_to_translate = []
        element_indices = []
        
        for i, element in enumerate(elements):
            text = element.text.strip()
            if text:
                texts_to_translate.append(text)
                element_indices.append(i)
                
        stats["texts_translated"] = len(texts_to_translate)
        
        if not texts_to_translate:
            self.logger.warning("No texts found for translation")
            stats["total_time"] = time.time() - stats.get("_temp_start", time.time())
            return stats
            
        # Determine source and destination languages
        if translate_dir == "hi->en":
            src_lang, dest_lang = "hi", "en"
        elif translate_dir == "en->hi":
            src_lang, dest_lang = "en", "hi"
        else:
            # Auto-detect based on first text
            first_script = _dominant_script(texts_to_translate[0])
            if first_script == "hi":
                src_lang, dest_lang = "hi", "en"
            else:
                src_lang, dest_lang = "en", "hi"
                
        # Batch translate
        translation_start = time.time()
        with TimingContext(f"Batch translation ({len(texts_to_translate)} texts)", self.logger):
            translated_texts = translate_texts_batch(texts_to_translate, src_lang, dest_lang, self.batch_size)
            
        stats["translation_time"] = time.time() - translation_start
        
        # Apply translations and render
        render_start = time.time()
        with TimingContext("Text rendering", self.logger):
            self._apply_translations_to_elements(elements, element_indices, translated_texts, out, **kwargs)
            
        stats["rendering_time"] = time.time() - render_start
        stats["total_time"] = time.time() - stats.get("_temp_start", time.time())
        
        return stats
        
    def _apply_translations_to_elements(self, elements: List[Any], element_indices: List[int], 
                                       translated_texts: List[str], out: fitz.Document, **kwargs):
        """Apply translated texts to PDF elements"""
        
        font_en_name = kwargs.get("font_en_name", "helv")
        font_en_file = kwargs.get("font_en_file")
        font_hi_name = kwargs.get("font_hi_name", "helv")
        font_hi_file = kwargs.get("font_hi_file")
        
        from .constants import _DEV
        
        for idx, translated_text in zip(element_indices, translated_texts):
            element = elements[idx]
            page = out[element.page]
            
            # Choose font based on script
            if translated_text and _DEV.search(translated_text):
                fname, ffile = font_hi_name, font_hi_file
            else:
                fname, ffile = font_en_name, font_en_file
                
            # Insert translated text
            fontsize = getattr(element, 'fontsize', 11.5)
            color = getattr(element, 'color', (0.0,))
            
            insert_text_fit(page, element.rect, translated_text, fname, fontsize, color, fontfile=ffile)
            
    def _run_all_modes_enhanced(self, src: fitz.Document, out: fitz.Document,
                               orig_index: Dict[int, List[Dict[str, Any]]],
                               translate_dir: str, stats: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Enhanced version of 'all' mode with detailed timing"""
        
        import os
        import zipfile
        from pathlib import Path
        
        src_path = getattr(src, "name", None)
        if not src_path or not os.path.exists(src_path):
            raise ValueError("all mode requires 'src' to come from a real file")
            
        output_pdf = kwargs.get("output_pdf", "result.pdf")
        base, ext = os.path.splitext(output_pdf)
        
        mode_stats = {}
        out_files = []
        
        def _fresh_src_out() -> Tuple[fitz.Document, fitz.Document]:
            s = fitz.open(src_path)
            o = fitz.open()
            for p in range(len(s)):
                po = o.new_page(width=s[p].rect.width, height=s[p].rect.height)
                po.show_pdf_page(po.rect, s, p)
            return s, o
            
        # Process each mode
        for sub_mode in ("span", "line", "block", "hybrid"):
            mode_start = time.time()
            try:
                s, o = _fresh_src_out()
                output_path = f"{base}.{sub_mode}{ext}"
                
                mode_kwargs = kwargs.copy()
                mode_kwargs["output_pdf"] = output_path
                
                sub_stats = self.run_enhanced_mode(
                    sub_mode, s, o, orig_index, translate_dir, **mode_kwargs
                )
                
                mode_stats[sub_mode] = sub_stats
                out_files.append((sub_mode, output_path))
                
                # Save the document
                os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
                o.save(output_path)
                o.close()
                s.close()
                
                self.logger.info(f"[{sub_mode}] Completed in {sub_stats['total_time']:.2f}s, "
                               f"translated {sub_stats['texts_translated']} texts")
                
            except Exception as e:
                self.logger.error(f"[{sub_mode}] Failed: {e}")
                mode_stats[sub_mode] = {"error": str(e), "total_time": time.time() - mode_start}
                
        # Handle overlay mode if requested
        overlay_items = kwargs.get("overlay_items")
        if overlay_items:
            try:
                s, o = _fresh_src_out()
                output_path = f"{base}.overlay{ext}"
                mode_kwargs = kwargs.copy()
                mode_kwargs["output_pdf"] = output_path
                
                # Use original implementation for overlay
                original_run_mode("overlay", s, o, orig_index, translate_dir, **mode_kwargs)
                out_files.append(("overlay", output_path))
                
            except Exception as e:
                self.logger.error(f"[overlay] Failed: {e}")
                
        # Create zip file
        zip_path = f"{base}_all_methods.zip"
        os.makedirs(os.path.dirname(zip_path) or ".", exist_ok=True)
        
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for label, path in out_files:
                if os.path.exists(path):
                    zf.write(path, arcname=os.path.basename(path))
                    
        # Aggregate stats
        total_texts = sum(s.get("texts_translated", 0) for s in mode_stats.values())
        total_translation_time = sum(s.get("translation_time", 0) for s in mode_stats.values())
        
        stats.update({
            "mode_stats": mode_stats,
            "total_texts_all_modes": total_texts,
            "total_translation_time_all_modes": total_translation_time,
            "output_files": len(out_files),
            "zip_created": zip_path
        })
        
        return stats
        
    def get_translation_stats(self) -> Dict[str, Any]:
        """Get detailed translation statistics"""
        if self.use_gpu:
            manager = get_translation_manager()
            return manager.get_all_stats()
        return {}
        
    def clear_gpu_cache(self):
        """Clear GPU cache to free memory"""
        if self.use_gpu:
            manager = get_translation_manager()
            manager.clear_all_cache()


def run_enhanced_mode(*args, **kwargs) -> Dict[str, Any]:
    """Convenience function to run enhanced pipeline"""
    pipeline = EnhancedPipeline()
    return pipeline.run_enhanced_mode(*args, **kwargs)