# OCR & NLP Inventory Model API

FastAPI service designed to extract inventory items from printed supplier bills using OCR and NLP rules.

## Setup Instructions

1. **Install Tesseract OCR**
   - Windows: Download installer from [UB-Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) and ensure it is in your system `PATH`. Include Sinhala (`sin`) and Tamil (`tam`) language data during installation.
   - Linux: `sudo apt install tesseract-ocr tesseract-ocr-sin tesseract-ocr-tam`

2. **Create Virtual Environment**
   ```bash
   cd "OCR-NLP-Models\Inventory_model"
   python -m venv venv
   source venv/Scripts/activate  # On Windows
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Server**
   ```bash
   python main.py
   # Or using uvicorn:
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

## Future Improvement: Training an NER Model with spaCy

To improve upon Regex-based extraction, you can train a custom Named Entity Recognition (NER) model using spaCy. 

1. **Dataset Preparation**: Extract raw texts from bills and annotate them using a tool like [Doccano](https://github.com/doccano/doccano).
   Example format:
   ```json
   ["Rice 2kg", {"entities": [[0, 4, "ITEM"], [5, 6, "QUANTITY"], [6, 8, "UNIT"]]}]
   ```
2. **Training pipeline**:
   Create a spaCy pipeline script that loads a blank model (`spacy.blank("en")`), adds an "ner" component, and trains on your examples.
3. Replace the Regex extraction in `src/extract_items.py` with `nlp(raw_text)` predictions.
