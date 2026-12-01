# Medical Device Regulatory Affairs & AI Portfolio Engine (v6)

An interactive 6-module Python/Streamlit application designed for Medical Device Regulatory Affairs specialists to showcase end-to-end compliance modeling across **US FDA (21 CFR)**, **EU MDR (2017/745)**, and **India CDSCO (MDR 2017)**.

## Key Features
1. **Regulatory Strategy & Live openFDA API Search:** Automated device classification plus live 510(k) predicate device lookup via `api.fda.gov`.
2. **Dynamic Design Controls (DHF) Traceability Matrix:** Multi-row editable table with automated orphan/gap detection.
3. **Multi-Row ISO 14971 FMEA Engine:** Live Initial RPN, Residual RPN, and ALARP acceptability calculations.
4. **Technical File & GSPR Checklist:** Interactive submission readiness tracker.
5. **Post-Market Surveillance (PMS) & Vigilance:** Automated adverse event reporting timelines for FDA, EU MDR, and India CDSCO/MvPI.
6. **AI Regulatory Co-Pilot (Pre-Loaded RAG):** Pre-indexed knowledge base (`regulatory_docs/`) containing FDA 21 CFR 820/803, EU MDR 2017/745 Annex I, and India CDSCO MDR 2017 Fourth Schedule—ready out-of-the-box without requiring manual PDF uploads.
7. **One-Click Dossier Exports:** Generates a formatted PDF Assessment Report and a multi-tab Excel Compliance Workbook.

## Local Installation
```bash
pip install -r requirements.txt
streamlit run reg_affairs_portfolio.py
```
