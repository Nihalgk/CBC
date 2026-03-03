import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
df = pd.read_excel(os.path.join(BASE_DIR, 'CbMergedHP.xlsx'))
print("Shape:", df.shape)
print("\nColumns:", df.columns.tolist())
print("\nDtypes:")
print(df.dtypes)
print("\nFirst 10 rows:")
print(df.head(10).to_string())
print("\nLast 5 rows:")
print(df.tail(5).to_string())
print("\nBasic stats for numeric columns:")
for col in ['Hb', 'AO', 'A2', 'S-window']:
    if col in df.columns:
        print(f"  {col}: min={df[col].min()}, max={df[col].max()}, mean={df[col].mean():.2f}, nulls={df[col].isnull().sum()}")
