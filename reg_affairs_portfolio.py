import io
import os
import re
from pathlib import Path
import pandas as pd
import requests
import streamlit as st
from fpdf import FPDF
from pypdf import PdfReader

st.set_page_config(page_title="MedTech Regulatory & AI Engine", layout="wide")

# --- SESSION STATE INITIALIZATION ---
if "dhf_df" not in st.session_state:
    st.session_state.dhf_df = pd.DataFrame({
        "User Need ID": ["UN-01", "UN-02", "UN-03"],
        "Requirement": [
            "Detect AFib accurately",
            "Battery lasts 7 days",
            "Water-resistant casing",
        ],
        "Design Input": ["DI-101 (Algorithm)", "DI-102 (Li-Ion Cell)", "DI-103 (IP67 Seal)"],
        "Design Output": [
            "DO-101 (Firmware v1.2)",
            "DO-102 (Battery Spec)",
            "DO-103 (CAD Drawing)",
        ],
        "Verification Protocol": ["VP-101 (Bench Test)", "VP-102 (Run Test)", "MISSING"],
        "Validation Report": ["VAL-01 (Clinical)", "VAL-02 (Usability)", "PENDING"],
    })

if "fmea_df" not in st.session_state:
    st.session_state.fmea_df = pd.DataFrame({
        "Hazard ID": ["HAZ-01", "HAZ-02"],
        "Hazard / Failure Mode": [
            "Thermal energy / Sensor overheating",
            "False negative arrhythmia alert",
        ],
        "Init Sev (1-5)": [4, 5],
        "Init Prob (1-5)": [3, 2],
        "Risk Control Measure": [
            "Thermal cutoff sensor at 41C",
            "Dual-lead signal quality check + UI alert",
        ],
        "Res Sev (1-5)": [4, 5],
        "Res Prob (1-5)": [1, 1],
    })

if "fda_results_df" not in st.session_state:
    st.session_state.fda_results_df = pd.DataFrame()

# --- PRE-LOADED RAG CORPUS LOADER ---
def chunk_text(text, source_name, chunk_size=750, overlap=120):
    chunks = []
    cleaned = re.sub(r"\s+", " ", text).strip()
    start = 0
    idx = 1
    while start < len(cleaned):
        end = start + chunk_size
        snippet = cleaned[start:end]
        chunks.append({
            "source": f"{source_name} (Chunk {idx})",
            "text": snippet,
        })
        start += chunk_size - overlap
        idx += 1
    return chunks

@st.cache_resource
def load_default_regulatory_corpus():
    corpus = []
    docs_dir = Path("regulatory_docs")
    if docs_dir.exists():
        for file_path in sorted(docs_dir.glob("*.*")):
            if file_path.suffix.lower() == ".txt":
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                corpus.extend(chunk_text(content, file_path.name))
            elif file_path.suffix.lower() == ".pdf":
                reader = PdfReader(str(file_path))
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
                corpus.extend(chunk_text(full_text, file_path.name))
    return corpus

default_corpus = load_default_regulatory_corpus()

def retrieve_top_chunks(query, corpus, top_k=4):
    query_terms = set(re.findall(r"\w+", query.lower()))
    stop_words = {"the", "and", "for", "with", "that", "this", "are", "what", "how", "from", "into"}
    query_terms = query_terms - stop_words
    scored = []
    for item in corpus:
        text_lower = item["text"].lower()
        score = sum(1 for term in query_terms if term in text_lower)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]

