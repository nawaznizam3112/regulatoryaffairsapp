# MedTech Regulatory Lifecycle Portfolio Engine

An interactive Python/Streamlit application showcasing end-to-end Medical Device Regulatory Affairs capabilities across **US FDA (21 CFR)**, **EU MDR (2017/745)**, and **India CDSCO (MDR 2017)**.

## Core Modules Included
1. **Regulatory Strategy & Classification Engine:** Dynamic jurisdiction switching with automated device classification and submission pathway routing.
2. **Design Controls & Traceability (DHF):** Interactive traceability matrix with automated orphan-requirement audit alerts.
3. **ISO 14971 Risk Management File:** Real-time FMEA risk score calculator (initial vs. residual risk) and ALARP evaluation.
4. **Technical File & GSPR Checklist:** Interactive submission readiness tracker with live progress calculation.
5. **Post-Market Surveillance (PMS) & Vigilance:** Automated adverse event reporting timeline calculator per regulatory authority.
6. **Automated Dossier Export:** One-click generation of an executive **PDF Gap Assessment Report** and a 5-tab **Excel Traceability Workbook**.

## Local Installation
```bash
pip install -r requirements.txt
streamlit run reg_affairs_portfolio.py
```
