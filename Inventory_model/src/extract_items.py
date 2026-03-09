import re
from rapidfuzz import process, fuzz
from .schemas import ExtractedItem
from .utils import log_info, log_error

# A mockup of existing inventory items to match against. 
# In a real scenario, this could be refreshed from the DB or passed in.
# For simplicity, we hardcode some common ingredients related to the restaurant.
VALID_INVENTORY_ITEMS = [
    "Rice", "Samba Rice", "Basmati Rice", "Keeri Samba", "Red Rice", "White Rice",
    "Sugar", "Brown Sugar", "White Sugar", "Icing Sugar",
    "Chicken", "Beef", "Pork", "Mutton", "Prawns", "Fish", "Cuttlefish", "Egg",
    "Salt", "Pepper", "Chili Powder", "Turmeric", "Cinnamon", "Cardamom", "Cloves",
    "Onion", "Red Onion", "Garlic", "Ginger", "Potato", "Tomato", "Carrot", "Cabbage", "Leeks", 
    "Milk", "Cheese", "Butter", "Flour", "Oil", "Coconut Oil", "Vegetable Oil",
    "Bottled Water", "Coca Cola", "Sprite", "Fanta", "Lion Beer", "Anchor Milk",
    "Tea", "Coffee", "Yogurt", "Curd"
]

# Keywords that usually indicate invoice metadata, not items.
NOISE_KEYWORDS = [
    "invoice", "date", "project", "total", "subtotal", "tax", "address", 
    "tel", "email", "phone", "bill", "street", "city", "st ", "no:"
]

def correct_spelling(word: str) -> str:
    """Basic spell correction/normalization rules."""
    corrections = {
        "chiken": "Chicken",
        "chk": "Chicken",
        "chikn": "Chicken",
        "ric": "Rice",
        "sugg": "Sugar",
        "sugr": "Sugar",
        "sgr": "Sugar",
        "potao": "Potato",
        "poto": "Potato",
        "tomto": "Tomato",
        "toma": "Tomato",
        "0il": "Oil",
        "oll": "Oil",
        "carot": "Carrot",
        "carotz": "Carrot",
        "onon": "Onion",
        "milkp": "Milk Powder",
        "coke": "Coca Cola",
        "wtr": "Bottled Water"
    }
    return corrections.get(word.lower(), word)

def fuzzy_match_item(extracted_name: str, inventory_list: list[str] = None) -> tuple[str, float]:
    """Matches the extracted name against valid DB items."""
    search_list = inventory_list if inventory_list else VALID_INVENTORY_ITEMS
    
    # Using WRatio to handle differences in string lengths / partial matches
    match = process.extractOne(extracted_name, search_list, scorer=fuzz.WRatio)
    if match:
        matched_name, score, _ = match
        # Normalize score to 0-1
        return matched_name, score / 100.0
    return extracted_name, 0.5

def extract_items_from_text(raw_text: str, inventory_list: list[str] = None) -> list[ExtractedItem]:
    """
    Parses OCR text to extract items, quantities, and units.
    Handles multiple formats and is robust to varying spacing.
    """
    items = []
    lines = raw_text.split('\n')
    
    # Improved Pattern 1: Qty [Unit] Name [Price]
    # We use a non-greedy name match followed by a lookahead for common price markers or end of line
    pattern_qty_first = re.compile(
        r'(\d+(?:\.\d+)?)\s*(kg|g|l|ml|pcs|pack|packet|bottle|unit)?s?\s+([a-zA-Z\s\(\)]{2,50}?)(?=\s+(?:Rs|No|\d{3,})|$)', 
        re.IGNORECASE
    )
    
    # Improved Pattern 2: Name Qty [Unit] [Price]
    pattern_name_first = re.compile(
        r'([a-zA-Z\s\(\)]{2,50}?)\s+(\d+(?:\.\d+)?)\s*(kg|g|l|ml|pcs|pack|packet|bottle|unit)?s?(?=\s+(?:Rs|No|\d{3,})|$)', 
        re.IGNORECASE
    )
    
    log_info(f"Processing {len(lines)} lines for item extraction...")

    for line in lines:
        line_clean = line.strip()
        if not line_clean or len(line_clean) < 3:
            continue
            
        # Noise Filter
        if any(keyword in line_clean.lower() for keyword in NOISE_KEYWORDS):
            continue

        item_found = None

        # Try Qty First Pattern
        # Handles: 10Kg Rice, 5 Chicken, 2.5 L Milk
        match = pattern_qty_first.search(line_clean)
        if match:
            qty_str, unit, name = match.groups()
            item_found = create_extracted_item(name, qty_str, unit, inventory_list)
        
        # If not found, try Name First Pattern
        if not item_found:
            match = pattern_name_first.search(line_clean)
            if match:
                name, qty_str, unit = match.groups()
                item_found = create_extracted_item(name, qty_str, unit, inventory_list)

        # FINAL FALLBACK: If no patterns matched, but the line contains a known item name
        if not item_found:
            search_list = inventory_list if inventory_list else VALID_INVENTORY_ITEMS
            for valid_name in search_list:
                if valid_name.lower() in line_clean.lower():
                    # Try to find a number in the same line for quantity
                    qty_match = re.search(r'(\d+(?:\.\d+)?)', line_clean)
                    qty = qty_match.group(1) if qty_match else "1"
                    # Try to find a unit
                    unit_match = re.search(r'(kg|g|l|ml|pcs|pack|packet|bottle|unit)s?', line_clean, re.IGNORECASE)
                    unit = unit_match.group(1) if unit_match else "pcs"
                    
                    item_found = create_extracted_item(valid_name, qty, unit, inventory_list)
                    break

        # If we found an item, add it
        if item_found and item_found.confidence >= 0.35: 
            items.append(item_found)
            log_info(f"Extracted: {item_found.name} (Qty: {item_found.quantity} {item_found.unit}) | Confidence: {item_found.confidence}")

    return items

def create_extracted_item(raw_name: str, qty_str: str, raw_unit: str, inventory_list: list[str] = None) -> ExtractedItem:
    """Helper to construct ExtractedItem with fuzzy matching and normalization."""
    raw_name = raw_name.strip()
    # Remove leading/trailing non-letters (like dots, dashes, numbers) - BUT keep parentheses for items like Rice (kiri samba)
    name_clean = re.sub(r'^[^a-zA-Z\(]+|[^a-zA-Z\)]+$', '', raw_name)
    
    if len(name_clean) < 2:
        return None

    normalized_name = correct_spelling(name_clean)
    best_match, confidence = fuzzy_match_item(normalized_name, inventory_list)
    
    # Logic: If fuzzy match is very high (e.g. 80%+), consider it existing
    is_existing = confidence >= 0.80
    
    # If the match is very weak, don't rename it to something random
    if confidence < 0.65:
        best_match = name_clean
        is_existing = False
    
    try:
        quantity = float(qty_str)
    except ValueError:
        quantity = 0.0
        
    return ExtractedItem(
        name=best_match,
        quantity=quantity,
        unit=(raw_unit or "pcs").lower(),
        confidence=round(confidence, 2),
        is_existing=is_existing
    )