def call_llm(prompt, provider, api_key):
    if not api_key:
        return None
    try:
        if provider == "Google Gemini (gemini-2.5-flash)":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
            payload = {"contents": [{"parts": [{"text": prompt}]}]}
            resp = requests.post(url, json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        elif provider == "OpenAI (gpt-4o-mini)":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a senior Medical Device Regulatory Affairs Specialist (US FDA, EU MDR, India CDSCO). Cite exact regulatory sections provided in the context.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"LLM API Error: {str(e)}"
    return None

# --- SIDEBAR: GLOBAL SETTINGS & AI CONFIG ---
st.sidebar.title("Regulatory Control Panel")
market = st.sidebar.selectbox(
    "Select Target Regulatory Market:",
    ["US FDA (21 CFR)", "EU MDR (2017/745)", "India CDSCO (MDR 2017)"],
)

device_name = st.sidebar.text_input("Device Name:", "SmartPulse Wearable ECG")
intended_use = st.sidebar.text_area(
    "Intended Use:",
    "Continuous ambulatory ECG monitoring for arrhythmia detection.",
)

st.sidebar.markdown("---")
st.sidebar.subheader("AI Co-Pilot Settings (Optional)")
llm_provider = st.sidebar.selectbox(
    "LLM Provider:",
    ["Google Gemini (gemini-2.5-flash)", "OpenAI (gpt-4o-mini)"],
)

default_key = ""
try:
    if llm_provider.startswith("Google") and "GEMINI_API_KEY" in st.secrets:
        default_key = st.secrets["GEMINI_API_KEY"]
    elif llm_provider.startswith("OpenAI") and "OPENAI_API_KEY" in st.secrets:
        default_key = st.secrets["OPENAI_API_KEY"]
except Exception:
    pass

api_key_input = st.sidebar.text_input(
    "API Key (Leave blank for Free RAG Citation Mode):",
    value=default_key,
    type="password",
)

MARKET_CONFIG = {
    "US FDA (21 CFR)": {
        "qms": "21 CFR Part 820 (QMSR / ISO 13485)",
        "tech_doc": "510(k) eSTAR / PMA Dossier",
        "pms": "MDR (21 CFR 803) & Post-Market Surveillance",
        "checklist_name": "FDA Special Controls & 21 CFR Compliance",
    },
    "EU MDR (2017/745)": {
        "qms": "EN ISO 13485:2016 + MDR Article 10",
        "tech_doc": "Annex II & III Technical Documentation",
        "pms": "PMS Plan, PSUR & Vigilance (Art. 83-87)",
        "checklist_name": "Annex I GSPR Checklist",
    },
    "India CDSCO (MDR 2017)": {
        "qms": "Fifth Schedule (QMS) / ISO 13485",
        "tech_doc": "Device Master File (DMF) & Plant Master File (PMF)",
        "pms": "Materiovigilance Programme of India (MvPI) & PSUR",
        "checklist_name": "Essential Principles Checklist (Fourth Schedule)",
    },
}

current_cfg = MARKET_CONFIG[market]

st.title(f"Regulatory Lifecycle & AI Engine: {device_name}")
st.markdown(
    f"**Active Jurisdiction:** `{market}` | **Applicable QMS:** `{current_cfg['qms']}` | **Pre-Loaded RAG Clauses:** `{len(default_corpus)}`"
)

# --- 6-MODULE NAVIGATION TABS ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "1. Strategy & openFDA API",
    "2. Design Controls (DHF)",
    "3. Risk Management (ISO 14971)",
    "4. Technical File & Checklists",
    "5. Post-Market (PMS)",
    "6. AI Regulatory Co-Pilot (RAG)",
])

