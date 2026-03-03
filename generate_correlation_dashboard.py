"""
IISc Project Dashboard — CBC × HPLC Correlation Visualisation
--------------------------------------------------------------
Generates a 3-panel figure from classification_results.xlsx + CbMergedHP.xlsx:
  1. Clinical Clusters  (Scatter: Hb vs S-window, coloured by HPLC Diagnosis)
  2. Hb by Genotype     (Box Plot)
  3. Screening Overview  (Hb Histogram)
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
RESULTS_PATH = os.path.join(BASE_DIR, 'classification_results.xlsx')
MERGED_PATH  = os.path.join(BASE_DIR, 'CbMergedHP.xlsx')
OUTPUT_PATH  = os.path.join(BASE_DIR, 'IISc_Project_Dashboard.png')

# ---------------------------------------------------------------------------
# Load & Merge (classification_results doesn't have S-window)
# ---------------------------------------------------------------------------
results = pd.read_excel(RESULTS_PATH)
merged  = pd.read_excel(MERGED_PATH)

# Clean numeric columns in merged data
for col in ['AO', 'A2', 'S-window', 'Hb', 'F']:
    if col in merged.columns:
        merged[col] = pd.to_numeric(merged[col], errors='coerce')

# Find the Patient id column in merged
pid_col = None
for c in ['Patient id', 'Patient Id', 'Patient ID']:
    if c in merged.columns:
        pid_col = c
        break

# Bring S-window into results
if pid_col and 'S-window' in merged.columns:
    sw_map = merged[[pid_col, 'S-window']].dropna()
    sw_map = sw_map.rename(columns={pid_col: 'Patient id'})
    results = results.merge(sw_map, on='Patient id', how='left')

print(f"Dashboard data: {len(results)} records")
print(f"S-window available: {results['S-window'].notna().sum()}")

# ---------------------------------------------------------------------------
# Colour Palette & Style
# ---------------------------------------------------------------------------
plt.style.use('seaborn-v0_8-whitegrid')

COLOURS = {
    'Disease (SS)':  '#E74C3C',   # Red
    'Sickle-Thal':   '#E67E22',   # Orange
    'Trait (AS)':    '#3498DB',   # Blue
    'Normal (AA)':   '#2ECC71',   # Green
    'Indeterminate': '#95A5A6',   # Grey
}

MARKERS = {
    'Disease (SS)':  'X',
    'Sickle-Thal':   'D',
    'Trait (AS)':    'o',
    'Normal (AA)':   's',
    'Indeterminate': '^',
}

# Order for box plot
DIAG_ORDER = ['Disease (SS)', 'Sickle-Thal', 'Trait (AS)', 'Normal (AA)', 'Indeterminate']
diag_in_data = [d for d in DIAG_ORDER if d in results['HPLC_Diagnosis'].values]

# ---------------------------------------------------------------------------
# Figure Setup  — 1 row × 3 panels
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(20, 7), dpi=150)
fig.suptitle('IISc Project — CBC × HPLC Correlation Dashboard',
             fontsize=18, fontweight='bold', y=1.02,
             color='#2C3E50')
fig.patch.set_facecolor('#FAFAFA')

# ═══════════════════════════════════════════════════════════════════════════
# Visual 1: Clinical Clusters — Scatter (Hb vs S-window)
# ═══════════════════════════════════════════════════════════════════════════
ax1 = axes[0]
ax1.set_facecolor('#F8F9FA')

for diag in diag_in_data:
    subset = results[results['HPLC_Diagnosis'] == diag]
    ax1.scatter(subset['Hb'], subset['S-window'],
                c=COLOURS.get(diag, '#999'),
                marker=MARKERS.get(diag, 'o'),
                s=90, alpha=0.8, edgecolors='white', linewidths=0.6,
                label=diag, zorder=3)

# Annotate the Disease case
disease = results[results['HPLC_Diagnosis'] == 'Disease (SS)']
for _, row in disease.iterrows():
    ax1.annotate(row['Patient Name'],
                 xy=(row['Hb'], row['S-window']),
                 xytext=(10, 10), textcoords='offset points',
                 fontsize=8, fontweight='bold', color='#E74C3C',
                 arrowprops=dict(arrowstyle='->', color='#E74C3C', lw=1.2))

# Reference zones (shaded)
ax1.axhspan(0, 5, alpha=0.06, color='#2ECC71', zorder=0)   # Normal zone
ax1.axhspan(5, 45, alpha=0.06, color='#3498DB', zorder=0)  # Trait zone
ax1.axhspan(45, ax1.get_ylim()[1] if ax1.get_ylim()[1] > 50 else 100,
            alpha=0.06, color='#E74C3C', zorder=0)          # Disease zone

ax1.set_xlabel('Hemoglobin (g/dL)', fontsize=11, fontweight='bold')
ax1.set_ylabel('S-window / HbS (%)', fontsize=11, fontweight='bold')
ax1.set_title('Clinical Clusters', fontsize=14, fontweight='bold', pad=12)
ax1.legend(loc='upper right', fontsize=8, framealpha=0.9, edgecolor='#CCC')
ax1.grid(True, alpha=0.3, linestyle='--')

# ═══════════════════════════════════════════════════════════════════════════
# Visual 2: Box Plot — Hb Distribution by Genotype
# ═══════════════════════════════════════════════════════════════════════════
ax2 = axes[1]
ax2.set_facecolor('#F8F9FA')

box_data = [results[results['HPLC_Diagnosis'] == d]['Hb'].dropna().values
            for d in diag_in_data]

bp = ax2.boxplot(box_data, labels=diag_in_data, patch_artist=True,
                 widths=0.5, notch=False,
                 medianprops=dict(color='#2C3E50', linewidth=2),
                 whiskerprops=dict(color='#7F8C8D', linewidth=1.2),
                 capprops=dict(color='#7F8C8D', linewidth=1.2),
                 flierprops=dict(marker='o', markerfacecolor='#E74C3C',
                                 markersize=5, alpha=0.7))

for patch, diag in zip(bp['boxes'], diag_in_data):
    colour = COLOURS.get(diag, '#999')
    patch.set_facecolor(colour)
    patch.set_alpha(0.55)
    patch.set_edgecolor('#2C3E50')
    patch.set_linewidth(1.2)

# Overlay individual points (jittered)
for i, diag in enumerate(diag_in_data):
    subset = results[results['HPLC_Diagnosis'] == diag]['Hb'].dropna()
    jitter = np.random.normal(0, 0.06, size=len(subset))
    ax2.scatter(np.full(len(subset), i + 1) + jitter, subset,
                c=COLOURS.get(diag, '#999'), s=25, alpha=0.6,
                edgecolors='white', linewidths=0.4, zorder=4)

# Add median labels
for i, d in enumerate(box_data):
    if len(d) > 0:
        med = np.median(d)
        ax2.text(i + 1, med + 0.3, f'{med:.1f}',
                 ha='center', fontsize=9, fontweight='bold', color='#2C3E50')

# Count labels at bottom
for i, diag in enumerate(diag_in_data):
    n = len(results[results['HPLC_Diagnosis'] == diag])
    ax2.text(i + 1, ax2.get_ylim()[0] if ax2.get_ylim()[0] > 0 else 5.5,
             f'n={n}', ha='center', fontsize=9, color='#7F8C8D', style='italic')

ax2.set_xlabel('HPLC Diagnosis', fontsize=11, fontweight='bold')
ax2.set_ylabel('Hemoglobin (g/dL)', fontsize=11, fontweight='bold')
ax2.set_title('Hb Distribution by Genotype', fontsize=14, fontweight='bold', pad=12)
ax2.tick_params(axis='x', rotation=15)
ax2.grid(True, axis='y', alpha=0.3, linestyle='--')

# ═══════════════════════════════════════════════════════════════════════════
# Visual 3: Histogram — Hb Screening Overview
# ═══════════════════════════════════════════════════════════════════════════
ax3 = axes[2]
ax3.set_facecolor('#F8F9FA')

# Stacked histogram by HPLC diagnosis
hb_by_diag = [results[results['HPLC_Diagnosis'] == d]['Hb'].dropna().values
              for d in diag_in_data]
colours = [COLOURS.get(d, '#999') for d in diag_in_data]

bins = np.arange(6, 23, 1)
ax3.hist(hb_by_diag, bins=bins, stacked=True, color=colours,
         edgecolor='white', linewidth=0.8, alpha=0.8, label=diag_in_data)

# WHO Severity lines
severity_lines = [
    (8.0,  'Severe\n< 8.0',   '#E74C3C'),
    (11.0, 'Moderate\n8–10.9', '#E67E22'),
    (12.0, 'Mild\n11–11.9',   '#F1C40F'),
]
for val, label, colour in severity_lines:
    ax3.axvline(val, color=colour, linewidth=1.5, linestyle='--', alpha=0.7)
    ax3.text(val - 0.2, ax3.get_ylim()[1] * 0.85 if ax3.get_ylim()[1] > 0 else 8,
             label, fontsize=7, color=colour, ha='right', fontweight='bold',
             rotation=0, va='top')

ax3.set_xlabel('Hemoglobin (g/dL)', fontsize=11, fontweight='bold')
ax3.set_ylabel('Patient Count', fontsize=11, fontweight='bold')
ax3.set_title('Screening Overview', fontsize=14, fontweight='bold', pad=12)
ax3.legend(loc='upper right', fontsize=8, framealpha=0.9, edgecolor='#CCC')
ax3.grid(True, axis='y', alpha=0.3, linestyle='--')

# ═══════════════════════════════════════════════════════════════════════════
# Final Adjustments & Save
# ═══════════════════════════════════════════════════════════════════════════
plt.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(OUTPUT_PATH, dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
print(f"\n✅ Dashboard saved → {OUTPUT_PATH}")
plt.close()
