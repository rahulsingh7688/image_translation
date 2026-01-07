#!/usr/bin/env python3
"""
Batch PDF Translation with GPU Acceleration
Processes multiple PDF files with detailed timing and progress tracking
"""

import argparse
import os
import time
import logging
from pathlib import Path
from typing import List, Dict, Any
import fitz
from tqdm import tqdm

from PDF_Translate.enhanced_pipeline import EnhancedPipeline
from PDF_Translate.textlayer import extract_original_page_objects
from PDF_Translate.ocr import ocr_fix_pdf
from PDF_Translate.utils import build_base, resolve_font
from PDF_Translate.constants import (
    DEFAULT_LANG, DEFAULT_DPI, DEFAULT_OPTIMIZE, DEFAULT_TRANSLATE_DIR,
    FONT_EN_LOGICAL, FONT_EN_PATH, FONT_HI_LOGICAL_2, FONT_HI_PATH_2
)

def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('batch_translate.log'),
            logging.StreamHandler()
        ]
    )

def process_single_pdf(pdf_path: Path, output_dir: Path, pipeline: EnhancedPipeline, 
                      args: argparse.Namespace) -> Dict[str, Any]:
    """Process a single PDF file with timing"""
    
    logger = logging.getLogger(__name__)
    file_start = time.time()
    
    try:
        logger.info(f"Processing: {pdf_path.name}")
        
        # Extract original layout
        layout_start = time.time()
        orig_index = extract_original_page_objects(str(pdf_path))
        layout_time = time.time() - layout_start
        
        # OCR if needed
        ocr_time = 0
        if not args.skip_ocr:
            ocr_start = time.time()
            src_fixed = ocr_fix_pdf(
                str(pdf_path), 
                lang=args.lang, 
                dpi=args.dpi, 
                optimize=args.optimize
            )
            ocr_time = time.time() - ocr_start
        else:
            src_fixed = str(pdf_path)
        
        # Build documents
        src, out = build_base(src_fixed)
        
        # Resolve fonts
        en_name, en_file = resolve_font(FONT_EN_LOGICAL, args.en_font or FONT_EN_PATH)
        hi_name, hi_file = resolve_font(FONT_HI_LOGICAL_2, args.hi_font or FONT_HI_PATH_2)
        
        # Output path
        output_path = output_dir / f"{pdf_path.stem}_translated_{args.mode}.pdf"
        
        # Run translation
        translation_start = time.time()
        stats = pipeline.run_enhanced_mode(
            mode=args.mode,
            src=src, out=out,
            orig_index=orig_index,
            translate_dir=args.translate_dir,
            erase_mode=args.erase_mode,
            redact_color=(1, 1, 1),
            font_en_name=en_name, font_en_file=en_file,
            font_hi_name=hi_name, font_hi_file=hi_file,
            output_pdf=str(output_path),
        )
        translation_time = time.time() - translation_start
        
        total_time = time.time() - file_start
        
        # Compile results
        result = {
            "file": pdf_path.name,
            "success": True,
            "total_time": total_time,
            "layout_time": layout_time,
            "ocr_time": ocr_time,
            "translation_time": translation_time,
            "texts_translated": stats.get("texts_translated", 0),
            "gpu_used": stats.get("gpu_used", False),
            "output_path": str(output_path),
            "file_size_mb": pdf_path.stat().st_size / (1024 * 1024)
        }
        
        logger.info(f"✅ {pdf_path.name}: {total_time:.2f}s, "
                   f"{stats.get('texts_translated', 0)} texts, "
                   f"GPU: {'Yes' if stats.get('gpu_used') else 'No'}")
        
        return result
        
    except Exception as e:
        total_time = time.time() - file_start
        logger.error(f"❌ {pdf_path.name}: {e}")
        
        return {
            "file": pdf_path.name,
            "success": False,
            "error": str(e),
            "total_time": total_time,
            "file_size_mb": pdf_path.stat().st_size / (1024 * 1024)
        }

