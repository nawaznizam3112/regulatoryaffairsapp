import io
import pandas as pd
import streamlit as st
from fpdf import FPDF

st.set_page_config(page_title="MedTech Regulatory Engine", layout="wide")

# --- SIDEBAR: GLOBAL SETTINGS & MARKET SELECTOR ---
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

# Market-specific mapping dictionary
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

st.title(f"Regulatory Lifecycle Model: {device_name}")
st.markdown(
    f"**Active Jurisdiction:** `{market}` | **Applicable QMS:**"
    f" `{current_cfg['qms']}`"
)

# --- 5-MODULE NAVIGATION TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Strategy & Classification",
    "2. Design Controls (DHF)",
    "3. Risk Management (ISO 14971)",
    "4. Technical File & Checklists",
    "5. Post-Market (PMS)",
])

# ==========================================
# MODULE 1: STRATEGY & CLASSIFICATION ENGINE
# ==========================================
with tab1:
    st.header("Module 1: Regulatory Strategy & Classification")
    col1, col2 = st.columns(2)

    with col1:
        invasiveness = st.selectbox(
            "Invasiveness:",
            ["Non-invasive", "Body Orifice", "Surgically Invasive", "Implantable"],
        )
        duration = st.selectbox(
            "Duration of Contact:",
            [
                "Transient (<60 mins)",
                "Short-term (<=30 days)",
                "Long-term (>30 days)",
            ],
        )
        is_active = st.checkbox(
            "Active Medical Device (Powered/Software)", value=True
        )

    with col2:
        st.subheader("Automated Classification Output")
        if market == "US FDA (21 CFR)":
            assigned_class = (
                "Class II (510(k))" if is_active else "Class I (510(k) Exempt)"
            )
            pathway = "510(k) Premarket Notification using Predicate Device"
        elif market == "EU MDR (2017/745)":
            assigned_class = "Class IIa (Rule 10)" if is_active else "Class I"
            pathway = "Notified Body Conformity Assessment (Annex IX)"
        else:  # India CDSCO
            assigned_class = (
                "Class B (Rule 9 / Active Monitoring)" if is_active else "Class A"
            )
            pathway = "Form MD-3/MD-5 (Manufacturing) or MD-14/MD-15 (Import)"

        st.success(f"**Assigned Classification:** {assigned_class}")
        st.info(f"**Regulatory Pathway:** {pathway}")
        st.write(f"**Required Submission Format:** {current_cfg['tech_doc']}")

