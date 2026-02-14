import logging
import os
from flask import Flask, render_template, request, jsonify
from automation import run_rtc_extraction
from extractor import extract_rtc_data
import asyncio

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/extract', methods=['POST'])
async def extract():
    data = request.json
    district = data.get('district')
    taluk = data.get('taluk')
    hobli = data.get('hobli')
    village = data.get('village')
    survey_number = data.get('survey_number')
    surnoc = data.get('surnoc')
    hissa = data.get('hissa')

    logger.info(f"Extracting for: {district}, {taluk}, {hobli}, {village}, {survey_number}")
    
    # Run the automation flow
    try:
        # Flask 2.0+ supports async view functions directly
        result = await run_rtc_extraction(district, taluk, hobli, village, survey_number, surnoc, hissa)
        
        if result['status'] == 'success':
            # Extract data using LLM
            extracted = extract_rtc_data(result.get('extracted_text', ''), data, result.get('screenshot_path'))
            return jsonify({
                'status': 'success',
                'data': extracted,
                'automation_result': result
            })
        else:
            return jsonify({'status': 'error', 'message': result.get('error', 'Unknown error')})
            
    except Exception as e:
        logger.error(f"API Error: {e}")
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5001)
