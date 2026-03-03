"""Quick check AGE column"""
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
df = pd.read_excel(os.path.join(BASE_DIR, 'CbMergedHP.xlsx'))
df['AGE'] = pd.to_numeric(df['AGE'], errors='coerce')
print(f"AGE: {df['AGE'].notna().sum()} values, {df['AGE'].isna().sum()} missing")
print(f"Min: {df['AGE'].min()}, Max: {df['AGE'].max()}, Median: {df['AGE'].median()}")
print(f"\nAge distribution:")
print(df['AGE'].describe())
print(f"\nAll ages:")
print(df[['Patient Name', 'AGE', 'Hb']].to_string())