def main():
    parser = argparse.ArgumentParser(description="Batch PDF Translation with GPU Acceleration")
    
    # Input/Output
    parser.add_argument("input_dir", type=Path, help="Directory containing PDF files")
    parser.add_argument("output_dir", type=Path, help="Output directory for translated PDFs")
    parser.add_argument("--pattern", default="*.pdf", help="File pattern to match (default: *.pdf)")
    
    # Translation settings
    parser.add_argument("--mode", choices=["span", "line", "block", "hybrid", "all"], 
                       default="hybrid", help="Translation mode")
    parser.add_argument("--translate-dir", choices=["en->hi", "hi->en", "auto"], 
                       default="en->hi", help="Translation direction")
    parser.add_argument("--erase-mode", choices=["redact", "mask", "none"], 
                       default="redact", help="How to handle original text")
    
    # Performance settings
    parser.add_argument("--use-gpu", action="store_true", default=True, 
                       help="Use GPU acceleration (default: True)")
    parser.add_argument("--batch-size", type=int, default=16, 
                       help="Batch size for GPU translation")
    parser.add_argument("--max-workers", type=int, default=1, 
                       help="Number of parallel workers (experimental)")
    
    # OCR settings
    parser.add_argument("--skip-ocr", action="store_true", help="Skip OCR processing")
    parser.add_argument("--lang", default=DEFAULT_LANG, help="OCR languages")
    parser.add_argument("--dpi", default=DEFAULT_DPI, help="OCR DPI")
    parser.add_argument("--optimize", default=DEFAULT_OPTIMIZE, help="OCR optimization level")
    
    # Font settings
    parser.add_argument("--en-font", help="English font path")
    parser.add_argument("--hi-font", help="Hindi font path")
    
    # Logging
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    # Setup
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    # Validate directories
    if not args.input_dir.exists():
        logger.error(f"Input directory does not exist: {args.input_dir}")
        return 1
        
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find PDF files
    pdf_files = list(args.input_dir.glob(args.pattern))
    if not pdf_files:
        logger.error(f"No PDF files found in {args.input_dir} matching {args.pattern}")
        return 1
        
    logger.info(f"Found {len(pdf_files)} PDF files to process")
    
    # Initialize pipeline
    pipeline = EnhancedPipeline(use_gpu=args.use_gpu, batch_size=args.batch_size)
    
    # Process files
    results = []
    total_start = time.time()
    
    try:
        for pdf_file in tqdm(pdf_files, desc="Processing PDFs"):
            result = process_single_pdf(pdf_file, args.output_dir, pipeline, args)
            results.append(result)
            
            # Clear GPU cache periodically
            if args.use_gpu and len(results) % 5 == 0:
                pipeline.clear_gpu_cache()
                
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
    
    total_time = time.time() - total_start
    
    # Generate summary report
    successful = [r for r in results if r["success"]]
    failed = [r for r in results if not r["success"]]
    
    logger.info("\n" + "="*60)
    logger.info("BATCH PROCESSING SUMMARY")
    logger.info("="*60)
    logger.info(f"Total files processed: {len(results)}")
    logger.info(f"Successful: {len(successful)}")
    logger.info(f"Failed: {len(failed)}")
    logger.info(f"Total time: {total_time:.2f}s")
    
    if successful:
        total_texts = sum(r.get("texts_translated", 0) for r in successful)
        total_translation_time = sum(r.get("translation_time", 0) for r in successful)
        avg_file_time = sum(r["total_time"] for r in successful) / len(successful)
        total_size_mb = sum(r["file_size_mb"] for r in successful)
        
        logger.info(f"Total texts translated: {total_texts}")
        logger.info(f"Total translation time: {total_translation_time:.2f}s")
        logger.info(f"Average time per file: {avg_file_time:.2f}s")
        logger.info(f"Total file size processed: {total_size_mb:.1f} MB")
        logger.info(f"Processing speed: {total_size_mb/total_time:.2f} MB/s")
        
        if total_translation_time > 0:
            logger.info(f"Translation speed: {total_texts/total_translation_time:.1f} texts/s")
    
    if failed:
        logger.info("\nFAILED FILES:")
        for r in failed:
            logger.info(f"  {r['file']}: {r.get('error', 'Unknown error')}")
    
    # GPU stats
    if args.use_gpu:
        gpu_stats = pipeline.get_translation_stats()
        if gpu_stats:
            logger.info("\nGPU TRANSLATION STATS:")
            for (src_lang, dest_lang), stats in gpu_stats.items():
                logger.info(f"  {src_lang} → {dest_lang}:")
                logger.info(f"    Texts: {stats.get('total_texts', 0)}")
                logger.info(f"    Avg time/text: {stats.get('avg_time_per_text', 0):.3f}s")
                logger.info(f"    Texts/second: {stats.get('texts_per_second', 0):.1f}")
    
    # Save detailed report
    report_path = args.output_dir / "batch_report.json"
    import json
    with open(report_path, 'w') as f:
        json.dump({
            "summary": {
                "total_files": len(results),
                "successful": len(successful),
                "failed": len(failed),
                "total_time": total_time,
                "gpu_used": args.use_gpu
            },
            "results": results,
            "gpu_stats": pipeline.get_translation_stats() if args.use_gpu else {}
        }, f, indent=2)
    
    logger.info(f"\nDetailed report saved to: {report_path}")
    
    return 0 if not failed else 1

if __name__ == "__main__":
    exit(main())