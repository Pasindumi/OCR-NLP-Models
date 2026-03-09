import cv2
import numpy as np

def deskew_image(image):
    """Deskew (correct rotation) of an image"""
    coords = np.column_stack(np.where(image > 0))
    if len(coords) == 0:
        return image
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return rotated

def preprocess_for_ocr(image_bytes: bytes) -> np.ndarray:
    """Preprocess image bytes for OCR"""
    # 1. Convert bytes to cv2 image
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        raise ValueError("Failed to decode image")

    # 2. Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # 3. Rescaling (DPI check) - Tesseract works best at ~300 DPI
    # If the image is small, we upscale it
    (h, w) = gray.shape[:2]
    if w < 1000:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    
    # 4. Sharpening
    kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    
    # 5. Thresholding
    # Lighter blur for digital text to keep edges sharp
    blur = cv2.GaussianBlur(sharpened, (3, 3), 0)
    thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    
    # Deskew
    inverted = cv2.bitwise_not(thresh)
    deskewed_inverted = deskew_image(inverted)
    processed = cv2.bitwise_not(deskewed_inverted)
    
    return processed
