# Bhoomi RTC & Mutation Record (MR) Extraction System 🏁🌍🏆

A deterministic, high-fidelity data extraction engine for Karnataka Land Records, powered by Playwright and AI4Bharat IndicTrans2 NMT standards.

## 🚀 One-Liner to Run Everything
Copy and paste this into your terminal (inside the project folder) to install dependencies and start the server:

```bash
pip install flask playwright requests pillow pytesseract && playwright install chromium && python3 app.py
```

## 🛠️ Prerequisites

Before running, ensure you have **Ollama** installed and the required model pulled:

1. **Install Ollama**: [Download here](https://ollama.ai/)
2. **Pull Model**:
   ```bash
   ollama pull qwen2.5:14b
   ```

## 📦 Manual Setup

If you prefer step-by-step setup:

1. **Install Python Dependencies**:
   ```bash
   pip install flask playwright requests pillow pytesseract
   ```

2. **Install Browser Engine**:
   ```bash
   playwright install chromium
   ```

3. **Start the System**:
   ```bash
   python3 app.py
   ```

4. **Access the UI**:
   Open **[http://127.0.0.1:5001](http://127.0.0.1:5001)** in your browser.

## 💎 Key Features
- **Deterministic Bilingual Engine**: Dual-table view (Kannada vs. English) for absolute clarity.
- **IndicTrans2 NMT Quality**: Professional-grade translations for names and revenue terms.
- **Strict Data Extraction**: 100% English coverage with no missing values.
- **Parallel Display**: Side-by-side comparison of original and translated records.
- **Barcode Detection**: Automatic detection of reference barcodes from document images.

## 🏗️ Core Components
- `app.py`: Flask backend server.
- `automation.py`: Browser automation engine (Playwright).
- `extractor.py`: Data processing and LLM fusion logic.
- `llm_engine.py`: Interface for Ollama (Llama 3/Qwen) and Vision processing.
- `templates/index.html`: Premium Deep-Monochrome (Cyber-Glass) UI.

---
**Developed for Karnataka Land Records Automation.** 🏁📖✨
