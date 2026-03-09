import logging
import os
from datetime import datetime

# Setup logging
log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "logs")
os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    filename=os.path.join(log_dir, f"ocr_service_{datetime.now().strftime('%Y%m%d')}.log"),
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("OCR-Service")

def log_info(message: str):
    logger.info(message)
    print(f"INFO: {message}")

def log_error(message: str):
    logger.error(message)
    print(f"ERROR: {message}")
