# -*- coding: utf-8 -*-
"""Data Quality Audit & Before/After Dashboard app."""

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Data Quality Audit Project", layout="wide")

# Page styling, hero card, issue banner, problem chips, and watermark
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B132B;
        background-image:
            radial-gradient(circle at 15% 15%, rgba(0, 180, 216, 0.14), transparent 35%),
            radial-gradient(circle at 85% 20%, rgba(124, 58, 237, 0.12), transparent 35%),
            linear-gradient(rgba(0, 180, 216, 0.04) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0, 180, 216, 0.04) 1px, transparent 1px);
        background-size: 100% 100%, 100% 100%, 32px 32px, 32px 32px;
    }
    .hero-box {
        background: linear-gradient(135deg, #1C2541 0%, #111936 100%);
        border: 1px solid rgba(0, 180, 216, 0.35);
        border-radius: 14px;
        padding: 24px 28px;
        margin-bottom: 18px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .hero-badge {
        display: inline-block;
        background: rgba(0, 180, 216, 0.18);
        color: #48CAE4;
        border: 1px solid rgba(0, 180, 216, 0.45);
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.5px;
        margin-bottom: 10px;
    }
    .hero-title {
        font-size: 32px;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0 0 8px 0;
    }
    .hero-sub {
        font-size: 15px;
        color: #CBD5E1;
        margin: 0;
    }
    .feature-card {
        background: #1C2541;
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-top: 3px solid #00B4D8;
        border-radius: 12px;
        padding: 18px;
        height: 100%;
    }
    .feature-card h4 {
        color: #F8FAFC;
        margin: 0 0 6px 0;
        font-size: 16px;
    }
    .feature-card p {
        color: #94A3B8;
        margin: 0;
        font-size: 13.5px;
        line-height: 1.45;
    }
    .audit-banner-warn {
        background: rgba(245, 158, 11, 0.12);
        border: 1px solid rgba(245, 158, 11, 0.45);
        border-left: 4px solid #F59E0B;
        border-radius: 10px;
        padding: 14px 18px;
        margin: 12px 0 16px 0;
        color: #FDE68A;
        font-size: 14.5px;
    }
    .audit-banner-ok {
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.45);
        border-left: 4px solid #10B981;
        border-radius: 10px;
        padding: 14px 18px;
        margin: 12px 0 16px 0;
        color: #A7F3D0;
        font-size: 14.5px;
    }
    .prob-chip {
        display: inline-block;
        background: #1C2541;
        border: 1px solid rgba(0, 180, 216, 0.35);
        border-radius: 8px;
        padding: 8px 12px;
        margin-right: 8px;
        margin-bottom: 8px;
        color: #E2E8F0;
        font-size: 13px;
    }
    .prob-chip strong {
        color: #48CAE4;
    }
    .watermark-fixed {
        position: fixed;
        bottom: 14px;
        right: 20px;
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 1.2px;
        color: rgba(248, 250, 252, 0.16);
        pointer-events: none;
        z-index: 50;
        user-select: none;
    }
    </style>

    <div class="hero-box">
        <div class="hero-badge">AUTOMATED ETL & DATA QUALITY ENGINE</div>
        <div class="hero-title">Data Quality Audit & Before/After Dashboard</div>
        <p class="hero-sub">
            Detect missing cells, duplicate records, negative anomalies, and schema issues—then apply configurable cleaning rules with instant visual proof.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)


def build_sample_orders() -> pd.DataFrame:
    # Seeded dummy orders table so I can test messy data without hunting for a file
    generator = np.random.default_rng(42)
    row_count = 100

    orders = pd.DataFrame({
        "order_id": np.arange(1, row_count + 1),
        "region": generator.choice(["North", "South", "East", "West"], size=row_count),
        "category": generator.choice(["Electronics", "Clothing", "Home", "Books"], size=row_count),
        "quantity": generator.integers(1, 20, size=row_count).astype(float),
        "amount": np.round(generator.uniform(200, 10000, size=row_count), 2),
    })

    # Toss in some blanks, minus values, a wild spike, and repeated rows to test the rules
    orders.loc[[3, 12, 25, 40, 67], "amount"] = np.nan
    orders.loc[[8, 55], "quantity"] = np.nan
    orders.loc[[5, 19, 73], "quantity"] = -4.0
    orders.loc[88, "amount"] = 180000.0
    orders = pd.concat([orders, orders.iloc[[0, 1, 2]]], ignore_index=True)
    return orders


