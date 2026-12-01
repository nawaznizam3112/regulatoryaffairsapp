# MedTech Regulatory Intelligence & Lifecycle Engine

An interactive Python/Streamlit portfolio application showcasing end-to-end **Medical Device Regulatory Affairs** workflows across **US FDA (21 CFR)**, **EU MDR (2017/745)**, and **India CDSCO (MDR 2017)**.

## Core Modules
1. **Regulatory Strategy, Classification & Live openFDA 510(k) Search:** Automated risk classification, pathway mapping, and real-time predicate device lookup via `api.fda.gov`.
2. **Design Controls & DHF Traceability Matrix:** Multi-row interactive matrix with automated gap detection for missing Verification Protocols and Validation Reports.
3. **ISO 14971 Risk Management (FMEA):** Multi-row dynamic hazard editor calculating Initial RPN, Residual RPN, and ALARP acceptability.
4. **Technical Documentation & GSPR Checklist:** Interactive submission readiness tracker.
5. **Post-Market Surveillance (PMS) & Vigilance:** Automated serious incident reporting deadline calculator across US FDA, EU MDR, and India CDSCO.
6. **AI Regulatory Co-Pilot (RAG):** Pre-loaded with 6 regulatory & international standards (`FDA 21 CFR 820/803`, `EU MDR 2017/745`, `India CDSCO MDR 2017`, `ISO 13485:2016`, `ISO 14971:2019`, `IEC 62304`) plus optional PDF SOP upload and Google Gemini / OpenAI integration.

## Local Setup
```bash
pip install -r requirements.txt
streamlit run reg_affairs_portfolio.py
```
