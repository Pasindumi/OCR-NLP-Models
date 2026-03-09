from fastapi import FastAPI, File, UploadFile, HTTPException, Form
import json
from fastapi.middleware.cors import CORSMiddleware
import traceback
import uvicorn
import io

from src.preprocess import preprocess_for_ocr
from src.ocr import extract_text_from_image
from src.extract_items import extract_items_from_text
from src.schemas import ExtractedBillResponse
from src.utils import log_info, log_error

app = FastAPI(
    title="OCR-NLP Inventory Extraction API",
    description="Extracts items from supplier bills to update inventory.",
    version="1.0.0"
)

# Allow CORS for integration tests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "OCR-NLP Inventory Extraction API is running"}

@app.post("/api/extract-bill", response_model=ExtractedBillResponse)
async def extract_bill(
    file: UploadFile = File(...),
    inventory_items: str = Form(None) # Passed as a JSON string
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload an image.")
        
    try:
        log_info(f"Received file: {file.filename}")
        
        # Parse dynamic inventory if provided
        dynamic_inventory = None
        if inventory_items:
            try:
                dynamic_inventory = json.loads(inventory_items)
                log_info(f"Received {len(dynamic_inventory)} dynamic inventory items for matching.")
            except Exception as e:
                log_error(f"Failed to parse dynamic_inventory: {e}")

        # 1. Read image bytes
        image_bytes = await file.read()
        
        # 2. Preprocess Image (OpenCV)
        log_info("Preprocessing image...")
        processed_image = preprocess_for_ocr(image_bytes)
        
        # 3. OCR (Tesseract)
        log_info("Running OCR...")
        raw_text = extract_text_from_image(processed_image)
        log_info(f"Extracted Text:\n{raw_text}")
        
        # 4. Extract Items (Regex + Fuzzy Matching)
        log_info("Extracting items...")
        extracted_items = extract_items_from_text(raw_text, dynamic_inventory)
        
        return ExtractedBillResponse(
            items=extracted_items,
            raw_text=raw_text,
            success=True
        )
        
    except Exception as e:
        error_msg = str(e)
        log_error(f"Error processing bill: {error_msg}")
        log_error(traceback.format_exc())
        return ExtractedBillResponse(
            items=[],
            success=False,
            error=error_msg
        )

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
