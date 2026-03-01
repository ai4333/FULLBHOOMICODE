# LREIX v2.0 - RTC & EC Intelligence System 🏁🌍🏆

A deterministic, high-fidelity legal intelligence engine for Karnataka Land Records. BhoomiBot automates Mutation Record (MR) extraction and compares it with Encumbrance Certificates (EC) to calculate legal confidence scores.

## 🚀 One-Liner Startup
Copy and paste this into your terminal (inside the project folder) to install everything and start:

```bash
pip install flask playwright requests pillow pytesseract && playwright install chromium && python3 app.py
```

## 🛠️ Prerequisites

1. **Ollama**: [Download here](https://ollama.ai/)
2. **Pull Required Models**:
   - For MR extraction: `ollama pull qwen2.5:14b`
   - For EC Vision extraction: `ollama pull llama3.2-vision:11b`
3. **Tesseract OCR**: Ensure Tesseract is installed on your system (usually `brew install tesseract`).

## 📦 Detailed Setup

1. **Install Python Dependencies**:
   ```bash
   pip install flask playwright requests pillow pytesseract
   ```

2. **Install Browser Engine**:
   ```bash
   playwright install chromium
   ```

3. **Start the Server**:
   ```bash
   python3 app.py
   ```

4. **Access the Dashboard**:
   Open **[http://127.0.0.1:5002](http://127.0.0.1:5002)** in your browser.

## 💎 Key Features

- **Automated MR Extraction**: Fetches and translates live Mutation Records from the Bhoomi portal.
- **Smart EC Analysis**: Upload EC (Images or PDFs) to extract structured legal data.
- **Legal Confidence Scoring**: A 100-point score based on title chain, encumbrances, and land-use consistency.
- **Actionable Advice**: "How to Improve Your Score" tips provide specific steps to resolve legal discrepancies.
- **WhatsApp Integration Support**: Paste MR JSON data directly from external sources for immediate comparison.
- **Deterministic Bilingual Engine**: Dual-column view (Kannada vs. English) for verification.

## 🏗️ Core Components

- `app.py`: Flask backend with EC upload/compare routes.
- `automation.py`: Playwright engine for Bhoomi portal automation.
- `extractor.py`: Multi-modal data extraction (Text + Vision).
- `comparison_engine.py`: Legal scoring and recommendation logic.
- `templates/index.html`: Premium Cyber-Glass Dashboard.

---
**Developed for Karnataka Land Records Automation.** 🏁📖✨
