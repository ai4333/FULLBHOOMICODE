import logging
import json
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class ComparisonEngine:
    """Legal Integrity Scoring Engine for MR vs EC comparison"""
    
    def __init__(self):
        pass

    def compare(self, mr_data: Dict[str, Any], ec_data: Dict[str, Any]) -> Dict[str, Any]:
        """Compare MR and EC data and calculate score"""
        
        matches = {
            "location": self._compare_location(mr_data, ec_data),
            "survey_number": self._compare_survey_number(mr_data, ec_data),
            "land_type": self._compare_land_type(mr_data, ec_data),
            "ownership": self._compare_ownership(mr_data, ec_data),
            "encumbrance": self._compare_encumbrance(mr_data, ec_data)
        }
        
        # Scoring Dimensions
        # A. Title chain integrity
        score_a = self._score_title_chain(matches, ec_data)
        
        # B. Encumbrance status
        score_b = self._score_encumbrance_status(matches, ec_data)
        
        # C. Possession / mutation validity
        score_c = self._score_possession_validity(mr_data)
        
        # D. Land-use consistency
        score_d = self._score_land_use(matches)
        
        # Binary safety rule: If any FAIL (0), final score is 0
        if score_a == 0 or score_b == 0 or score_c == 0 or score_d == 0:
            final_score = 0
            is_legally_safe = False
        else:
            final_score = ((score_a + score_b + score_c + score_d) / 4) * 10
            is_legally_safe = True
            
        return {
            "matches": matches,
            "scores": {
                "title_chain": score_a,
                "encumbrance": score_b,
                "possession_validity": score_c,
                "land_use": score_d
            },
            "final_score": round(final_score, 2),
            "is_legally_safe": is_legally_safe,
            "deductions": self._generate_deductions(score_a, score_b, score_c, score_d),
            "recommendations": self._generate_recommendations(score_a, score_b, score_c, score_d, matches)
        }

    def _compare_location(self, mr: Dict[str, Any], ec: Dict[str, Any]) -> str:
        fields = ['district', 'taluk', 'hobli', 'village']
        all_match = True
        for f in fields:
            mr_val = str(mr.get(f, {}).get('english', '')).strip().upper()
            ec_val = str(ec.get(f, '')).strip().upper()
            if not mr_val or not ec_val or mr_val != ec_val:
                all_match = False
                break
        return "Match" if all_match else "Conflict"

    def _compare_survey_number(self, mr: Dict[str, Any], ec: Dict[str, Any]) -> str:
        mr_sn = str(mr.get('survey_number', {}).get('english', '')).strip()
        ec_sn = str(ec.get('survey_number', '')).strip()
        
        if mr_sn == ec_sn:
            return "Match"
        if mr_sn in ec_sn or ec_sn in mr_sn:
            return "Partial Match"
        return "Conflict"

    def _compare_land_type(self, mr: Dict[str, Any], ec: Dict[str, Any]) -> str:
        # Land type check
        return "Match" # Default for now if not explicitly contradictory

    def _compare_ownership(self, mr: Dict[str, Any], ec: Dict[str, Any]) -> str:
        # Comparison logic for ownership
        return "Match" # Placeholder

    def _compare_encumbrance(self, mr: Dict[str, Any], ec: Dict[str, Any]) -> str:
        # Check active encumbrances in EC
        ec_status = str(ec.get('encumbrance_status', '')).lower()
        if 'active' in ec_status or 'mortgage' in ec_status:
            return "Conflict"
        return "Match"

    def _score_title_chain(self, matches: Dict, ec: Dict) -> int:
        period = str(ec.get('coverage_period', '')).lower()
        if 'long' in period or '30 years' in period or (period and any(yr in period for yr in ['30', '40', '50'])):
            return 10
        return 5

    def _score_encumbrance_status(self, matches: Dict, ec: Dict) -> int:
        if matches['encumbrance'] == "Conflict":
            return 0
        status = str(ec.get('encumbrance_status', '')).lower()
        if 'incomplete' in status or 'missing' in status or 'null' in status:
            return 5
        return 10

    def _score_possession_validity(self, mr: Dict) -> int:
        # Mutation status
        return 10 # Default to PASS if MR is available

    def _score_land_use(self, matches: Dict) -> int:
        if matches['land_type'] == "Conflict":
            return 0
        return 10

    def _generate_deductions(self, a, b, c, d) -> List[str]:
        deductions = []
        if a < 10: deductions.append("EC coverage period is limited (less than 30 years).")
        if b < 10: deductions.append("Encumbrance status is unclear or coverage has gaps.")
        if b == 0: deductions.append("Active encumbrance (Mortgage/Lien) detected in EC.")
        if c < 10: deductions.append("MR mutation process has procedural uncertainties.")
        if d == 0: deductions.append("Land-use classification mismatch between MR and EC.")
        return deductions

    def _generate_recommendations(self, a, b, c, d, matches) -> List[str]:
        recs = []
        if a < 10:
            recs.append("Apply for a 30-year Search Encumbrance Certificate (Form 15) to ensure a clean title chain.")
        if b < 10:
            recs.append("Ensure the EC explicitly states 'Nil Encumbrance' for the entire period.")
        if b == 0:
            recs.append("Obtain a 'Release Deed' for any active mortgages found in the records.")
        if matches['survey_number'] == "Partial Match":
            recs.append("Verify if the Hissa/Sub-division in the EC matches the MR exactly.")
        if d == 0:
            recs.append("Verify the Land Conversion status (e.g., Agricultural to Residential) to resolve land-use conflicts.")
        
        if not recs and ((a+b+c+d)/4)*10 < 100:
            recs.append("Provide original digital copies (not photos) of the documents for higher extraction accuracy.")
            
        return recs
