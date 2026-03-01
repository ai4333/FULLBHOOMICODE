import logging
import os
from flask import Flask, render_template, request, jsonify
from automation import run_rtc_extraction
from extractor import extract_rtc_data, DataExtractor
from comparison_engine import ComparisonEngine
from werkzeug.utils import secure_filename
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

@app.route('/api/upload-ec', methods=['POST'])
def upload_ec():
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file part'})
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No selected file'})
    
    if file:
        filename = secure_filename(file.filename)
        upload_dir = os.path.join('static', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)
        
        # Extract data from EC
        extractor = DataExtractor(use_llm=True)
        result = extractor.extract_ec_data([filepath])
        
        if result['status'] == 'success':
            return jsonify({
                'status': 'success',
                'filepath': filepath,
                'extracted_data': result['extracted_data']
            })
        else:
            return jsonify({'status': 'error', 'message': result.get('error', 'Extraction failed')})

@app.route('/api/compare', methods=['POST'])
def compare():
    data = request.json
    mr_data = data.get('mr_data')
    ec_data = data.get('ec_data')
    
    if not mr_data or not ec_data:
        return jsonify({'status': 'error', 'message': 'Missing data for comparison'})
    
    engine = ComparisonEngine()
    comparison_result = engine.compare(mr_data, ec_data)
    
    return jsonify({
        'status': 'success',
        'result': comparison_result
    })

if __name__ == '__main__':
    app.run(debug=True, port=5002)
