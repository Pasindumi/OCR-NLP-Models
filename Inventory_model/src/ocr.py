import pytesseract
from PIL import Image
import numpy as np
import os
import sys

# If on Windows, try to set the default tesseract path if it's not in PATH
if sys.platform.startswith('win'):
    default_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    if os.path.exists(default_path):
        pytesseract.pytesseract.tesseract_cmd = default_path

def extract_text_from_image(image: np.ndarray, languages: str = "eng+sin+tam") -> str:
    """
    Extracts text from a preprocessed image using Tesseract OCR.
    Ensure Tesseract is installed on the system and in PATH.
    """
    pil_image = Image.fromarray(image)
    
    # Custom configurations could be added here.
    # psm 6 assumes a uniform block of text which is often good for bills
    custom_config = r'--oem 3 --psm 6'
    
    try:
        text = pytesseract.image_to_string(pil_image, lang=languages, config=custom_config)
        return text
    except Exception as e:
        raise RuntimeError(f"OCR Error: {str(e)}")