# ==========================================
# MODULE 1: STRATEGY & LIVE OPENFDA API
# ==========================================
with tab1:
    st.header("Module 1: Regulatory Strategy & Live openFDA Predicate Search")
    col1, col2 = st.columns(2)

    with col1:
        invasiveness = st.selectbox(
            "Invasiveness:",
            ["Non-invasive", "Body Orifice", "Surgically Invasive", "Implantable"],
        )
        duration = st.selectbox(
            "Duration of Contact:",
            ["Transient (<60 mins)", "Short-term (<=30 days)", "Long-term (>30 days)"],
        )
        is_active = st.checkbox("Active Medical Device (Powered/Software)", value=True)

    with col2:
        st.subheader("Automated Classification Output")
        if market == "US FDA (21 CFR)":
            assigned_class = "Class II (510(k))" if is_active else "Class I (510(k) Exempt)"
            pathway = "510(k) Premarket Notification using Predicate Device"
        elif market == "EU MDR (2017/745)":
            assigned_class = "Class IIa (Rule 10)" if is_active else "Class I"
            pathway = "Notified Body Conformity Assessment (Annex IX)"
        else:
            assigned_class = "Class B (Rule 9 / Active Monitoring)" if is_active else "Class A"
            pathway = "Form MD-3/MD-5 (Manufacturing) or MD-14/MD-15 (Import)"

        st.success(f"**Assigned Classification:** {assigned_class}")
        st.info(f"**Regulatory Pathway:** {pathway}")
        st.write(f"**Required Submission Format:** {current_cfg['tech_doc']}")

    st.markdown("---")
    st.subheader("Live US FDA openFDA 510(k) Predicate Database Search")
    fda_col1, fda_col2 = st.columns([3, 1])
    with fda_col1:
        fda_query = st.text_input(
            "Search FDA 510(k) Clearances by Device Keyword:",
            value="electrocardiograph",
        )
    with fda_col2:
        st.write("")
        st.write("")
        search_btn = st.button("Query openFDA API", width="stretch")

    if search_btn and fda_query.strip():
        with st.spinner("Fetching live records from api.fda.gov..."):
            try:
                api_url = f"https://api.fda.gov/device/510k.json?search=device_name:{requests.utils.quote(fda_query)}&limit=10"
                r = requests.get(api_url, timeout=15)
                if r.status_code == 200:
                    results = r.json().get("results", [])
                    rows = []
                    for item in results:
                        rows.append({
                            "510(k) Number": item.get("k_number", "N/A"),
                            "Device Name": item.get("device_name", "N/A"),
                            "Applicant": item.get("applicant", "N/A"),
                            "Product Code": item.get("product_code", "N/A"),
                            "Decision Date": item.get("decision_date", "N/A"),
                        })
                    st.session_state.fda_results_df = pd.DataFrame(rows)
                else:
                    st.warning("No matching 510(k) clearances found for that keyword.")
            except Exception as e:
                st.error(f"openFDA Connection Error: {e}")

    if not st.session_state.fda_results_df.empty:
        st.dataframe(st.session_state.fda_results_df, width="stretch")

# ==========================================
# MODULE 2: DYNAMIC DHF TRACEABILITY MATRIX
# ==========================================
with tab2:
    st.header("Module 2: Interactive Design History File (DHF) Traceability Matrix")
    st.caption("Click '+' at the bottom of the table to add new User Needs, Design Inputs, or Verification rows.")

    edited_dhf = st.data_editor(
        st.session_state.dhf_df,
        num_rows="dynamic",
        width="stretch",
        key="dhf_editor",
    )

    missing_mask = edited_dhf.apply(
        lambda row: any(
            str(val).strip().upper() in ["", "NONE", "NAN", "MISSING", "PENDING"]
            for val in row
        ),
        axis=1,
    )
    gap_rows = edited_dhf[missing_mask]

    if not gap_rows.empty:
        st.warning(
            f"**Audit Alert:** {len(gap_rows)} requirement row(s) have incomplete Verification or Validation records. Do not freeze Design Transfer."
        )
    else:
        st.success("**Audit Check Passed:** 100% end-to-end Design Control traceability verified.")

# ==========================================
# MODULE 3: DYNAMIC ISO 14971 FMEA TABLE
# ==========================================
with tab3:
    st.header("Module 3: Multi-Row ISO 14971 Dynamic FMEA & Risk Calculator")
    st.caption("Add or edit multiple device hazards below. Initial RPN, Residual RPN, and ALARP status calculate automatically.")

    edited_fmea = st.data_editor(
        st.session_state.fmea_df,
        num_rows="dynamic",
        width="stretch",
        key="fmea_editor",
        column_config={
            "Init Sev (1-5)": st.column_config.NumberColumn(min_value=1, max_value=5, default=3),
            "Init Prob (1-5)": st.column_config.NumberColumn(min_value=1, max_value=5, default=3),
            "Res Sev (1-5)": st.column_config.NumberColumn(min_value=1, max_value=5, default=3),
            "Res Prob (1-5)": st.column_config.NumberColumn(min_value=1, max_value=5, default=1),
        },
    )

    calc_fmea = edited_fmea.copy()
    calc_fmea["Init Sev (1-5)"] = pd.to_numeric(calc_fmea["Init Sev (1-5)"], errors="coerce").fillna(1)
    calc_fmea["Init Prob (1-5)"] = pd.to_numeric(calc_fmea["Init Prob (1-5)"], errors="coerce").fillna(1)
    calc_fmea["Res Sev (1-5)"] = pd.to_numeric(calc_fmea["Res Sev (1-5)"], errors="coerce").fillna(1)
    calc_fmea["Res Prob (1-5)"] = pd.to_numeric(calc_fmea["Res Prob (1-5)"], errors="coerce").fillna(1)

    calc_fmea["Initial RPN"] = (calc_fmea["Init Sev (1-5)"] * calc_fmea["Init Prob (1-5)"]).astype(int)
    calc_fmea["Residual RPN"] = (calc_fmea["Res Sev (1-5)"] * calc_fmea["Res Prob (1-5)"]).astype(int)
    calc_fmea["ALARP Status"] = calc_fmea["Residual RPN"].apply(
        lambda r: "Acceptable (ALARP)" if r <= 6 else "Unacceptable - Mitigate"
    )

    st.subheader("Live Risk Evaluation Summary")
    st.dataframe(
        calc_fmea[["Hazard ID", "Hazard / Failure Mode", "Initial RPN", "Residual RPN", "ALARP Status"]],
        width="stretch",
    )

