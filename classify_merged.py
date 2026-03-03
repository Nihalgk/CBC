"""
CBC + HPLC Dual Classification Script  (v2 — Relaxed HPLC Logic)
-----------------------------------------------------------------
Classifies 77 patient records from CbMergedHP.xlsx in two steps:

Step 1 — HPLC Diagnosis (RELAXED priority logic):
  1. Disease (SS) : S-window > 45
  2. Sickle-Thal  : S-window > 0 AND A2 > 3.5
  3. Trait (AS)   : S-window 5–45  OR  AO 40–70
  4. Normal (AA)  : S-window < 5   OR  AO > 70
  5. Indeterminate: only if none of the above apply

Step 2 — CBC Hb Severity:
  Severe   : Hb < 8.0
  Moderate : 8.0 <= Hb <= 10.9
  Mild     : 11.0 <= Hb <= 11.9
  Normal   : Hb > 13.0
  12.0–13.0: gender-dependent (Female → Normal, Male → Mild)
"""

import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Load Data
# ---------------------------------------------------------------------------
DATA_PATH = os.path.join(BASE_DIR, 'CbMergedHP.xlsx')
OUTPUT_PATH = os.path.join(BASE_DIR, 'classification_results.xlsx')

df = pd.read_excel(DATA_PATH)

# Display raw column names to catch whitespace / casing issues
print("Raw columns:", df.columns.tolist())
print(f"Records loaded: {len(df)}")

# --- Clean numeric columns (some may contain text like '*' or blanks) -------
for col in ['AO', 'A2', 'S-window', 'Hb', 'F']:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

# Drop rows where ALL HPLC cols are NaN (likely empty/header rows)
hplc_cols = [c for c in ['AO', 'A2', 'S-window'] if c in df.columns]
before = len(df)
df.dropna(subset=hplc_cols, how='all', inplace=True)
df.reset_index(drop=True, inplace=True)
if len(df) < before:
    print(f"  ⚠ Dropped {before - len(df)} rows with missing HPLC data")
print(f"  Records for classification: {len(df)}\n")

# ---------------------------------------------------------------------------
# Step 1  —  HPLC Classification (Relaxed Priority Logic)
# ---------------------------------------------------------------------------
def classify_hplc(row):
    """Classify HPLC ground truth using RELAXED priority rules."""
    s  = row['S-window']
    ao = row['AO']
    a2 = row['A2']

    s_ok  = not pd.isna(s)
    ao_ok = not pd.isna(ao)
    a2_ok = not pd.isna(a2)

    # If ALL values are NaN, we truly cannot classify
    if not s_ok and not ao_ok and not a2_ok:
        return 'Indeterminate'

    # 1. Disease (SS) — S-window > 45
    if s_ok and s > 45:
        return 'Disease (SS)'

    # 2. Sickle-Thal — S-window > 0 AND A2 > 3.5
    if s_ok and a2_ok and s > 0 and a2 > 3.5:
        return 'Sickle-Thal'

    # 3. Trait (AS) — S-window 5–45 OR AO 40–70
    if (s_ok and 5 <= s <= 45) or (ao_ok and 40 <= ao <= 70):
        return 'Trait (AS)'

    # 4. Normal (AA) — S-window < 5 OR AO > 70
    if (s_ok and s < 5) or (ao_ok and ao > 70):
        return 'Normal (AA)'

    # 5. Fallback
    return 'Indeterminate'


df['HPLC_Diagnosis'] = df.apply(classify_hplc, axis=1)


# ---------------------------------------------------------------------------
# Step 2  —  CBC Hemoglobin Severity
# ---------------------------------------------------------------------------
# Gender name lists (reused from earlier classify_cbc.py)
FEMALE_NAMES = {
    'BHAVANI', 'CHIKKAMMA', 'DEEPA', 'SARASWATHI', 'LAKSHMI', 'KAVYA',
    'PRIYA', 'PRAVATHI', 'RECHAL', 'SAVITHA', 'SUSHEELA', 'VEDA',
    'KRUPA', 'ROJA', 'SINCHANA', 'BHAGYA', 'INDRANI', 'MANGALAMMA',
    'PRATHIKSHA', 'KAVITHA', 'ANITHA', 'APOORVA', 'ANU',
    'NANDINI', 'SPANDANA', 'SUNITHA', 'SOWJANA',
    'ALISHA', 'AMRUTHA', 'ANJALI', 'ANKITHA', 'MARRY', 'MONIKA',
    'NIKVEDITHA', 'POORNIMA', 'SANJANA', 'AMULYA',
    'SANAVI', 'KAVYA 31',
}

