"""
Data Extractor - Parse and structure RTC document content
"""

import re
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict

from config import KANNADA_NUMERALS
from llm_engine import get_llm_engine

logger = logging.getLogger(__name__)


@dataclass
class RTCData:
    """Structured RTC data - Legacy wrapper for backward compatibility"""
    district: str = ""
    taluk: str = ""
    hobli: str = ""
    village: str = ""
    survey_number: str = ""
    hissa_number: str = ""
    owner_name: str = ""
    owner_relation: str = ""
    area_acres: float = 0.0
    area_guntas: float = 0.0
    land_type: str = ""
    mutation_number: str = ""
    encumbrances: str = ""
    raw_text: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DataExtractor:
    """Extract and parse RTC document data"""
    
    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm
        self.llm = get_llm_engine() if use_llm else None
    
    def extract(self, raw_text: str, input_data: Dict[str, str], screenshot_path: Optional[str] = None) -> Dict[str, Any]:
        """Extract high-fidelity structured data with Strict Input Policy"""
        
        # 1. Initialize result with SACROSANCT input data (Prevents Hallucinations)
        result = {
            "status": "success",
            "document_info": {"type": "Village Account Form No. 2 (RTC)", "page_no": "1/1", "valid_from": None, "digitally_signed": None, "generated_date": None},
            "administrative": {
                "district": input_data.get("district", "").strip().upper(),
                "taluk": input_data.get("taluk", "").strip().upper(),
                "hobli": input_data.get("hobli", "").strip().upper(),
                "village": input_data.get("village", "").strip().upper(),
                "survey_number": input_data.get("survey_number", "").strip(),
                "hissa_number": input_data.get("hissa_number", "").strip(),
                "old_survey_reference": None
            },
            "land": {"total_area": 0.0, "dry": 0.0, "wet": 0.0, "garden": 0.0, "other": 0.0, "classification": None},
            "ownership": {"owner": None, "father_or_husband": None, "khata_type": None, "possession": None, "cultivator": None},
            "tax": {"land_revenue": 0.0, "water_rate": 0.0, "other_cess": 0.0, "total_tax": 0.0},
            "cultivation": {"year": None, "kharif": 0.0, "rabi": 0.0, "total": 0.0},
            "mutations": {"current": None, "date": None, "previous": []},
            "irrigation": "Rainfed",
            "encumbrance": "None",
            "legal_status": "Clear",
            "timestamp": datetime.now().isoformat(),
            "raw_text": "",
            "screenshot_path": screenshot_path
        }
        
        if not screenshot_path: return result
        
        # 2. Image Refinement & Zonal Scanning
        processed_path = self._preprocess_image(screenshot_path)
        zones = self._capture_document_zones(processed_path)
        combined_text = ""
        
        for zone_name, zone_path in zones.items():
            logger.info(f"Scanning Zone: {zone_name}")
            zone_text = self._extract_text_with_tesseract(zone_path)
            combined_text += f"\n--- ZONE: {zone_name.upper()} ---\n{zone_text}\n"
        
        result["raw_text"] = combined_text
        
        # 3. LLM Fusion (Using Qwen 14B)
        if len(combined_text.strip()) > 200:
            logger.info("Fusing zonal data with LLM...")
            parsed = self.llm.parse_rtc_text(combined_text)
            if not parsed.get("parse_error"):
                data_to_merge = parsed.get("extracted_data", parsed)
                
                # Intelligent merge with INPUT PROTECTION
                for category, fields in data_to_merge.items():
                    if category == "administrative": continue # IGNORE administrative hallucinations
                    
                    if isinstance(fields, dict) and category in result:
                        for k, v in fields.items():
                            if v is not None and v != "" and v != 0.0:
                                result[category][k] = v
                    elif category in result:
                        if fields is not None:
                            result[category] = fields
                
                logger.info("✓ Zonal LLM extraction successful (Hallucinations blocked)")
                return result

        return result
    
    def extract_ec_data(self, screenshot_paths: List[str]) -> Dict[str, Any]:
        """Extract and normalize Encumbrance Certificate (EC) data using vision LLM"""
        if not screenshot_paths:
            return {"status": "error", "error": "No screenshots provided for EC extraction"}
            
        target_path = screenshot_paths[0]
        
        # Handle PDF conversion if needed (specific for Mac environments using sips)
        if target_path.lower().endswith('.pdf'):
            import subprocess
            image_path = target_path.replace('.pdf', '.png')
            try:
                logger.info(f"Converting PDF to Image using sips: {target_path}")
                subprocess.run(['sips', '-s', 'format', 'png', target_path, '--out', image_path], check=True)
                target_path = image_path
            except Exception as e:
                logger.error(f"PDF conversion failed: {e}")
                return {"status": "error", "error": f"Failed to convert PDF: {e}"}

        logger.info(f"Extracting EC details from {target_path}...")
        
        ec_prompt = """Analyze this Encumbrance Certificate (EC) image.
Extract the following information into a structured English JSON:
{
  "district": "Name",
  "taluk": "Name",
  "hobli": "Name",
  "village": "Name",
  "survey_number": "No",
  "land_type": "Agricultural/Residential",
  "coverage_period": "Start Year to End Year",
  "encumbrance_status": "Status details",
  "registration_entries": []
}

Rules:
1. Translate Kannada to English accurately.
2. If data is missing, use null.
3. Output ONLY valid JSON.
"""
        
        vision_result = self.llm.generate_vision(ec_prompt, target_path)
        try:
            # Robust JSON extraction
            json_str = vision_result.strip()
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
                
            start = json_str.find('{')
            end = json_str.rfind('}') + 1
            if start >= 0 and end > start:
                return {
                    "status": "success",
                    "extracted_data": json.loads(json_str[start:end]),
                    "raw_llm_response": vision_result
                }
            else:
                logger.error(f"JSON parsing failed. LLM returned: {vision_result}")
                return {"status": "error", "error": "Failed to parse JSON from LLM response"}
        except Exception as e:
            logger.error(f"EC extraction failure: {e}")
            return {"status": "error", "error": str(e)}

    def extract_mr(self, raw_text: str, screenshot_paths: List[str]) -> Dict[str, Any]:
        """Extract and translate Mutation Record (MR) data from text and screenshots"""
        result = {
            "status": "success",
            "type": "Mutation Record (MR)",
            "extracted_data": {},
            "screenshots": screenshot_paths,
            "timestamp": datetime.now().isoformat()
        }
        
        if not raw_text and not screenshot_paths:
            return {"status": "error", "error": "No data to extract"}
            
        # Use LLM with vision if screenshots are available
        if screenshot_paths:
            logger.info(f"Extracting MR details from {len(screenshot_paths)} screenshots using vision LLM...")
            
            mr_prompt = """Analyze these Mutation Record (MR) screenshots from Karnataka.
The screenshots show the top and bottom of a preview modal.
1. Translate all Kannada text to English.
2. Extract all key details:
   - Mutation Number
   - Acquisition Type (e.g. Gift, Sale, Succession)
   - Approval Date
   - Tahsildar/Official Name & Designation
   - Final Order/Commentary details
3. Format the entire extraction as a structured English JSON.
Ensure the translation is natural and accurate."""
            
            # Use the most comprehensive vision prompt with the best model
            # Note: We pass all screenshots to the LLM if it supports it, or handle them sequentially
            # For now, we'll combine the prompt and use the engine
            vision_result = self.llm.generate_vision(mr_prompt, screenshot_paths)
            try:
                # Basic JSON extraction from response
                start = vision_result.find('{')
                end = vision_result.rfind('}') + 1
                if start >= 0 and end > start:
                    result["extracted_data"] = json.loads(vision_result[start:end])
                else:
                    result["extracted_data"] = {"raw_text": vision_result}
            except Exception as e:
                logger.warning(f"Vision-based MR extraction failed to parse JSON: {e}")
                result["extracted_data"] = {"raw_text": vision_result}
                
        # Supplement with text-based extraction if needed
        if not result["extracted_data"] and raw_text:
            logger.info("Falling back to text-based MR extraction...")
            mr_prompt = f"Translate and extract Mutation Record details from this text:\n\n{raw_text[:4000]}"
            text_result = self.llm.generate(mr_prompt)
            result["extracted_data"] = {"raw_llm_response": text_result}
            
        return result
    
    def _capture_document_zones(self, image_path: str) -> Dict[str, str]:
        """Crop the image into logical document areas for cleaner OCR"""
        zones = {}
        try:
            from PIL import Image
            img = Image.open(image_path)
            w, h = img.size
            
            # Crops (TopLeft_X, TopLeft_Y, BottomRight_X, BottomRight_Y)
            crop_configs = {
                "header": (0, 0, w, int(h * 0.20)),          # Admin/Info
                "ownership": (0, int(h * 0.20), w, int(h * 0.45)), # Owner & Land Table
                "tax_region": (int(w * 0.5), 0, w, int(h * 0.35)), # Revenue details (often right side)
                "mutation": (0, int(h * 0.45), w, int(h * 0.65)),   # Mutation history
                "cultivation": (0, int(h * 0.65), w, h)       # Form 12 (Harvest)
            }
            
            for name, box in crop_configs.items():
                zone_img = img.crop(box)
                zone_path = image_path.replace("_proc.png", f"_zone_{name}.png")
                zone_img.save(zone_path)
                zones[name] = zone_path
                
        except Exception as e:
            logger.warning(f"Zonal cropping failed: {e}")
            zones["full_page"] = image_path
        return zones

    def _preprocess_image(self, image_path: str) -> str:
        """High-resolution enhancement pipeline"""
        try:
            from PIL import Image, ImageEnhance, ImageOps, ImageFilter
            img = Image.open(image_path)
            img = ImageOps.grayscale(img)
            img = ImageEnhance.Contrast(img).enhance(3.0) # High contrast for text
            img = img.filter(ImageFilter.SHARPEN)
            
            # Upscale 2x for OCR precision
            w, h = img.size
            img = img.resize((w*2, h*2), Image.Resampling.LANCZOS)
            
            proc_path = image_path.replace(".png", "_proc.png")
            img.save(proc_path, dpi=(300, 300))
            return proc_path
        except Exception as e:
            return image_path
    
    def _extract_from_image(self, screenshot_path: str) -> Optional[Dict[str, Any]]:
        """Use Llama 3.2 Vision to extract the exact JSON structure required by user"""
        try:
            prompt = """Analyze this RTC (Land Record) image.
Extract data with 100% precision into THIS EXACT JSON structure ONLY.
Translate Kannada to English. Ensure numeric values (Area, Taxes) are 100% accurate.

{
  "document_info": { "type": "Form 2 RTC", "page_no": "1/1", "valid_from": "date", "digitally_signed": "date", "generated_date": "date" },
  "administrative": { "district": "Name", "taluk": "Name", "hobli": "Name", "village": "Name", "survey_number": "No", "hissa_number": "No", "old_survey_reference": "Ref" },
  "land": { "total_area": 1.39, "dry": 1.39, "wet": 0, "garden": 0, "other": 0, "classification": "Dry agricultural" },
  "ownership": { "owner": "Name", "father_or_husband": "Name", "khata_type": "Patta", "possession": "Self", "cultivator": "Self" },
  "tax": { "land_revenue": 30.0, "water_rate": 0.0, "other_cess": 0.0, "total_tax": 30.0 },
  "cultivation": { "year": "2025-2026", "kharif": 0.30, "rabi": 0.0, "total": 0.30 },
  "mutations": { "current": "MR No", "date": "Date", "previous": [] },
  "irrigation": "Rainfed",
  "encumbrance": "None",
  "legal_status": "Clear"
}
Return ONLY valid JSON."""
            
            response = self.llm.generate_vision(prompt, screenshot_path)
            
            # Robust JSON extraction
            import json
            # Remove markdown if present
            clean_response = response.replace("```json", "").replace("```", "").strip()
            
            start = clean_response.find('{')
            depth = 0
            end = -1
            for i in range(start, len(clean_response)):
                if clean_response[i] == '{': depth += 1
                elif clean_response[i] == '}': 
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            
            if start >= 0 and end > start:
                return json.loads(clean_response[start:end])
        except Exception as e:
            logger.error(f"Vision extraction failed: {e}")
        return None

    def _extract_text_with_tesseract(self, image_path: str) -> str:
        """Use Tesseract OCR to extract text from enhanced image"""
        try:
            from PIL import Image
            import pytesseract
            logger.info("Running high-res Tesseract OCR...")
            # Use --psm 3 (Fully automatic)
            custom_config = r'--oem 3 --psm 3'
            text = pytesseract.image_to_string(Image.open(image_path), lang='eng+kan', config=custom_config)
            return text
        except Exception as e:
            logger.warning(f"Tesseract OCR failed: {e}")
            return ""

    def _clean_text(self, text: str) -> str:
        if not text: return ""
        for kannada, ascii_num in KANNADA_NUMERALS.items():
            text = text.replace(kannada, ascii_num)
        return re.sub(r'\s+', ' ', text).strip()
    
    def _regex_extract_owner(self, text: str) -> Dict[str, Any]:
        owner_data = {}
        for pattern in [r'(?:Owner|Khatedar)[:\s]*([A-Za-z\s\.]+)', r'S/[Oo]\s+([A-Za-z\s\.]+)']:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                owner_data['owner_names'] = [match.group(1).strip()]
                break
        return owner_data

    def _regex_extract_land(self, text: str) -> Dict[str, Any]:
        land_data = {}
        match = re.search(r'(\d+)[.\-](\d+)[.\-](\d+)', text)
        if match:
            try:
                land_data['total_land_area_acres'] = f"{match.group(1)}.{match.group(2)}"
            except: pass
        return land_data


def extract_rtc_data(raw_text: str, input_data: Dict[str, str], screenshot_path: Optional[str] = None) -> Dict[str, Any]:
    extractor = DataExtractor(use_llm=True)
    
    # Check if this is an MR flow result
    if "mr_details" in input_data:
        mr_input = input_data["mr_details"]
        return extractor.extract_mr(mr_input.get("text", ""), mr_input.get("screenshots", []))
        
    return extractor.extract(raw_text, input_data, screenshot_path)