# ==========================================
# MODULE 4: TECHNICAL FILE & GSPR CHECKLIST
# ==========================================
with tab4:
    st.header(f"Module 4: {current_cfg['tech_doc']}")
    st.subheader(f"Checklist Type: {current_cfg['checklist_name']}")

    checklist_df = pd.DataFrame({
        "Req ID": ["REQ-1", "REQ-2", "REQ-3", "REQ-4"],
        "Standard / Requirement": [
            "Biocompatibility (ISO 10993-1)",
            "Electrical Safety & EMC (IEC 60601-1 / 1-2)",
            "Software Lifecycle (IEC 62304)",
            f"Market-Specific Labeling ({market})",
        ],
        "Applicable": [True, True, True, True],
        "Evidence Document": [
            "Cytotoxicity & Sensitization Report",
            "Accredited Lab Test Certificate",
            "Software Architecture & SRS",
            "IFU & Packaging Artwork",
        ],
        "Status": ["Complete", "Complete", "In Review", "Pending"],
    })

    edited_df = st.data_editor(
        checklist_df,
        width="stretch",
        column_config={
            "Status": st.column_config.SelectboxColumn(
                options=["Complete", "In Review", "Pending", "Not Applicable"]
            )
        },
    )
    completion = (len(edited_df[edited_df["Status"] == "Complete"]) / len(edited_df)) * 100
    st.progress(int(completion))
    st.write(f"**Submission Readiness:** {completion:.0f}%")

# ==========================================
# MODULE 5: POST-MARKET SURVEILLANCE (PMS)
# ==========================================
with tab5:
    st.header(f"Module 5: {current_cfg['pms']}")
    st.write("Automated Adverse Event Reporting Timeline Calculator:")

    event_severity = st.selectbox(
        "Select Incident Severity:",
        [
            "Serious Public Health Threat",
            "Death or Unanticipated Serious Deterioration",
            "Non-serious Device Malfunction / Complaint",
        ],
    )

    if market == "US FDA (21 CFR)":
        timelines = {
            "Serious Public Health Threat": "5 Calendar Days (5-Day MDR - 21 CFR 803.53)",
            "Death or Unanticipated Serious Deterioration": "30 Calendar Days (30-Day MDR - 21 CFR 803.50)",
            "Non-serious Device Malfunction / Complaint": "Log in Complaint File & Trend",
        }
    elif market == "EU MDR (2017/745)":
        timelines = {
            "Serious Public Health Threat": "Immediately (Max 2 Calendar Days - Art. 87)",
            "Death or Unanticipated Serious Deterioration": "Immediately (Max 10 Calendar Days - Art. 87)",
            "Non-serious Device Malfunction / Complaint": "Include in Trend Report / PSUR",
        }
    else:
        timelines = {
            "Serious Public Health Threat": "Within 48 Hours to CLA/SLA & MvPI",
            "Death or Unanticipated Serious Deterioration": "Within 10 Calendar Days (Serious Adverse Event)",
            "Non-serious Device Malfunction / Complaint": "Annual PSUR & Periodic Trend Review",
        }

    st.error(f"**Mandatory Reporting Deadline ({market}):** {timelines[event_severity]}")

