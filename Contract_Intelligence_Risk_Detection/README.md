# AI Contract Intelligence & Risk Detection System

An academic, modular Python & Streamlit web application that analyzes uploaded **Mutual Non-Disclosure Agreements (NDAs)** in PDF format, identifies and classifies 10 standard contractual clauses, compares extracted wording against a predefined reference baseline, highlights missing clauses and unusual deviations in plain English, calculates a transparent 0–100 risk score, and exports downloadable **Markdown** and **JSON** analysis reports.

> **Academic & Preliminary Screening Disclaimer:** This project is built for preliminary contract screening and educational demonstration. It does not provide formal legal advice or replace review by a qualified lawyer.

---

## 1. Project Folder Structure

```text
Contract_Intelligence_Risk_Detection/
│
├── app.py                        # Streamlit web user interface & interactive dashboard
├── analyzer.py                   # Clause classification, baseline comparison, risk scoring & reports
├── document_utils.py             # PyMuPDF (fitz) PDF text extraction & local report saving
├── generate_samples.py           # Helper script to regenerate sample NDA PDFs
├── requirements.txt              # Python package dependencies
├── .env.example                  # Template for OpenAI API key configuration
├── .gitignore                    # Prevents secrets, venv, and cache from being committed
├── README.md                     # Complete setup, architecture, and viva documentation
│
├── .streamlit/
│   └── config.toml               # Clean light editorial theme settings
│
├── data/
│   └── nda_standards.json        # Predefined reference library of 10 standard NDA clauses (A–J)
│
├── reports/                      # Local folder where saved analysis reports are stored
│
└── sample_documents/
    ├── standard_mutual_nda.pdf   # Balanced sample NDA covering all 10 clauses (Low Risk)
    └── high_risk_flawed_nda.pdf  # Flawed sample NDA with missing clauses & perpetual terms (High Risk)
```

---

## 2. How to Set Up and Run in VS Code (Windows PowerShell)

### Step 1: Open the Project in VS Code
1. Extract `Contract_Intelligence_Risk_Detection.zip`.
2. Open **Visual Studio Code**, click **File > Open Folder...**, and select `Contract_Intelligence_Risk_Detection`.
3. Open the integrated terminal in VS Code (`Ctrl + ~` or **Terminal > New Terminal**).

### Step 2: Create and Activate a Virtual Environment
Run the following commands in the VS Code PowerShell terminal:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

*(Note: If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once and then activate again.)*

### Step 3: Install Required Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: (Optional) Configure Your OpenAI API Key
The application works **with or without** an OpenAI API key:
- **With an OpenAI API Key (AI Semantic Analysis Mode):** Uses `gpt-4o-mini` (or `gpt-4o`) with structured JSON outputs to perform contextual semantic comparison and plain-English risk explanations.
- **Without an OpenAI API Key (Offline Keyword & Heuristic Fallback Mode):** Automatically switches to transparent keyword & rule-based screening so you can demonstrate the full workflow offline.

To configure your key via `.env`:
```powershell
Copy-Item .env.example .env
```
Open `.env` in VS Code and replace `sk-your-openai-api-key-here` with your actual OpenAI API key. You can also paste the key directly into the Streamlit sidebar at runtime.

### Step 5: Launch the Streamlit Application

```powershell
streamlit run app.py
```

Your browser will automatically open `http://localhost:8501`.

---

## 3. System Architecture & Workflow

1. **PDF Upload & Validation (`app.py` + `document_utils.py`):**
   - Accepts text-based `.pdf` files and validates against empty, encrypted, or scanned/image-only documents (`MIN_VALID_TEXT_LENGTH = 200` characters).
2. **Text Extraction (`document_utils.py`):**
   - Uses **PyMuPDF (`fitz`)** to extract text page-by-page while preserving `--- Page N ---` boundaries and tracking empty pages.
3. **Standard Reference Baseline (`data/nda_standards.json`):**
   - Stores 10 core Mutual NDA categories (**A** through **J**):
     - **A.** Definition of Confidential Information
     - **B.** Permitted Use and Purpose
     - **C.** Exclusions from Confidentiality
     - **D.** Confidentiality Period
     - **E.** Return or Destruction of Information
     - **F.** Permitted Disclosure / Legal Compulsion
     - **G.** Security and Safeguarding
     - **H.** Liability and Remedies
     - **I.** Governing Law and Jurisdiction
     - **J.** Termination
4. **Dual-Mode Clause Identification & Comparison (`analyzer.py`):**
   - Classifies each clause into **Present**, **Needs Review**, or **Missing / Not Detected**, extracts supporting contract evidence, compares against the baseline, and explains implications and suggested review actions.
5. **Transparent Risk Scoring (`analyzer.py`):**
   - Assigns base risk points (`Low Risk = 10`, `Medium Risk = 50`, `High Risk = 90`), multiplies by each clause's importance weight (`1.0x`–`1.2x`), and normalizes to a **0–100** screening score:
     - **0–30:** Low Risk
     - **31–64:** Medium Risk
     - **65–100:** High Risk
6. **Interactive Dashboard & Export (`app.py` + `analyzer.py`):**
   - Displays KPIs, Executive Summary, Priority Actions, filterable clause comparisons, extracted PDF text, and downloadable `.md` and `.json` reports.

---

## 4. Testing Scenarios for Demonstration & Viva

You can test the application immediately using the two built-in sample PDFs in `sample_documents/` (or via the sidebar buttons):

1. **Balanced Mutual NDA (`sample_documents/standard_mutual_nda.pdf`):**
   - Contains all 10 standard clauses (A–J) with a 3-year survival period and mutual remedies.
   - Expected outcome: All 10 clauses detected as **Present** with **Low Risk** (~11/100 overall score).
2. **Flawed / High-Risk NDA (`sample_documents/high_risk_flawed_nda.pdf`):**
   - Intentionally omits Exclusions (C), Return/Destruction (E), Legal Compulsion (F), Security (G), and Termination (J), while imposing an indefinite/perpetual confidentiality duration (D) and unlimited one-sided liability (H).
   - Expected outcome: Flags missing clauses and high-risk deviations (~75–85/100 **High Risk** score).
3. **Error Handling Test:**
   - Upload a blank or scanned image PDF to verify that `document_utils.py` detects insufficient readable text (`< 200` characters) and shows a clear warning without crashing.

---

## 5. Known Limitations & Future Enhancements

- **Text-Based PDFs Only:** Scanned image PDFs require Optical Character Recognition (OCR, e.g., Tesseract), which can be added as a future module.
- **NDA Scope:** Currently configured with a Mutual NDA reference baseline (`data/nda_standards.json`). Additional JSON baselines (Employment, Vendor, Service, or Lease agreements) can be plugged into the same modular engine.
- **Keyword Fallback Boundaries:** Offline fallback mode relies on lexical keyword matching and red-flag heuristics; semantic nuance requires an active LLM API connection.