def read_dataset_file(uploaded) -> pd.DataFrame:
    # Figure out file format by extension and load it into pandas
    ext = uploaded.name.lower()

    if ext.endswith(".csv"):
        return pd.read_csv(uploaded)
    if ext.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded)
    if ext.endswith(".json"):
        return pd.read_json(uploaded)
    if ext.endswith(".txt"):
        # Text files here are usually comma or tab separated, so try comma first
        try:
            return pd.read_csv(uploaded, sep=",")
        except Exception:
            uploaded.seek(0)
            return pd.read_csv(uploaded, sep="\t")

    raise ValueError("Unsupported file type. Please upload CSV, XLSX, XLS, JSON, or TXT.")


def compute_health_metrics(table: pd.DataFrame) -> dict:
    # Quick snapshot of blanks, repeated rows, negative numbers, and a 0-100 health score
    total_rows, total_cols = table.shape
    cell_total = max(1, total_rows * total_cols)

    null_count = int(table.isna().sum().sum())
    dupe_count = int(table.duplicated().sum())

    numeric_fields = table.select_dtypes(include=[np.number]).columns.tolist()
    minus_count = sum(int((table[col].dropna() < 0).sum()) for col in numeric_fields)

    completeness_pct = ((cell_total - null_count) / cell_total) * 100.0
    uniqueness_pct = ((max(1, total_rows) - dupe_count) / max(1, total_rows)) * 100.0
    validity_pct = max(0.0, 100.0 - (minus_count / cell_total) * 400.0)

    quality_score = round((completeness_pct * 0.4) + (uniqueness_pct * 0.3) + (validity_pct * 0.3), 1)

    return {
        "rows": total_rows,
        "cols": total_cols,
        "missing_cells": null_count,
        "duplicates": dupe_count,
        "negatives": minus_count,
        "score": quality_score,
    }


def apply_cleaning_rules(
    source_df: pd.DataFrame,
    num_columns: list,
    text_columns: list,
    drop_dupes: bool,
    zero_negatives: bool,
    num_strategy: str,
    fill_blank_text: bool,
) -> pd.DataFrame:
    # Work on a copy so the raw table stays untouched for Before vs After charts
    cleaned = source_df.copy()

    if drop_dupes:
        cleaned = cleaned.drop_duplicates()

    for col in num_columns:
        if col not in cleaned.columns:
            continue
        if zero_negatives:
            # Clamp negative values at 0 instead of letting impossible totals slip through
            cleaned[col] = cleaned[col].clip(lower=0)
        if num_strategy == "Median":
            med_val = cleaned[col].median()
            if pd.notna(med_val):
                cleaned[col] = cleaned[col].fillna(med_val)
        elif num_strategy == "Mean":
            avg_val = cleaned[col].mean()
            if pd.notna(avg_val):
                cleaned[col] = cleaned[col].fillna(avg_val)

    if fill_blank_text:
        for col in text_columns:
            if col in cleaned.columns:
                cleaned[col] = cleaned[col].fillna("Unknown")

    return cleaned


# --- STEP A: FILE UPLOAD OR BUILT-IN SAMPLE ---
upload_col, sample_col = st.columns([3, 1])
with upload_col:
    file_input = st.file_uploader(
        "Upload your file (CSV, Excel, JSON, TXT)",
        type=["csv", "xlsx", "xls", "json", "txt"],
    )
with sample_col:
    st.write("")
    st.write("")
    use_sample_btn = st.button("Use Sample Dirty File", width="stretch")

# Keep loaded data across widget reruns
if "raw_df" not in st.session_state:
    st.session_state.raw_df = None

if file_input is not None:
    try:
        st.session_state.raw_df = read_dataset_file(file_input)
        st.success(f"Loaded file: {file_input.name}")
    except Exception as err:
        st.error(f"Could not read file: {err}")
        st.stop()
elif use_sample_btn:
    st.session_state.raw_df = build_sample_orders()
    st.info("Loaded built-in sample dirty dataset.")

active_df = st.session_state.raw_df

