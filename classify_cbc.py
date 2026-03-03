"""
CBC Classification Script
Classifies 82 patient records based on Hemoglobin (Hb) levels
using WHO-approved thresholds for the Trueheme/SickleCert D10 kit.

Classification Logic:
  Hb < 8.0          -> Severe Anemia
  8.0 <= Hb <= 10.9  -> Moderate Anemia
  11.0 <= Hb <= 11.9  -> Mild Anemia
  12.0 <= Hb <= 13.0  -> Gender-dependent:
      Female name -> Normal
      Male name   -> Mild Anemia
      Ambiguous   -> Manual Review Required (Gender Ambiguous)
  Hb > 13.0          -> Normal
"""

import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# -- Load Data ----------------------------------------------------------------
df = pd.read_excel(os.path.join(BASE_DIR, 'cbc.xlsx'))

# Keep only relevant columns
df = df[['Injection_ID', 'Patient Name', 'Hb']].copy()
df.rename(columns={'Injection_ID': 'Patient ID'}, inplace=True)

# -- Gender Inference from Indian Names ----------------------------------------
# Curated lists based on the actual names in the dataset.
# Conservative approach: only classify names with strong gender association.

FEMALE_NAMES = {
    'BHAVANI', 'CHIKKAMMA', 'DEEPA', 'SARASWATHI', 'LAKSHMI', 'KAVYA',
    'PRIYA', 'PRAVATHI', 'RECHAL', 'SAVITHA', 'SUSHEELA', 'VEDA',
    'KRUPA', 'ROJA', 'SINCHANA', 'BHAGYA', 'INDRANI', 'MANGALAMMA',
    'PRATHIKSHA', 'KAVITHA', 'ANITHA', 'APOORVA', 'ANU',
    'NANDINI', 'SPANDANA', 'SUNITHA', 'SOWJANA',
    'ALISHA', 'AMRUTHA', 'ANJALI', 'ANKITHA', 'MARRY', 'MONIKA',
    'NIKVEDITHA', 'POORNIMA', 'SANJANA', 'AMULYA',
    'SANAVI',      # Distinctly female name
    'KAVYA 31',    # Kavya is a distinctly female name (appended ID)
}

MALE_NAMES = {
    'MAHESH', 'KALLERAIAH', 'MAHADEVA', 'MURTHY', 'SARU',
    'ADARSH', 'BHUVAN', 'NAGARAJU', 'AJITH', 'KRISHNA',
    'HARSHITH', 'BYRAVA', 'BASAVARAJU', 'VINOD KUMAR', 'VINUTH',
    'YASHWANTH', 'KARTHIK', 'PRAITHAM', 'SHEKARNAYAKA',
    'ABHILASH', 'CHANDU', 'ADHITHYA', 'CHNADU',
    'MANVITH', 'NANJUNDA', 'PUNITH', 'RATHISH',
    'SHARATH', 'SHASHIDHAR', 'SIDDARTH', 'TAKSHIL', 'ABHIJITH',
    'POOJITH',     # Distinctly male in South Indian naming
    'INDRA',       # Confirmed male by user
}

# Note: AKSHMI, VNAY were fixed by user in the source Excel.
# INDRA confirmed as male by user and added to MALE_NAMES.


def infer_gender(name):
    """Return 'female', 'male', or 'ambiguous' based on name."""
    name_upper = name.strip().upper()
    if name_upper in FEMALE_NAMES:
        return 'female'
    elif name_upper in MALE_NAMES:
        return 'male'
    else:
        return 'ambiguous'


# -- Classification Logic ------------------------------------------------------
def classify_hb(row):
    """Classify based on Hb value and gender inference per WHO thresholds."""
    hb = row['Hb']
    name = row['Patient Name']

    if hb < 8.0:
        return 'Severe Anemia'
    elif 8.0 <= hb <= 10.9:
        return 'Moderate Anemia'
    elif 11.0 <= hb <= 11.9:
        return 'Mild Anemia'
    elif 12.0 <= hb <= 13.0:
        gender = infer_gender(name)
        if gender == 'female':
            return 'Normal'
        elif gender == 'male':
            return 'Mild Anemia'
        else:
            return 'Manual Review Required (Gender Ambiguous)'
    elif hb > 13.0:
        return 'Normal'
    else:
        return 'Unclassified'


# -- Apply Classification ------------------------------------------------------
df['Classification'] = df.apply(classify_hb, axis=1)

# Rename for output clarity
df.rename(columns={'Hb': 'Hb Value'}, inplace=True)

# -- Display Results -----------------------------------------------------------
print("=" * 90)
print("CBC CLASSIFICATION REPORT -- WHO Hb Thresholds (Trueheme/SickleCert D10)")
print("=" * 90)
print(df.to_string(index=False))
print("=" * 90)

# -- Summary Statistics --------------------------------------------------------
print("\n-- Classification Summary --")
summary = df['Classification'].value_counts()
for cls, count in summary.items():
    print(f"  {cls:50s} : {count}")
print(f"  {'TOTAL':50s} : {len(df)}")

# -- Flag Manual Review Cases --------------------------------------------------
manual_review = df[df['Classification'].str.contains('Manual Review')]
if not manual_review.empty:
    print("\n-- Records Requiring Manual Review --")
    print(manual_review.to_string(index=False))
else:
    print("\nNo records require manual gender review.")

# -- Save to Excel -------------------------------------------------------------
output_path = os.path.join(BASE_DIR, 'cbc_classification_results.xlsx')
df.to_excel(output_path, index=False, sheet_name='Classification Results')
print(f"\nResults saved to: {output_path}")
