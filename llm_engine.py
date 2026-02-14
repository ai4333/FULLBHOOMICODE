"""
LLM Engine - Llama 3.1 70B Integration
Handles AI-powered text parsing and data extraction
"""

import requests
import json
import logging
from typing import Dict, Any, Optional

from config import OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_MODEL_FALLBACK, OLLAMA_VISION_MODEL

logger = logging.getLogger(__name__)


class LLMEngine:
    """Llama 3.1 70B integration for intelligent text parsing"""
    
    def __init__(self):
        self.host = OLLAMA_HOST
        self.model = OLLAMA_MODEL
        self.vision_model = OLLAMA_VISION_MODEL
        self.fallback_model = OLLAMA_MODEL_FALLBACK
        self._verified = False
    
    def verify_connection(self) -> bool:
        """Verify Ollama is running and model is available"""
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                
                # Check for primary model
                if any(self.model in name for name in model_names):
                    logger.info(f"✓ Connected to Ollama with model: {self.model}")
                    self._verified = True
                    return True
                
                # Check for fallback model
                if any(self.fallback_model in name for name in model_names):
                    logger.warning(f"Primary model not found, using fallback: {self.fallback_model}")
                    self.model = self.fallback_model
                    self._verified = True
                    return True
                
                logger.error(f"Neither {self.model} nor {self.fallback_model} found in Ollama")
                return False
            return False
        except Exception as e:
            logger.error(f"Cannot connect to Ollama: {e}")
            return False
    
        if not self._verified:
            self.verify_connection()
        
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 4096,
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                logger.error(f"Ollama error: {response.status_code} - {response.text}")
                return ""
                
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return ""

    
    def generate(self, prompt: str, system_prompt: str = "") -> str:
        """Generate a response from Llama"""
        if not self._verified:
            self.verify_connection()
        
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Low temperature for consistent parsing
                    "num_predict": 2048,
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=300  # 5 minute timeout for 14B model
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                logger.error(f"Ollama error: {response.status_code}")
                return ""
                
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return ""

    def generate_vision(self, prompt: str, image_path: str) -> str:
        """Generate a response using the vision model"""
        import base64
        
        try:
            with open(image_path, "rb") as img_file:
                img_b64 = base64.b64encode(img_file.read()).decode('utf-8')
            
            payload = {
                "model": self.vision_model,
                "prompt": prompt,
                "images": [img_b64],
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 4096, # Increased for complex JSON
                }
            }
            
            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=300
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                logger.error(f"Ollama Vision error: {response.status_code}")
                return ""
        except Exception as e:
            logger.error(f"Vision generation error: {e}")
            return ""
    
    def parse_rtc_text(self, raw_text: str) -> Dict[str, Any]:
        """Parse raw RTC text into structured data using LLM"""
        system_prompt = """You are an expert at parsing Karnataka land record documents (RTC).
Extract structured information and return as valid JSON only.
If a field is not found, use null."""

        prompt = f"""TRANSLATE KANNADA TO ENGLISH AND EXTRACT DATA. 
Be 100% accurate to the text printed in the document.

CRITICAL:
1. Land Area must be exactly as printed (Example: 1.39).
2. Owner Name must be translated accurately (Example: Latha Mahesh).
3. Land Revenue and Water Rate MUST be numeric (Example: 0.31).
4. Ignore any text that is not part of the data fields.

JSON STRUCTURE (RETURN ONLY THIS):
{{
  "document_info": {{ "type": "Village Account Form No. 2 (RTC)", "page_no": "1/1", "digitally_signed": "date", "generated_date": "date" }},
  "administrative": {{ "district": "District", "taluk": "Taluk", "hobli": "Hobli", "village": "Village", "survey_number": "number", "hissa_number": "number" }},
  "land": {{ "total_area": 1.39, "dry": 0.0, "wet": 0.0, "garden": 0.0, "classification": "Dry agricultural" }},
  "ownership": {{ "owner": "Name", "father_or_husband": "Name", "khata_type": "Patta" }},
  "tax": {{ "land_revenue": 0.31, "water_rate": 0.0, "other_cess": 0.0, "total_tax": 0.31 }},
  "cultivation": {{ "year": "2025", "kharif": 0.0, "rabi": 0.0, "total": 0.0 }},
  "mutations": {{ "current": "MR No", "previous": [] }},
  "irrigation": "Rainfed",
  "encumbrance": "None",
  "legal_status": "Clear"
}}

RTC DOCUMENT TEXT:
{raw_text[:8000]}

JSON:"""

        response = self.generate(prompt, system_prompt)
        
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        return {"raw_response": response, "parse_error": True}


# Singleton
_llm_engine: Optional[LLMEngine] = None

def get_llm_engine() -> LLMEngine:
    global _llm_engine
    if _llm_engine is None:
        _llm_engine = LLMEngine()
    return _llm_engine
