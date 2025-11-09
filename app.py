import streamlit as st
import pdfplumber
import re
import pandas as pd
import json
from PIL import Image
import os
import warnings

# ---------- Suppress PDF warnings ----------
warnings.filterwarnings("ignore", message="CropBox missing from /Page")

# ---------- Page Setup (must be first Streamlit command) ----------
st.set_page_config(page_title="Credit Card Analyzer", layout="centered", page_icon="💳")

# ---------- Load CSS ----------
def load_css(file_name):
    if os.path.exists(file_name):
        with open(file_name) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    else:
        st.warning(f"⚠️ CSS file '{file_name}' not found!")

load_css("style.css")

# ---------- Smart Image Loader ----------
def smart_image(path_without_ext, **kwargs):
    """Tries to load an image (.png, .jpg, .jpeg) with absolute path."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for ext in [".png", ".jpg", ".jpeg"]:
        file_path = os.path.join(base_dir, path_without_ext + ext)
        if os.path.exists(file_path):
            image = Image.open(file_path)
            st.image(image, **kwargs)
            return
    st.warning(f"⚠️ Image not found for {path_without_ext}")

# ---------- Banner ----------
smart_image("assets/banner", use_container_width=True)
st.markdown("<h1>💳 Universal Credit Card Statement Analyzer</h1>", unsafe_allow_html=True)
st.write("Analyze your credit card statement and get key financial insights in seconds ⚡")

# ---------- Sidebar ----------
with st.sidebar:
    smart_image("assets/card", width=180)
    st.title("⚙️ Settings")
    st.info("Upload a PDF statement to begin analysis.")
    st.markdown("**Supported Banks:** HDFC, ICICI, SBI, Axis, Amex, Citi, Kotak")

uploaded_file = st.file_uploader("📁 Upload Credit Card Statement", type=["pdf"])

# ---------- Extract text ----------
def extract_text_from_pdf(file):
    text = ""
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += "\n" + page_text
    return text

# ---------- Extractor functions ----------
def find_cardholder_name(text):
    patterns = [
        r"Name[:\s]*([A-Z][A-Za-z\s]+)",
        r"Customer\s*Name[:\s]*([A-Z][A-Za-z\s]+)"
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            name = m.group(1).strip()
            name = re.sub(r"(?i)\s*For.*", "", name).strip()
            return name
    return "Not Found"

def find_account_number(text):
    m = re.search(r"Account\s*(?:Number)?[:\s-]*([Xx*–\-]*\s*\d{4})", text)
    if m:
        return m.group(1).strip()
    return "Not Found"

def find_statement_period(text):
    m = re.search(r"Opening/Closing\s*Date[:\s]*([\d/–\-]+\s*–\s*[\d/–\-]+)", text)
    if m:
        return m.group(1)
    return "Not Found"

def find_payment_due_date(text):
    m = re.search(r"Payment\s*Due\s*Date[:\s]*([0-9/]+)", text)
    if m:
        return m.group(1)
    return "Not Found"

def find_new_balance(text):
    m = re.search(r"New\s*Balance[:\s₹$]*([0-9,]+\.\d{2})", text)
    if m:
        return m.group(1).replace(",", "")
    return "Not Found"

def find_min_payment_due(text):
    m = re.search(r"Minimum\s*Payment\s*Due[:\s₹$]*([0-9,]+\.\d{2})", text)
    if m:
        return m.group(1).replace(",", "")
    return "Not Found"

def find_total_credit_limit(text):
    m = re.search(r"(?:Credit\s*Access\s*Line|Credit\s*Limit)[:\s₹$]*([0-9,]+)", text)
    if m:
        return m.group(1).replace(",", "")
    return "Not Found"

def find_available_credit(text):
    m = re.search(r"Available\s*Credit[:\s₹$]*([0-9,]+)", text)
    if m:
        return m.group(1).replace(",", "")
    return "Not Found"

# ---------- Main Logic ----------
if uploaded_file:
    with st.spinner("📖 Reading and analyzing PDF..."):
        text = extract_text_from_pdf(uploaded_file)

    if not text.strip():
        st.error("❌ No readable text found! (This PDF might be scanned. Try OCR version if needed.)")
    else:
        st.subheader("📊 Extracted Insights")

        result = {
            "Card Holder Name": find_cardholder_name(text),
            "Account Number": find_account_number(text),
            #"Statement Period": find_statement_period(text),
            "Payment Due Date": find_payment_due_date(text),
            "New Balance ($)": find_new_balance(text),
           # "Minimum Payment Due ($)": find_min_payment_due(text),
            "Total Credit Limit ($)": find_total_credit_limit(text),
            "Available Credit ($)": find_available_credit(text),
        }

        df = pd.DataFrame([result])
        st.table(df)

        # Download buttons
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download JSON",
                data=json.dumps(result, indent=2),
                file_name="statement_data.json",
                mime="application/json"
            )
        with col2:
            st.download_button(
                label="📊 Download CSV",
                data=df.to_csv(index=False),
                file_name="statement_data.csv",
                mime="text/csv"
            )

        with st.expander("🧾 View Extracted Text (First 1000 Characters)"):
            st.code(text[:1000] + ("\n... (truncated)" if len(text) > 1000 else ""))

        st.success("✅ Data extraction completed successfully!")
        smart_image("assets/bank", use_container_width=True)
else:
    st.info("⬆️ Please upload a PDF file to begin.")
