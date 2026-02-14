import asyncio
import json
import logging
from automation import run_rtc_extraction
from extractor import extract_rtc_data

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    # Input data provided by the user in context
    input_data = {
        "district": "Mysore",
        "taluk": "K.R.Nagar",
        "hobli": "HOSAGRAHARA",
        "village": "MANCHANAHALLI",
        "survey_number": "507",
        "surnoc": "*",
        "hissa": "*"
    }
    
    print("\n" + "="*50)
    print("STARTING BHOOMI RTC & MR EXTRACTION FLOW")
    print("="*50)
    
    try:
        # 1. Run Browser Automation (RTC + MR Popup Scroll)
        print("\n[1/2] Running Browser Automation...")
        result = await run_rtc_extraction(
            input_data["district"],
            input_data["taluk"],
            input_data["hobli"],
            input_data["village"],
            input_data["survey_number"],
            input_data["surnoc"],
            input_data["hissa"]
        )
        
        if result["status"] != "success":
            print(f"\n❌ Automation Failed: {result.get('error')}")
            return

        print("✓ Automation Successful")
        
        # 2. Extract Data using LLM & Vision
        print("\n[2/2] Extracting & Translating Data (LLM/Vision)...")
        extracted_data = extract_rtc_data(
            result.get("extracted_text", ""), 
            input_data, 
            result.get("screenshot_path")
        )
        
        # Use the structured data we already extracted in automation
        if "translated_data" in result:
            print("✓ Using pre-extracted & translated MR data")
            if isinstance(extracted_data, dict):
                extracted_data["mutation_record_details"] = result["translated_data"]
            else:
                extracted_data = {"mutation_record_details": result["translated_data"]}
        elif "mr_details" in result:
            # Fallback to LLM if needed (but we prefer JS extraction)
            print("✓ Detected Mutation Records (MR), processing popup data...")
            mr_extracted = extract_rtc_data("", {"mr_details": result["mr_details"]})
            if isinstance(extracted_data, dict):
                extracted_data["mutation_record_details"] = mr_extracted.get("extracted_data", {})
        
        # Output final result
        print("\n" + "="*50)
        print("FINAL EXTRACTED DATA")
        print("="*50)
        print(json.dumps(extracted_data, indent=2))
        
        # Save to file
        output_file = "final_extracted_data.json"
        with open(output_file, "w") as f:
            json.dump(extracted_data, f, indent=2)
        print(f"\n✓ Data saved to {output_file}")
        
    except Exception as e:
        logger.error(f"Execution failed: {e}")
        print(f"\n❌ Error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(main())
