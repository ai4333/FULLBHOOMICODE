"""
BhoomiBot Configuration
Settings for Karnataka Bhoomi RTC extraction system
"""

# =============================================================================
# OLLAMA / LLM CONFIGURATION
# =============================================================================
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5:14b"
OLLAMA_VISION_MODEL = "llama3.2-vision:11b" 
 
 # Fallback to 8B if primary not available
OLLAMA_MODEL_FALLBACK = "llama3.1:8b"

# =============================================================================
# BHOOMI PORTAL CONFIGURATION
# =============================================================================
BHOOMI_PORTAL_URL = "https://landrecords.karnataka.gov.in/service154"

# =============================================================================
# BROWSER CONFIGURATION
# =============================================================================
BROWSER_HEADLESS = False  # Set True for headless mode
BROWSER_SLOW_MO = 100     # Slow down actions by this many ms (helps stability)

# =============================================================================
# TIMEOUT CONFIGURATION (in milliseconds)
# =============================================================================
TIMEOUT_PAGE_LOAD = 120000     # 120 seconds for page load (Bhoomi portal is extremely flaky)
TIMEOUT_DROPDOWN_LOAD = 10000  # 10 seconds for dropdown AJAX
TIMEOUT_ELEMENT_WAIT = 20000   # 20 seconds for element to appear
TIMEOUT_DOM_STABLE = 10000     # 10 seconds for DOM to stabilize
TIMEOUT_AFTER_CLICK = 3000     # 3 seconds wait after clicks

# =============================================================================
# SCREENSHOT CONFIGURATION
# =============================================================================
SCREENSHOT_DIR = "static/screenshots"
SAVE_SCREENSHOTS = True

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================
LOG_LEVEL = "INFO"
LOG_FILE = "newwayof_bhoomi.log"

# =============================================================================
# KANNADA TO ENGLISH MAPPINGS
# =============================================================================
KANNADA_NUMERALS = {
    '೦': '0', '೧': '1', '೨': '2', '೩': '3', '೪': '4',
    '೫': '5', '೬': '6', '೭': '7', '೮': '8', '೯': '9'
}

KANNADA_LABELS = {
    "ಜಿಲ್ಲೆ": "district",
    "ತಾಲೂಕು": "taluk",
    "ಹೋಬಳಿ": "hobli",
    "ಗ್ರಾಮ": "village",
    "ಸರ್ವೆ ನಂಬರ್": "survey_number",
    "ಹಿಸ್ಸಾ": "hissa",
    "ಮಾಲೀಕರ ಹೆಸರು": "owner_name",
    "ವಿಸ್ತೀರ್ಣ": "area",
    "ಎಕರೆ": "acres",
    "ಗುಂಟೆ": "guntas",
}