# ==========================================
# MODULE 6: AI REGULATORY CO-PILOT (PRE-LOADED RAG)
# ==========================================
with tab6:
    st.header("Module 6: AI Regulatory Co-Pilot (Pre-Loaded Multi-Market RAG)")
    st.success(
        f"**Pre-Loaded Regulatory Knowledge Base Active:** Indexed `{len(default_corpus)}` clauses across **FDA 21 CFR 820/803**, **EU MDR 2017/745 Annex I**, and **India CDSCO MDR 2017 Fourth Schedule**."
    )

    uploaded_files = st.file_uploader(
        "Optional: Upload Additional Client SOPs, Test Reports, or Guidance PDFs:",
        type=["pdf", "txt"],
        accept_multiple_files=True,
    )

    active_corpus = list(default_corpus)
    if uploaded_files:
        for uf in uploaded_files:
            if uf.name.lower().endswith(".pdf"):
                reader = PdfReader(uf)
                txt = "\n".join(p.extract_text() or "" for p in reader.pages)
                active_corpus.extend(chunk_text(txt, uf.name))
            else:
                txt = uf.read().decode("utf-8", errors="ignore")
                active_corpus.extend(chunk_text(txt, uf.name))
        st.info(f"Added uploaded documents. Total active knowledge chunks: `{len(active_corpus)}`")

    st.subheader("Quick Consultant Prompts")
    q_col1, q_col2, q_col3 = st.columns(3)
    preset_prompt = ""
    if q_col1.button("Audit My DHF & FMEA Gaps", width="stretch"):
        preset_prompt = (
            f"Audit this device ({device_name}, Intended Use: {intended_use}) for {market}. "
            f"DHF gaps: {gap_rows.to_dict(orient='records')}. "
            f"FMEA risks: {calc_fmea[['Hazard ID', 'Hazard / Failure Mode', 'Residual RPN', 'ALARP Status']].to_dict(orient='records')}. "
            "Cite specific clauses from Design Controls (820.30), EU MDR GSPR, or CDSCO Fourth Schedule."
        )
    if q_col2.button("Compare 3-Market Vigilance Rules", width="stretch"):
        preset_prompt = "Compare adverse event reporting deadlines across US FDA 21 CFR 803, EU MDR Article 87, and India CDSCO MvPI with exact day limits."
    if q_col3.button("Generate 5 ISO 14971 Hazards", width="stretch"):
        preset_prompt = f"Based on the intended use '{intended_use}' and GSPR/Essential Principles safety rules, suggest 5 specific ISO 14971 hazards and risk controls for {device_name}."

    user_question = st.text_area(
        "Ask a regulatory compliance question or run a gap check:",
        value=preset_prompt,
        height=100,
        placeholder="e.g., What are the design verification and validation requirements under 21 CFR 820.30 and EU MDR GSPR 17?",
    )

    if st.button("Run AI Regulatory Analysis", type="primary") and user_question.strip():
        matches = retrieve_top_chunks(user_question, active_corpus, top_k=4)
        context_block = "\n\n".join([f"[{m['source']}]: {m['text']}" for m in matches])

        full_prompt = (
            f"Target Market: {market}\nDevice: {device_name}\nIntended Use: {intended_use}\n\n"
            f"Retrieved Regulatory Clauses:\n{context_block}\n\n"
            f"User Question:\n{user_question}\n\n"
            "Provide a clear, structured regulatory affairs response citing the exact source filenames and sections above."
        )

        with st.spinner("Analyzing regulatory clauses..."):
            llm_reply = call_llm(full_prompt, llm_provider, api_key_input.strip())

        if llm_reply:
            st.markdown("### AI Regulatory Specialist Response")
            st.markdown(llm_reply)
        else:
            st.info(
                "**Free RAG Citation Mode Active** (No API key entered — displaying exact matching clauses retrieved from the pre-loaded regulatory corpus):"
            )

        with st.expander("View Retrieved Regulatory Source Citations (Anti-Hallucination Grounding)", expanded=True):
            if matches:
                for m in matches:
                    st.markdown(f"**{m['source']}**")
                    st.write(m["text"])
                    st.markdown("---")
            else:
                st.write("No exact keyword overlap found. Try broader regulatory terms (e.g., verification, GSPR, MDR, biocompatibility, software).")

