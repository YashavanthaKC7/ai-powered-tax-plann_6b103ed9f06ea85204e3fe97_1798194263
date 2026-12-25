# Tax Saving Assistant — AI-Powered Tax Planning & Optimisation System (FY 2025-26)

An AI-powered Indian Income Tax planning web application built with **Python (Flask)**, **SQLite**, **HTML/CSS/Vanilla JavaScript**, and **Groq Llama 3.3**.

## Key Features
- **FY 2025-26 Tax Calculation & Regime Comparison Engine**: Supports Salary, Business/Freelance, Rental, Capital Gains, and Other Income with Budget 2025 New Regime slabs (zero tax up to ₹12.75L for salaried taxpayers via ₹75,000 standard deduction + Section 87A rebate), Old Regime age-based slabs, statutory deduction caps, surcharge, and 4% Health & Education Cess.
- **Intelligent Tax Deduction Optimisation Module**: Detects unused statutory limits across Sections 80C, 80CCD(1B), 80CCD(2), 80D, 80TTA/TTB and computes exact ₹ tax savings.
- **AI-Powered Tax Advisory & Context-Aware Chatbot**: Integrates Groq's `llama-3.3-70b-versatile` model (with a built-in deterministic fallback when `GROQ_API_KEY` is not set).
- **Secure Authentication & Persistent History**: User registration, login, session management, and SQLite storage for calculations and chat history.
- **Downloadable Reports**: Export print/PDF-ready HTML or plain-text tax summary reports.

## Setup & Running Locally

1. **Create & activate virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment variables**
   Copy `.env.example` to `.env` and add your Groq API key:
   ```powershell
   Copy-Item .env.example .env
   ```

3. **Run the application**
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

4. **Run automated tests**
   ```powershell
   pytest -v
   ```
