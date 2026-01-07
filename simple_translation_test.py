import re
import asyncio
from googletrans import Translator

# Initialize the translator
_TR = Translator(timeout=45, service_urls=["translate.googleapis.com"])

# Custom translation dictionary for common mistranslations
CUSTOM_TRANSLATIONS = {
    "hi": {  # Hindi to English
        "हैं": "are",
        "है": "is",
        "था": "was",
        "थे": "were",
        "और": "and",
        "में": "in",
        "के": "of",
        "की": "of",
        "से": "from",
        "ने": "by"
    },
    "en": {  # English to Hindi
        "is": "है",
        "are": "हैं",
        "was": "था",
        "were": "थे",
        "and": "और",
        "in": "में",
        "of": "का/की/के",
        "the": "(article not in Hindi)",
        "a": "(article not in Hindi)",
        "an": "(article not in Hindi)"
    }
}

def apply_custom_translations(text: str, src: str) -> str:
    """Apply custom translations for known words/phrases"""
    if not text or src not in CUSTOM_TRANSLATIONS:
        return text
    
    words = text.split()
    translated = []
    custom_dict = CUSTOM_TRANSLATIONS[src]
    
    for word in words:
        # Remove punctuation for matching
        clean_word = word.strip('.,;:!?()[]{}\"\'')
        if clean_word.lower() in custom_dict:  # Case-insensitive matching
            translated_word = custom_dict[clean_word.lower()]
            # Preserve original case
            if clean_word and clean_word[0].isupper() and len(translated_word) > 0:
                translated_word = translated_word[0].upper() + translated_word[1:]
            # Preserve original punctuation
            if word != clean_word:
                translated_word += word[len(clean_word):]
            translated.append(translated_word)
        else:
            translated.append(word)
    
    return ' '.join(translated)

def detect_language(text: str) -> str:
    """Improved language detection"""
    if not text.strip():
        return "en"  # Default to English
    
    # Check for Devanagari script
    dev_count = len(re.findall(r'[\u0900-\u097F]', text))
    # Check for Latin script
    lat_count = len(re.findall(r'[A-Za-z]', text))
    
    # If text contains both scripts, use ratio to decide
    if dev_count > 0 and lat_count > 0:
        ratio = dev_count / (dev_count + lat_count)
        return "hi" if ratio > 0.5 else "en"
    
    return "hi" if dev_count > 0 else "en"

def original_translate(text: str, src: str, dest: str) -> str:
    """Original translation function for comparison"""
    try:
        res = _TR.translate(text, src=src, dest=dest)
        if asyncio.iscoroutine(res):
            loop = asyncio.get_event_loop()
            res = loop.run_until_complete(res)
        out = getattr(res, "text", text)
        # normalize whitespace and avoid spaces before punctuation/danda
        out = "\n".join(" ".join(line.split()) for line in out.splitlines())
        out = re.sub(r"\s+([,.;:!?\u0964])", r"\1", out)
        return out
    except Exception as e:
        print(f"[translate] {type(e).__name__}: {e}")
        return text

def enhanced_translate(text: str, src: str, dest: str) -> str:
    """Enhanced translation with better error handling and custom dictionary"""
    if not text.strip():
        return text
        
    # First try custom translations
    custom_translated = apply_custom_translations(text, src)
    if custom_translated != text:
        return custom_translated
        
    try:
        # Try with the primary translation service
        res = _TR.translate(text, src=src, dest=dest)
        if asyncio.iscoroutine(res):
            loop = asyncio.get_event_loop()
            res = loop.run_until_complete(res)
        
        out = getattr(res, "text", text)
        
        # If translation failed or returned the same text, try with language auto-detection
        if not out or out == text:
            try:
                detected = _TR.detect(text)
                if detected.lang and detected.lang != src:
                    res = _TR.translate(text, src=detected.lang, dest=dest)
                    if asyncio.iscoroutine(res):
                        res = loop.run_until_complete(res)
                    out = getattr(res, "text", text)
            except Exception as e:
                print(f"[detect] {type(e).__name__}: {e}")
        
        # Post-processing
        if out:
            # Normalize whitespace
            out = "\n".join(" ".join(line.split()) for line in out.splitlines())
            # Remove spaces before punctuation
            out = re.sub(r"\s+([,.;:!?\u0964])", r"\1", out)
            # Common fixes for Hindi translations
            out = out.replace("।", "। ")  # Add space after full stop
            out = re.sub(r'(\S)-(\S)', r'\1 - \2', out)  # Add spaces around hyphens
            return out
        return text
        
    except Exception as e:
        print(f"[translate] {type(e).__name__}: {e}")
        return text

def test_translations():
    """Test both translation functions with sample text"""
    test_cases = [
        {"text": "Hello, how are you?", "src": "en", "dest": "hi"},
        {"text": "मैं ठीक हूँ, धन्यवाद।", "src": "hi", "dest": "en"},
        {"text": "This is a test of the translation system.", "src": "en", "dest": "hi"},
        {"text": "यह अनुवाद प्रणाली का परीक्षण है।", "src": "hi", "dest": "en"},
        {"text": "The quick brown fox jumps over the lazy dog.", "src": "en", "dest": "hi"},
        {"text": "तेज भूरी लोमड़ी आलसी कुत्ते के ऊपर कूदती है।", "src": "hi", "dest": "en"},
        {"text": "This is a test with some Hindi words like namaste and dhanyavaad.", "src": "en", "dest": "hi"}
    ]
    
    print("="*80)
    print("TRANSLATION COMPARISON")
    print("="*80)
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest Case {i}:")
        print(f"Original ({test['src']}): {test['text']}")
        
        # Original translation
        try:
            original = original_translate(test['text'], test['src'], test['dest'])
            print(f"\nOriginal Translation ({test['dest']}): {original}")
        except Exception as e:
            print(f"\nOriginal Translation failed: {e}")
            original = ""
        
        # Enhanced translation
        try:
            enhanced = enhanced_translate(test['text'], test['src'], test['dest'])
            print(f"Enhanced Translation ({test['dest']}): {enhanced}")
        except Exception as e:
            print(f"Enhanced Translation failed: {e}")
            enhanced = ""
        
        # Show improvement if any
        if original and enhanced and original != enhanced:
            print("\nImprovement:")
            print(f"Original: {original}")
            print(f"Enhanced: {enhanced}")
        
        print("-"*80)

if __name__ == "__main__":
    test_translations()