# ==========================================
# MODULE 2: DESIGN CONTROLS & TRACEABILITY
# ==========================================
with tab2:
    st.header("Module 2: Design History File (DHF) Traceability Matrix")
    st.write(
        "Automated orphan-requirement detector ensures every User Need links to"
        " Verification & Validation."
    )

    dhf_data = pd.DataFrame({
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

    def highlight_gaps(val):
        color = "#ffcccc" if val in ["MISSING", "PENDING"] else ""
        return f"background-color: {color}"

    st.dataframe(dhf_data.style.map(highlight_gaps), width="stretch")
    st.warning(
        "**Audit Alert:** `UN-03` is missing a Verification Protocol. Do not"
        " freeze Design Transfer."
    )

# ==========================================
# MODULE 3: ISO 14971 RISK MANAGEMENT FILE
# ==========================================
with tab3:
    st.header("Module 3: ISO 14971 Dynamic FMEA & Risk Calculator")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        hazard = st.text_input("Hazard:", "Thermal energy / Overheating")
        init_sev = st.slider("Initial Severity (1-5):", 1, 5, 4)
        init_prob = st.slider("Initial Probability (1-5):", 1, 5, 3)
    with col_b:
        control = st.text_input(
            "Risk Control Measure:", "Thermal cutoff sensor at 41C"
        )
        res_sev = st.slider("Residual Severity (1-5):", 1, 5, 4)
        res_prob = st.slider("Residual Probability (1-5):", 1, 5, 1)
    with col_c:
        init_rpn = init_sev * init_prob
        res_rpn = res_sev * res_prob
        risk_status = (
            "Acceptable (ALARP)" if res_rpn <= 6 else "Unacceptable Risk"
        )
        st.metric("Initial Risk Score (S x P)", f"{init_rpn} / 25")
        st.metric(
            "Residual Risk Score (S x P)",
            f"{res_rpn} / 25",
            delta=f"{res_rpn - init_rpn}",
            delta_color="inverse",
        )
        if res_rpn <= 6:
            st.success(f"Risk Status: {risk_status}")
        else:
            st.error(f"Risk Status: {risk_status}")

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

    edited_df = st.data_editor(checklist_df, width="stretch")
    completion = (
        len(edited_df[edited_df["Status"] == "Complete"]) / len(edited_df)
    ) * 100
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
            "Serious Public Health Threat": "5 Calendar Days (5-Day MDR)",
            "Death or Unanticipated Serious Deterioration": "30 Calendar Days (30-Day MDR)",
            "Non-serious Device Malfunction / Complaint": "Log in Complaint File & Trend",
        }
    elif market == "EU MDR (2017/745)":
        timelines = {
            "Serious Public Health Threat": "Immediately (Max 2 Calendar Days)",
            "Death or Unanticipated Serious Deterioration": "Immediately (Max 10 Calendar Days)",
            "Non-serious Device Malfunction / Complaint": "Include in Trend Report / PSUR",
        }
    else:  # India CDSCO
        timelines = {
            "Serious Public Health Threat": "Within 48 Hours to CLA/SLA & MvPI",
            "Death or Unanticipated Serious Deterioration": "Within 10 Calendar Days (Serious Adverse Event)",
            "Non-serious Device Malfunction / Complaint": "Annual PSUR & Periodic Trend Review",
        }

    st.error(
        f"**Mandatory Reporting Deadline ({market}):**"
        f" {timelines[event_severity]}"
    )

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
        summary_df.to_excel(
            writer, sheet_name="1_Regulatory_Strategy", index=False
        )
        dhf_data.to_excel(writer, sheet_name="2_DHF_Traceability", index=False)

        risk_df = pd.DataFrame({
            "Hazard": [hazard],
            "Initial Severity": [init_sev],
            "Initial Probability": [init_prob],
            "Initial RPN": [init_rpn],
            "Risk Control": [control],
            "Residual Severity": [res_sev],
            "Residual Probability": [res_prob],
            "Residual RPN": [res_rpn],
            "Status": [risk_status],
        })
        risk_df.to_excel(writer, sheet_name="3_ISO14971_Risk", index=False)
        edited_df.to_excel(
            writer, sheet_name="4_Submission_Checklist", index=False
        )
        pms_df = pd.DataFrame(
            list(timelines.items()),
            columns=["Incident Category", f"Mandatory Timeline ({market})"],
        )
        pms_df.to_excel(writer, sheet_name="5_PMS_Vigilance", index=False)

    return output.getvalue()


def generate_pdf():
    pdf = FPDF()
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        10,
        "Medical Device Regulatory Assessment Report",
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(
        0,
        6,
        "Generated by Regulatory Affairs Portfolio Engine",
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(6)

    # Section 1: Strategy & Classification
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "1. Device Profile & Regulatory Strategy",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    section1_lines = [
        f"Device Name: {device_name}",
        f"Intended Use: {intended_use}",
        f"Target Jurisdiction: {market}",
        f"Applicable QMS: {current_cfg['qms']}",
        f"Classification: {assigned_class}",
        f"Pathway: {pathway}",
        f"Required Dossier: {current_cfg['tech_doc']}",
    ]
    pdf.multi_cell(0, 6, "\n".join(section1_lines))
    pdf.ln(4)

    # Section 2: Design Control Audit
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "2. Design History File (DHF) Gap Analysis",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    gaps = dhf_data[
        dhf_data["Verification Protocol"].isin(["MISSING", "PENDING"])
    ]
    if not gaps.empty:
        for _, row in gaps.iterrows():
            gap_msg = (
                f"[AUDIT FLAG] {row['User Need ID']} ({row['Requirement']}) -"
                f" Verification: {row['Verification Protocol']} | Validation:"
                f" {row['Validation Report']}"
            )
            pdf.multi_cell(0, 6, gap_msg)
    else:
        pdf.cell(
            0,
            6,
            "All Design Controls verified and validated.",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(4)

    # Section 3: ISO 14971 Risk Summary
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "3. ISO 14971 Risk Management Summary",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    section3_lines = [
        f"Evaluated Hazard: {hazard}",
        f"Initial Risk Score: {init_rpn}/25 -> Mitigation: {control}",
        f"Residual Risk Score: {res_rpn}/25 ({risk_status})",
    ]
    pdf.multi_cell(0, 6, "\n".join(section3_lines))
    pdf.ln(4)

    # Section 4: Submission Readiness
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        f"4. Technical Documentation Readiness ({completion:.0f}% Complete)",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    for _, row in edited_df.iterrows():
        pdf.cell(
            0,
            6,
            f"- {row['Req ID']}: {row['Standard / Requirement']} ->"
            f" [{row['Status']}]",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(4)

    # Section 5: Post-Market Surveillance
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        f"5. Post-Market Surveillance ({market})",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    section5_lines = [
        f"Selected Scenario: {event_severity}",
        f"Mandatory Reporting Timeline: {timelines[event_severity]}",
    ]
    pdf.multi_cell(0, 6, "\n".join(section5_lines))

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