# ==========================================
# EXPORT FUNCTIONS (EXCEL & PDF)
# ==========================================
def generate_excel():
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df = pd.DataFrame({
            "Parameter": [
                "Device Name",
                "Intended Use",
                "Target Market",
                "Applicable QMS",
                "Assigned Classification",
                "Regulatory Pathway",
                "Submission Format",
                "Submission Readiness",
            ],
            "Details": [
                device_name,
                intended_use,
                market,
                current_cfg["qms"],
                assigned_class,
                pathway,
                current_cfg["tech_doc"],
                f"{completion:.0f}%",
            ],
        })
        summary_df.to_excel(writer, sheet_name="1_Regulatory_Strategy", index=False)
        edited_dhf.to_excel(writer, sheet_name="2_DHF_Traceability", index=False)
        calc_fmea.to_excel(writer, sheet_name="3_ISO14971_Risk", index=False)
        edited_df.to_excel(writer, sheet_name="4_Submission_Checklist", index=False)

        pms_df = pd.DataFrame(
            list(timelines.items()),
            columns=["Incident Category", f"Mandatory Timeline ({market})"],
        )
        pms_df.to_excel(writer, sheet_name="5_PMS_Vigilance", index=False)

        if not st.session_state.fda_results_df.empty:
            st.session_state.fda_results_df.to_excel(writer, sheet_name="6_openFDA_Predicates", index=False)

    return output.getvalue()

def generate_pdf():
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Medical Device Regulatory Assessment Report", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 6, "Generated by Regulatory Affairs & AI Portfolio Engine", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Device Profile & Regulatory Strategy", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        6,
        f"Device Name: {device_name}\n"
        f"Intended Use: {intended_use}\n"
        f"Target Jurisdiction: {market}\n"
        f"Applicable QMS: {current_cfg['qms']}\n"
        f"Classification: {assigned_class}\n"
        f"Pathway: {pathway}\n"
        f"Required Dossier: {current_cfg['tech_doc']}",
    )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Design History File (DHF) Gap Analysis", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    if not gap_rows.empty:
        for _, row in gap_rows.iterrows():
            pdf.multi_cell(
                0,
                6,
                f"[AUDIT FLAG] {row['User Need ID']} ({row['Requirement']}) - Verification: {row['Verification Protocol']} | Validation: {row['Validation Report']}",
            )
    else:
        pdf.cell(0, 6, "All Design Controls verified and validated.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. ISO 14971 Risk Management Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for _, r in calc_fmea.iterrows():
        pdf.multi_cell(
            0,
            6,
            f"- {r['Hazard ID']}: {r['Hazard / Failure Mode']} | Init RPN: {r['Initial RPN']} -> Res RPN: {r['Residual RPN']} [{r['ALARP Status']}]",
        )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"4. Technical Documentation Readiness ({completion:.0f}% Complete)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for _, row in edited_df.iterrows():
        pdf.cell(
            0,
            6,
            f"- {row['Req ID']}: {row['Standard / Requirement']} -> [{row['Status']}]",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"5. Post-Market Surveillance ({market})", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        6,
        f"Selected Scenario: {event_severity}\n"
        f"Mandatory Reporting Timeline: {timelines[event_severity]}",
    )

    return bytes(pdf.output())

# --- SIDEBAR DOWNLOAD SECTION ---
st.sidebar.markdown("---")
st.sidebar.subheader("Export Regulatory Dossier")
safe_filename = device_name.replace(" ", "_")

st.sidebar.download_button(
    label="Download PDF Assessment Report",
    data=generate_pdf(),
    file_name=f"{safe_filename}_{market[:6].strip()}_Report.pdf",
    mime="application/pdf",
)

st.sidebar.download_button(
    label="Download Multi-Tab Excel Workbook",
    data=generate_excel(),
    file_name=f"{safe_filename}_{market[:6].strip()}_Traceability.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