# Show the 3-step overview cards until the user loads a dataset
if active_df is None:
    card_1, card_2, card_3 = st.columns(3)
    with card_1:
        st.markdown(
            """
            <div class="feature-card">
                <h4>1. Raw Health Audit</h4>
                <p>Calculates an overall Data Quality Score and scans every column for nulls, exact duplicates, and negative values.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with card_2:
        st.markdown(
            """
            <div class="feature-card" style="border-top-color: #8B5CF6;">
                <h4>2. Rule-Based Cleaning</h4>
                <p>Configure deduplication, negative-value handling, and Mean/Median imputation from the left control panel.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with card_3:
        st.markdown(
            """
            <div class="feature-card" style="border-top-color: #10B981;">
                <h4>3. Before vs. After Proof</h4>
                <p>Compare pre- and post-cleaning metrics side-by-side with interactive charts and download the cleaned CSV instantly.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.stop()

if active_df.empty:
    st.warning("The loaded dataset has 0 rows. Try another file or the sample dataset.")
    st.stop()

# --- STEP B: CLEANING CONTROLS IN SIDEBAR ---
st.sidebar.header("Cleaning Rules")
opt_dedupe = st.sidebar.checkbox("Remove duplicate rows", value=True)
opt_zero_neg = st.sidebar.checkbox("Set negative numbers to 0", value=True)
opt_num_fill = st.sidebar.selectbox(
    "Fill missing numbers using",
    ["Median", "Mean", "Do not fill"],
)
opt_text_fill = st.sidebar.checkbox("Fill missing text with 'Unknown'", value=True)

# --- STEP C: BEFORE CLEANING AUDIT ---
raw_summary = compute_health_metrics(active_df)

st.header("1. Before Automation (Raw Data Check)")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Quality Score", f"{raw_summary['score']}%")
k2.metric("Rows x Columns", f"{raw_summary['rows']} x {raw_summary['cols']}")
k3.metric("Missing Cells", raw_summary["missing_cells"])
k4.metric("Duplicates / Negatives", f"{raw_summary['duplicates']} / {raw_summary['negatives']}")

# Quick summary banner for whatever problems showed up first
detected_problems = []
if raw_summary["missing_cells"] > 0:
    detected_problems.append(f"{raw_summary['missing_cells']} missing cell(s)")
if raw_summary["duplicates"] > 0:
    detected_problems.append(f"{raw_summary['duplicates']} duplicate row(s)")
if raw_summary["negatives"] > 0:
    detected_problems.append(f"{raw_summary['negatives']} negative value(s)")

if detected_problems:
    st.markdown(
        f'<div class="audit-banner-warn"><strong>Issues Detected:</strong> {", ".join(detected_problems)} across {raw_summary["rows"]:,} rows × {raw_summary["cols"]} columns.</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        '<div class="audit-banner-ok"><strong>Clean Baseline:</strong> No missing cells, exact duplicates, or negative numeric values detected in the raw dataset.</div>',
        unsafe_allow_html=True,
    )

# Highlight top 3 columns with the highest missing + negative counts
problem_columns = []
for col_name in active_df.columns:
    na_total = int(active_df[col_name].isna().sum())
    neg_total = int((active_df[col_name].dropna() < 0).sum()) if pd.api.types.is_numeric_dtype(active_df[col_name]) else 0
    combined_issues = na_total + neg_total
    if combined_issues > 0:
        problem_columns.append((col_name, combined_issues, na_total, neg_total))

problem_columns.sort(key=lambda entry: entry[1], reverse=True)

if problem_columns:
    st.markdown("**Top Problem Columns (by total issues)**")
    badge_markup = ""
    for col_name, total_prob, na_total, neg_total in problem_columns[:3]:
        reasons = []
        if na_total > 0:
            reasons.append(f"{na_total} missing")
        if neg_total > 0:
            reasons.append(f"{neg_total} negative")
        badge_markup += (
            f'<span class="prob-chip"><strong>{col_name}</strong>: '
            f'{total_prob} issue(s) <em>({", ".join(reasons)})</em></span>'
        )
    st.markdown(badge_markup, unsafe_allow_html=True)

# Per-column breakdown table
st.subheader("Column-by-Column Audit Table")
per_col_records = []
for col_name in active_df.columns:
    na_total = int(active_df[col_name].isna().sum())
    neg_total = int((active_df[col_name].dropna() < 0).sum()) if pd.api.types.is_numeric_dtype(active_df[col_name]) else 0
    per_col_records.append({
        "Column": col_name,
        "Type": str(active_df[col_name].dtype),
        "Missing Values": na_total,
        "Negative Values": neg_total,
    })
st.dataframe(pd.DataFrame(per_col_records), width="stretch", hide_index=True)

num_cols = active_df.select_dtypes(include=[np.number]).columns.tolist()
cat_cols = active_df.select_dtypes(exclude=[np.number]).columns.tolist()

chosen_num = None
chosen_cat = None

if num_cols:
    chosen_num = st.selectbox("Choose a numeric column to view charts & comparison", num_cols)
    if cat_cols:
        chosen_cat = st.selectbox("Choose a category column for grouping (optional)", cat_cols)

    raw_chart_l, raw_chart_r = st.columns(2)
    with raw_chart_l:
        st.caption("Raw Values Trend (Before Cleaning)")
        st.line_chart(active_df[chosen_num].dropna().reset_index(drop=True), width="stretch")
    with raw_chart_r:
        if chosen_cat:
            st.caption(f"Raw Sum of {chosen_num} by {chosen_cat} (Before Cleaning)")
            raw_grouped = active_df.groupby(chosen_cat, dropna=False)[chosen_num].sum()
            st.bar_chart(raw_grouped, width="stretch")
        else:
            st.caption("Raw Summary Statistics")
            st.dataframe(active_df[[chosen_num]].describe(), width="stretch")

# --- STEP D: APPLY SELECTED CLEANING RULES ---
cleaned_df = apply_cleaning_rules(
    source_df=active_df,
    num_columns=num_cols,
    text_columns=cat_cols,
    drop_dupes=opt_dedupe,
    zero_negatives=opt_zero_neg,
    num_strategy=opt_num_fill,
    fill_blank_text=opt_text_fill,
)

# --- STEP E: AFTER CLEANING CHECK ---
clean_summary = compute_health_metrics(cleaned_df)

st.divider()
st.header("2. After Automation (Cleaned Data Check)")
c_m1, c_m2, c_m3, c_m4 = st.columns(4)
c_m1.metric("New Quality Score", f"{clean_summary['score']}%", delta=f"{clean_summary['score'] - raw_summary['score']:+.1f}%")
c_m2.metric("New Row Count", clean_summary["rows"], delta=f"{clean_summary['rows'] - raw_summary['rows']:+d}")
c_m3.metric("Remaining Missing Cells", clean_summary["missing_cells"], delta=f"{clean_summary['missing_cells'] - raw_summary['missing_cells']:+d}")
c_m4.metric("Remaining Duplicates / Negatives", f"{clean_summary['duplicates']} / {clean_summary['negatives']}")

if chosen_num:
    clean_chart_l, clean_chart_r = st.columns(2)
    with clean_chart_l:
        st.caption("Cleaned Values Trend (After Cleaning)")
        st.line_chart(cleaned_df[chosen_num].dropna().reset_index(drop=True), width="stretch")
    with clean_chart_r:
        if chosen_cat:
            st.caption(f"Cleaned Sum of {chosen_num} by {chosen_cat} (After Cleaning)")
            clean_grouped = cleaned_df.groupby(chosen_cat, dropna=False)[chosen_num].sum()
            st.bar_chart(clean_grouped, width="stretch")

# --- STEP F: BEFORE VS AFTER COMPARISON ---
st.divider()
st.header("3. Before vs. After Comparison")

comparison_rows = [
    {"Metric": "Quality Score (%)", "Before": raw_summary["score"], "After": clean_summary["score"]},
    {"Metric": "Total Rows", "Before": raw_summary["rows"], "After": clean_summary["rows"]},
    {"Metric": "Missing Cells", "Before": raw_summary["missing_cells"], "After": clean_summary["missing_cells"]},
    {"Metric": "Duplicate Rows", "Before": raw_summary["duplicates"], "After": clean_summary["duplicates"]},
    {"Metric": "Negative Numbers", "Before": raw_summary["negatives"], "After": clean_summary["negatives"]},
]

if chosen_num:
    before_sum = round(float(active_df[chosen_num].sum()), 2)
    after_sum = round(float(cleaned_df[chosen_num].sum()), 2)
    before_mean = round(float(active_df[chosen_num].mean()), 2)
    after_mean = round(float(cleaned_df[chosen_num].mean()), 2)

    comparison_rows.extend([
        {"Metric": f"Total ({chosen_num})", "Before": before_sum, "After": after_sum},
        {"Metric": f"Average ({chosen_num})", "Before": before_mean, "After": after_mean},
    ])

    delta_chart = pd.DataFrame(
        {"Before": [before_sum, before_mean], "After": [after_sum, after_mean]},
        index=[f"Total {chosen_num}", f"Average {chosen_num}"],
    )
    st.bar_chart(delta_chart, width="stretch")

st.dataframe(pd.DataFrame(comparison_rows), width="stretch", hide_index=True)

st.download_button(
    label="Download Cleaned Data (CSV)",
    data=cleaned_df.to_csv(index=False).encode("utf-8"),
    file_name="cleaned_output.csv",
    mime="text/csv",
)

# Subtle credit watermark on screen
st.markdown(
    '<div class="watermark-fixed">developed by- MD AFROZ ANSARI</div>',
    unsafe_allow_html=True,
)
