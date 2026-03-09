from pydantic import BaseModel
from typing import List, Optional

class ExtractedItem(BaseModel):
    name: str
    quantity: float
    unit: str
    confidence: float
    is_existing: bool

class ExtractedBillResponse(BaseModel):
    items: List[ExtractedItem]
    raw_text: Optional[str] = None
    success: bool
    error: Optional[str] = None