MALE_NAMES = {
    'MAHESH', 'KALLERAIAH', 'MAHADEVA', 'MURTHY', 'SARU',
    'ADARSH', 'BHUVAN', 'NAGARAJU', 'AJITH', 'KRISHNA',
    'HARSHITH', 'BYRAVA', 'BASAVARAJU', 'VINOD KUMAR', 'VINUTH',
    'YASHWANTH', 'KARTHIK', 'PRAITHAM', 'SHEKARNAYAKA',
    'ABHILASH', 'CHANDU', 'ADHITHYA', 'CHNADU',
    'MANVITH', 'NANJUNDA', 'PUNITH', 'RATHISH',
    'SHARATH', 'SHASHIDHAR', 'SIDDARTH', 'TAKSHIL', 'ABHIJITH',
    'POOJITH', 'INDRA',
}


def infer_gender(name):
    """Return 'female', 'male', or 'ambiguous'."""
    name_upper = str(name).strip().upper()
    if name_upper in FEMALE_NAMES:
        return 'female'
    elif name_upper in MALE_NAMES:
        return 'male'
    return 'ambiguous'


def classify_cbc(row):
    """Classify CBC Hemoglobin severity per WHO thresholds."""
    hb   = row['Hb']
    name = row['Patient Name']

    if pd.isna(hb):
        return 'Unclassified'

    if hb < 8.0:
        return 'Severe'
    elif 8.0 <= hb <= 10.9:
        return 'Moderate'
    elif 11.0 <= hb <= 11.9:
        return 'Mild'
    elif 12.0 <= hb <= 13.0:
        gender = infer_gender(name)
        if gender == 'female':
            return 'Normal'
        elif gender == 'male':
            return 'Mild'
        else:
            return 'Check Gender (12-13 range)'
    elif hb > 13.0:
        return 'Normal'
    return 'Unclassified'


df['CBC_Class'] = df.apply(classify_cbc, axis=1)


# ---------------------------------------------------------------------------
# Build Output Table
# ---------------------------------------------------------------------------
output_cols = ['Patient id', 'Patient Name', 'Hb', 'CBC_Class', 'HPLC_Diagnosis']

# Check if 'Patient id' column exists; try variations
pid_col = None
for candidate in ['Patient id', 'Patient Id', 'Patient ID', 'patient id']:
    if candidate in df.columns:
        pid_col = candidate
        break

if pid_col is None:
    # Fallback: use first column that is NOT Injection_ID
    non_inj = [c for c in df.columns if 'injection' not in c.lower() and 'id' in c.lower()]
    if non_inj:
        pid_col = non_inj[0]
    else:
        pid_col = df.columns[0]
    print(f"⚠ 'Patient id' column not found. Using '{pid_col}' instead.\n")

# Normalize column name to 'Patient id' for output
if pid_col != 'Patient id':
    df.rename(columns={pid_col: 'Patient id'}, inplace=True)

result = df[output_cols].copy()


# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------
print("=" * 100)
print("  DUAL CLASSIFICATION REPORT  —  HPLC Diagnosis + CBC Hb Severity")
print("=" * 100)
print(result.to_string(index=False))
print("=" * 100)

# --- HPLC Summary ---
print("\n-- HPLC Diagnosis Summary --")
hplc_summary = result['HPLC_Diagnosis'].value_counts()
for cls, count in hplc_summary.items():
    print(f"  {cls:25s} : {count}")

# --- CBC Summary ---
print("\n-- CBC Classification Summary --")
cbc_summary = result['CBC_Class'].value_counts()
for cls, count in cbc_summary.items():
    print(f"  {cls:25s} : {count}")

# --- Cross-Tabulation ---
print("\n-- Cross-Tab: HPLC Diagnosis × CBC Severity --")
cross = pd.crosstab(result['HPLC_Diagnosis'], result['CBC_Class'], margins=True)
print(cross.to_string())

print(f"\nTotal records: {len(result)}")

# --- Flag gender-ambiguous records ---
ambiguous = result[result['CBC_Class'].str.contains('Check Gender', na=False)]
if not ambiguous.empty:
    print("\n⚠ Records needing gender confirmation:")
    print(ambiguous.to_string(index=False))

# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------
result.to_excel(OUTPUT_PATH, index=False, sheet_name='Classification Results')
print(f"\n✅ Results saved to: {OUTPUT_PATH}")
