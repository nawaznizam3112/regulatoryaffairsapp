# MedTech Regulatory Lifecycle Engine

An interactive Streamlit web application built to showcase end-to-end Medical Device Regulatory Affairs expertise across **US FDA (21 CFR)**, **EU MDR (2017/745)**, and **India CDSCO (MDR 2017)**.

## Key Features
1. **Multi-Jurisdiction Dropdown Selector:** Dynamically switches QMS standards, classification rules, submission formats, and vigilance reporting timelines across US FDA, EU MDR, and India CDSCO.
2. **Design Controls (DHF) Traceability Matrix:** Automatically detects and flags missing verification/validation protocols.
3. **ISO 14971 Dynamic FMEA Calculator:** Calculates initial vs. residual Risk Priority Numbers (RPN) and evaluates ALARP compliance.
4. **Interactive Technical File / GSPR Checklist:** Allows live status editing and computes real-time submission readiness percentages.
5. **Post-Market Surveillance (PMS) Timeline Engine:** Maps incident severity to statutory reporting deadlines.
6. **Automated PDF & Excel Exports:** Generates an executive PDF Gap Assessment Report and a 5-tab Excel Compliance Workbook.

## Local Installation & Running
```bash
pip install -r requirements.txt
streamlit run reg_affairs_portfolio.py
```

## Deploying to Streamlit Community Cloud
1. Upload all files in this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Select this repository and set the main file path to `reg_affairs_portfolio.py`.
4. Click **Deploy**.
