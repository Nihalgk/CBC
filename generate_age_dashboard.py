"""
Generate Age-Based Analysis Dashboard
---------------------------------------
Reads classification_results.xlsx + CbMergedHP.xlsx (for AGE column),
and generates age_dashboard.html with:
  - Age group distribution bar chart
  - Scatter plot: Age vs Hb coloured by HPLC diagnosis
  - Box plot: Hb by age group
  - Cross-tab tables: Age group × Severity, Age group × HPLC
  - WHO age-specific threshold comparison
"""

import pandas as pd
import numpy as np
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
RESULTS_PATH = os.path.join(BASE_DIR, 'classification_results.xlsx')
MERGED_PATH  = os.path.join(BASE_DIR, 'CbMergedHP.xlsx')
OUTPUT_PATH  = os.path.join(BASE_DIR, 'age_dashboard.html')

# ---------------------------------------------------------------------------
# Load & Merge Age Data
# ---------------------------------------------------------------------------
results = pd.read_excel(RESULTS_PATH)
merged  = pd.read_excel(MERGED_PATH)

# Get AGE from merged file (match on Patient Name since that's common)
merged['AGE'] = pd.to_numeric(merged['AGE'], errors='coerce')
age_map = merged.dropna(subset=['AGE']).drop_duplicates(subset=['Patient Name'])
age_map = age_map.set_index('Patient Name')['AGE'].to_dict()

results['Age'] = results['Patient Name'].map(age_map)
print(f"Loaded {len(results)} records, {results['Age'].notna().sum()} with age data")

# Filter to those with age
df = results[results['Age'].notna()].copy()
n_total = len(df)
n_missing = len(results) - n_total
print(f"Using {n_total} patients ({n_missing} missing age)")

# ---------------------------------------------------------------------------
# Gender inference (for age-adjusted thresholds)
# ---------------------------------------------------------------------------
FEMALE_NAMES = {
    'BHAVANI', 'CHIKKAMMA', 'DEEPA', 'SARASWATHI', 'LAKSHMI', 'KAVYA',
    'PRIYA', 'PRAVATHI', 'RECHAL', 'SAVITHA', 'SUSHEELA', 'VEDA',
    'KRUPA', 'ROJA', 'SINCHANA', 'BHAGYA', 'INDRANI', 'MANGALAMMA',
    'PRATHIKSHA', 'KAVITHA', 'ANITHA', 'APOORVA', 'ANU',
    'NANDINI', 'SPANDANA', 'SUNITHA', 'SOWJANA',
    'ALISHA', 'AMRUTHA', 'ANJALI', 'ANKITHA', 'MARRY', 'MONIKA',
    'NIKVEDITHA', 'POORNIMA', 'SANJANA', 'AMULYA', 'SANAVI', 'KAVYA 31',
    'AKSHMI',
}

def infer_gender(name):
    return 'Female' if name.strip().upper() in FEMALE_NAMES else 'Male'

df['Gender'] = df['Patient Name'].apply(infer_gender)

# ---------------------------------------------------------------------------
# WHO Age Groups & Thresholds
# ---------------------------------------------------------------------------
def assign_age_group(age):
    if age < 5:    return 'Child (< 5y)'
    elif age < 12: return 'Child (5–11y)'
    elif age < 18: return 'Adolescent (12–17y)'
    else:          return 'Adult (18+)'

def who_age_threshold(age, gender):
    """WHO anemia threshold by age and gender."""
    if age < 5:    return 11.0
    elif age < 12: return 11.5
    elif age < 15: return 12.0
    elif gender == 'Female': return 12.0
    else: return 13.0

def classify_who_age(row):
    """Classify anemia using age-appropriate WHO thresholds."""
    hb = row['Hb']
    threshold = row['WHO_Threshold']
    if pd.isna(hb): return 'Unknown'
    if hb < 8.0: return 'Severe'
    elif hb < threshold - 3.0: return 'Moderate'
    elif hb < threshold: return 'Anemic'
    else: return 'Normal'

df['Age_Group'] = df['Age'].apply(assign_age_group)
df['WHO_Threshold'] = df.apply(lambda r: who_age_threshold(r['Age'], r['Gender']), axis=1)
df['Age_CBC_Class'] = df.apply(classify_who_age, axis=1)

AGE_GROUP_ORDER = ['Child (< 5y)', 'Child (5–11y)', 'Adolescent (12–17y)', 'Adult (18+)']
AGE_GROUP_COLORS = ['#3498DB', '#2ECC71', '#F39C12', '#E74C3C']

# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------
# Age group counts
group_counts = {g: len(df[df['Age_Group'] == g]) for g in AGE_GROUP_ORDER}

# Age group × HPLC
hplc_order = ['Trait (AS)', 'Normal (AA)', 'Disease (SS)', 'Sickle-Thal', 'Indeterminate']
hplc_present = [h for h in hplc_order if h in df['HPLC_Diagnosis'].values]

# Age group × Severity (using original CBC_Class)
sev_order = ['Severe', 'Moderate', 'Mild', 'Normal']

# Scatter data (Age vs Hb)
scatter_data = []
for _, r in df.iterrows():
    scatter_data.append({
        'x': float(r['Age']),
        'y': float(r['Hb']),
        'name': r['Patient Name'],
        'hplc': r['HPLC_Diagnosis'],
        'cbc': r['CBC_Class'],
    })

# Box plot stats per age group
def box_stats(vals):
    if len(vals) == 0:
        return {'min':0,'q1':0,'median':0,'q3':0,'max':0,'mean':0,'n':0}
    a = np.array(vals)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    iqr = q3 - q1
    lo = float(max(a.min(), q1 - 1.5 * iqr))
    hi = float(min(a.max(), q3 + 1.5 * iqr))
    return {'min':round(lo,1),'q1':round(q1,1),'median':round(med,1),
            'q3':round(q3,1),'max':round(hi,1),'mean':round(float(a.mean()),1),'n':len(a)}

group_box = {g: box_stats(df[df['Age_Group'] == g]['Hb'].dropna().tolist()) for g in AGE_GROUP_ORDER}

# Patient lists by age group
def build_list(subset):
    pts = []
    for _, r in subset.sort_values('Hb').iterrows():
        pts.append({
            'id': str(int(r['Patient id'])) if pd.notna(r['Patient id']) else '—',
            'name': str(r['Patient Name']),
            'age': int(r['Age']),
            'hb': round(float(r['Hb']), 1),
            'cbc': str(r['CBC_Class']),
            'hplc': str(r['HPLC_Diagnosis']),
        })
    return pts

group_patients = {g: build_list(df[df['Age_Group'] == g]) for g in AGE_GROUP_ORDER}

# Reclassification comparison
adult_anemic = len(df[df['CBC_Class'] != 'Normal'])
age_anemic = len(df[df['Age_CBC_Class'] != 'Normal'])
reclassified = len(df[(df['CBC_Class'] != 'Normal') & (df['Age_CBC_Class'] == 'Normal')])
new_anemic = len(df[(df['CBC_Class'] == 'Normal') & (df['Age_CBC_Class'] != 'Normal')])

print(f"\nAge groups: {group_counts}")
print(f"Original (adult thresholds): {adult_anemic} anemic")
print(f"Age-adjusted: {age_anemic} anemic")
print(f"Reclassified to Normal: {reclassified}")
print(f"New anemic with age thresholds: {new_anemic}")

# ---------------------------------------------------------------------------
# HPLC / CBC Colors
# ---------------------------------------------------------------------------
HPLC_STYLE = {
    'Disease (SS)': '#8B0000', 'Sickle-Thal': '#8B4513',
    'Trait (AS)': '#1B4F72', 'Normal (AA)': '#145A32', 'Indeterminate': '#555',
}
CBC_STYLE = {
    'Severe': '#990000', 'Moderate': '#CC7722', 'Mild': '#C5B358', 'Normal': '#228B22',
}
HPLC_SCATTER_COLORS = {
    'Disease (SS)': '#E74C3C', 'Sickle-Thal': '#E67E22',
    'Trait (AS)': '#3498DB', 'Normal (AA)': '#2ECC71', 'Indeterminate': '#95A5A6',
}

# ---------------------------------------------------------------------------
# Chart JSON
# ---------------------------------------------------------------------------
chart_json = json.dumps({
    'groups': AGE_GROUP_ORDER,
    'group_counts': [group_counts[g] for g in AGE_GROUP_ORDER],
    'group_colors': AGE_GROUP_COLORS,
    'scatter': scatter_data,
    'hplc_colors': HPLC_SCATTER_COLORS,
    'box': {g: group_box[g] for g in AGE_GROUP_ORDER},
})

# ---------------------------------------------------------------------------
# HTML Generation
# ---------------------------------------------------------------------------
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Age-Based Anemia Analysis — IISc Project</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}

body {{
    font-family: Georgia, 'Times New Roman', serif;
    background: #FFFFFF;
    color: #000;
    line-height: 1.55;
    max-width: 960px;
    margin: 0 auto;
    padding: 45px 35px;
}}

.title {{ text-align:center; margin-bottom:26px; padding-bottom:14px; border-bottom:1.5px solid #000; }}
.title h1 {{ font-size:1.45em; font-weight:700; line-height:1.35; margin-bottom:5px; }}
.title .meta {{ font-size:0.82em; color:#555; font-style:italic; }}

.kpi-strip {{
    display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:28px;
}}
@media (max-width:650px) {{ .kpi-strip {{ grid-template-columns:repeat(2,1fr); }} }}
.kpi {{ border:1px solid #CCC; padding:16px; text-align:center; }}
.kpi .num {{ font-size:1.8em; font-weight:700; line-height:1.1; }}
.kpi .lab {{
    font-size:0.75em; color:#555; margin-top:4px;
    font-family:Arial,sans-serif; text-transform:uppercase; letter-spacing:0.5px;
}}

.section {{
    font-size:1.05em; font-weight:700; margin:28px 0 12px;
    padding-bottom:4px; border-bottom:1px solid #999;
}}

.charts-row {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; margin-bottom:10px; }}
@media (max-width:700px) {{ .charts-row {{ grid-template-columns:1fr; }} }}
.chart-box {{ border:1px solid #CCC; padding:18px; }}
.chart-box h3 {{
    font-family:Arial,sans-serif; font-size:0.8em; font-weight:600;
    text-transform:uppercase; letter-spacing:0.8px; color:#444; text-align:center; margin-bottom:12px;
}}
.chart-full {{ border:1px solid #CCC; padding:18px; margin-bottom:10px; }}
.chart-full h3 {{
    font-family:Arial,sans-serif; font-size:0.8em; font-weight:600;
    text-transform:uppercase; letter-spacing:0.8px; color:#444; text-align:center; margin-bottom:12px;
}}

.fig-legend {{ font-size:0.8em; color:#444; font-style:italic; margin:8px 0 24px; line-height:1.5; }}

.finding {{ border:1px solid #CCC; padding:16px 20px; margin:16px 0; background:#FAFAF8; font-size:0.92em; line-height:1.7; }}

.xtab {{ width:100%; border-collapse:collapse; font-size:0.88em; font-family:Arial,sans-serif; margin-bottom:6px; }}
.xtab th {{ background:#000; color:#FFF; padding:10px 12px; text-align:center; font-size:0.8em; text-transform:uppercase; letter-spacing:0.5px; }}
.xtab th:first-child {{ text-align:left; }}
.xtab td {{ padding:9px 12px; border-bottom:1px solid #DDD; text-align:center; }}
.xtab td:first-child {{ text-align:left; font-weight:600; }}
.xtab tr:last-child td {{ border-bottom:2px solid #000; font-weight:700; }}
.xtab .highlight {{ background:#FFFDE7; font-weight:700; }}

.toggle-btn {{
    display:inline-block; cursor:pointer; padding:8px 16px; border:1px solid #AAA;
    background:#F8F8F5; font-family:Arial,sans-serif; font-size:0.8em; font-weight:600;
    margin:8px 6px 8px 0; transition:background 0.15s;
}}
.toggle-btn:hover {{ background:#EEEEE8; }}
.toggle-btn.active {{ background:#E8E7DE; border-color:#666; }}

.patient-panel {{ max-height:0; overflow:hidden; transition:max-height 0.4s ease-in-out; }}
.patient-panel.open {{ max-height:5000px; }}

.pt-tbl {{ width:100%; border-collapse:collapse; font-size:0.84em; font-family:Arial,sans-serif; }}
.pt-tbl th {{
    background:#E8E7E0; padding:9px 12px; text-align:left; font-size:0.78em;
    text-transform:uppercase; letter-spacing:0.5px; color:#444; border-bottom:1.5px solid #AAA;
}}
.pt-tbl td {{ padding:7px 12px; border-bottom:1px solid #E8E6DE; }}
.pt-tbl tr:hover {{ background:#F8F8F5; }}
.hb {{ font-weight:700; }}
.idx {{ color:#999; font-size:0.82em; }}
.tag {{
    display:inline-block; padding:2px 8px; border:1px solid;
    font-size:0.82em; font-weight:600; background:transparent;
}}
.footnote {{ font-size:0.78em; color:#666; font-style:italic; margin-top:6px; line-height:1.45; }}
.footer {{ text-align:center; margin-top:36px; padding-top:12px; border-top:1px solid #CCC; font-size:0.75em; color:#999; }}
</style>
</head>
<body>

<div class="title">
    <h1>Age-Based Analysis of Anemia Severity<br>in Sickle Cell Screening Cohort</h1>
    <div class="meta">IISc Sickle Cell Diagnostic &amp; Research Project &bull; n = {n_total} patients with age data ({n_missing} missing) &bull; February 2026</div>
</div>

<!-- KPI Strip -->
<div class="kpi-strip">
    <div class="kpi">
        <div class="num" style="color:#3498DB">{group_counts.get('Child (< 5y)', 0) + group_counts.get('Child (5–11y)', 0)}</div>
        <div class="lab">Children (< 12y)</div>
    </div>
    <div class="kpi">
        <div class="num" style="color:#F39C12">{group_counts.get('Adolescent (12–17y)', 0)}</div>
        <div class="lab">Adolescents (12–17y)</div>
    </div>
    <div class="kpi">
        <div class="num" style="color:#E74C3C">{group_counts.get('Adult (18+)', 0)}</div>
        <div class="lab">Adults (18+)</div>
    </div>
    <div class="kpi">
        <div class="num">{int(df['Age'].median())}</div>
        <div class="lab">Median Age (yrs)</div>
    </div>
</div>

<!-- Figure 1 -->
<div class="section">Figure 1 — Cohort Age Distribution &amp; Hb by Age Group</div>

<div class="charts-row">
    <div class="chart-box">
        <h3>A. Age Group Distribution</h3>
        <canvas id="ageBarChart" height="260"></canvas>
    </div>
    <div class="chart-box">
        <h3>B. Hb by Age Group (Box Plot)</h3>
        <canvas id="boxChart" height="260"></canvas>
    </div>
</div>

<!-- Figure 2: Scatter -->
<div class="chart-full">
    <h3>C. Age vs Hemoglobin — Coloured by HPLC Diagnosis</h3>
    <canvas id="scatterChart" height="220"></canvas>
</div>

<div class="fig-legend">
    <strong>Figure 1.</strong> (A) Distribution of patients across WHO age groups.
    (B) Box plot of hemoglobin by age group — median (line), IQR (box), whiskers (1.5×IQR).
    (C) Scatter plot showing each patient's age vs Hb, coloured by HPLC genotype.
    Dashed horizontal lines indicate WHO age-specific anemia thresholds.
</div>

<!-- Key Finding -->
<div class="finding">
    <strong>Key Finding — Age-Adjusted Reclassification:</strong>
    Using adult-only thresholds, <strong>{adult_anemic}</strong> of {n_total} patients were classified as anemic.
    After applying WHO age-specific thresholds (lower for children),
    <strong>{reclassified}</strong> patient(s) previously flagged as anemic are actually <em>normal for their age</em>.
    Conversely, <strong>{new_anemic}</strong> patient(s) newly classified as anemic under age-adjusted rules.
    This highlights the importance of using age-appropriate thresholds in paediatric cohorts.
</div>

<!-- Table 1: Age Group × Severity -->
<div class="section">Table 1 — Age Group × Anemia Severity</div>

<table class="xtab">
    <thead>
        <tr>
            <th>Age Group</th>
"""

for s in sev_order:
    html += f'            <th>{s}</th>\n'
html += '            <th>Total</th>\n        </tr>\n    </thead>\n    <tbody>\n'

for g in AGE_GROUP_ORDER:
    sub = df[df['Age_Group'] == g]
    if len(sub) == 0:
        continue
    html += f'        <tr>\n            <td>{g}</td>\n'
    row_total = 0
    for s in sev_order:
        c = len(sub[sub['CBC_Class'] == s])
        row_total += c
        html += f'            <td>{c}</td>\n'
    html += f'            <td>{row_total}</td>\n        </tr>\n'

# Totals row
html += '        <tr>\n            <td>Total</td>\n'
for s in sev_order:
    html += f'            <td>{len(df[df["CBC_Class"] == s])}</td>\n'
html += f'            <td>{n_total}</td>\n        </tr>\n    </tbody>\n</table>\n'

# Table 2: Age Group × HPLC
html += """
<div class="section">Table 2 — Age Group × HPLC Diagnosis</div>

<table class="xtab">
    <thead>
        <tr>
            <th>Age Group</th>
"""

for h in hplc_present:
    html += f'            <th>{h}</th>\n'
html += '            <th>Total</th>\n        </tr>\n    </thead>\n    <tbody>\n'

for g in AGE_GROUP_ORDER:
    sub = df[df['Age_Group'] == g]
    if len(sub) == 0:
        continue
    is_key = any(len(sub[sub['HPLC_Diagnosis'] == h]) > 0 for h in ['Disease (SS)', 'Sickle-Thal'])
    hl = ' class="highlight"' if is_key else ''
    html += f'        <tr{hl}>\n            <td>{g}</td>\n'
    row_total = 0
    for h in hplc_present:
        c = len(sub[sub['HPLC_Diagnosis'] == h])
        row_total += c
        html += f'            <td>{c}</td>\n'
    html += f'            <td>{row_total}</td>\n        </tr>\n'

html += '        <tr>\n            <td>Total</td>\n'
for h in hplc_present:
    html += f'            <td>{len(df[df["HPLC_Diagnosis"] == h])}</td>\n'
html += f'            <td>{n_total}</td>\n        </tr>\n    </tbody>\n</table>\n'

# WHO Thresholds Table
html += """
<div class="section">Table 3 — WHO Age-Specific Anemia Thresholds</div>

<table class="xtab">
    <thead>
        <tr>
            <th>Age Group</th>
            <th>Anemia Threshold (Hb g/dL)</th>
            <th>Patients in Group</th>
            <th>Median Hb</th>
        </tr>
    </thead>
    <tbody>
"""

who_thresholds = [
    ('Child (< 5y)', '< 11.0', group_counts.get('Child (< 5y)', 0)),
    ('Child (5–11y)', '< 11.5', group_counts.get('Child (5–11y)', 0)),
    ('Adolescent (12–17y)', '< 12.0', group_counts.get('Adolescent (12–17y)', 0)),
    ('Adult Female (18+)', '< 12.0', len(df[(df['Age'] >= 18) & (df['Gender'] == 'Female')])),
    ('Adult Male (18+)', '< 13.0', len(df[(df['Age'] >= 18) & (df['Gender'] == 'Male')])),
]

for label, thresh, count in who_thresholds:
    if 'Female' in label:
        med = df[(df['Age'] >= 18) & (df['Gender'] == 'Female')]['Hb'].median()
    elif 'Male' in label:
        med = df[(df['Age'] >= 18) & (df['Gender'] == 'Male')]['Hb'].median()
    else:
        grp = label
        med = df[df['Age_Group'] == grp]['Hb'].median() if count > 0 else 0
    med = round(med, 1) if pd.notna(med) else '—'
    html += f"""
        <tr>
            <td>{label}</td>
            <td>{thresh}</td>
            <td>{count}</td>
            <td>{med}</td>
        </tr>"""

html += """
    </tbody>
</table>
<div class="footnote">Source: WHO. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. 2011.</div>
"""

# Patient Lists
html += """
<div class="section">Appendix — Patient Lists by Age Group</div>
<div>
"""

for i, g in enumerate(AGE_GROUP_ORDER):
    pts = group_patients.get(g, [])
    if not pts:
        continue
    safe_id = g.replace(' ', '_').replace('(', '').replace(')', '').replace('<', 'lt').replace('–', '_').replace('+', 'plus')
    html += f'    <span class="toggle-btn" id="btn-{safe_id}" onclick="toggleList(\'{safe_id}\')">{g} ({len(pts)})</span>\n'

html += '</div>\n'

for i, g in enumerate(AGE_GROUP_ORDER):
    pts = group_patients.get(g, [])
    if not pts:
        continue
    safe_id = g.replace(' ', '_').replace('(', '').replace(')', '').replace('<', 'lt').replace('–', '_').replace('+', 'plus')
    html += f"""
<div class="patient-panel" id="panel-{safe_id}">
    <div style="padding:12px 0">
        <table class="pt-tbl">
            <thead><tr>
                <th>#</th><th>ID</th><th>Name</th><th>Age</th><th>Hb</th><th>CBC Class</th><th>HPLC Diagnosis</th>
            </tr></thead>
            <tbody>
"""
    for j, p in enumerate(pts, 1):
        hc = HPLC_STYLE.get(p['hplc'], '#555')
        cc = CBC_STYLE.get(p['cbc'], '#555')
        html += f"""
                <tr>
                    <td class="idx">{j}</td>
                    <td>{p['id']}</td>
                    <td><strong>{p['name']}</strong></td>
                    <td>{p['age']}</td>
                    <td class="hb">{p['hb']}</td>
                    <td><span class="tag" style="color:{cc};border-color:{cc}">{p['cbc']}</span></td>
                    <td><span class="tag" style="color:{hc};border-color:{hc}">{p['hplc']}</span></td>
                </tr>"""
    html += """
            </tbody>
        </table>
    </div>
</div>
"""

# Chart JSON and JS
html += f"""
<div class="footer">
    Age data manually compiled &bull; WHO age-specific thresholds (2011) &bull;
    IISc Sickle Cell Diagnostic &amp; Research Project
</div>

<script>
const D = {chart_json};

// ═══ A. Age Group Bar Chart ═══
new Chart(document.getElementById('ageBarChart').getContext('2d'), {{
    type: 'bar',
    data: {{
        labels: D.groups,
        datasets: [{{
            data: D.group_counts,
            backgroundColor: D.group_colors.map(c => c + 'CC'),
            borderColor: D.group_colors,
            borderWidth: 1.5,
            barPercentage: 0.75,
        }}]
    }},
    options: {{
        responsive: true, maintainAspectRatio: true,
        plugins: {{ legend: {{ display: false }} }},
        scales: {{
            x: {{
                ticks: {{ font: {{ family:"Georgia", size:10 }}, color:'#000', maxRotation:0 }},
                grid: {{ display:false }},
                border: {{ color:'#000', width:1 }},
            }},
            y: {{
                title: {{ display:true, text:'Number of Patients', font:{{ family:"Georgia", size:12, weight:'bold' }}, color:'#000' }},
                ticks: {{ font:{{ family:"Georgia", size:11 }}, color:'#000', stepSize:5 }},
                grid: {{ color:'#E8E6DE', lineWidth:0.5 }},
                border: {{ color:'#000', width:1 }},
                beginAtZero: true,
            }}
        }},
        animation: {{
            duration: 800,
            onComplete: function() {{
                const ch = this;
                const ctx2 = ch.ctx;
                ctx2.font = 'bold 12px Georgia';
                ctx2.fillStyle = '#000';
                ctx2.textAlign = 'center';
                ctx2.textBaseline = 'bottom';
                ch.data.datasets[0].data.forEach((v, i) => {{
                    const meta = ch.getDatasetMeta(0).data[i];
                    ctx2.fillText(v, meta.x, meta.y - 5);
                }});
            }}
        }}
    }}
}});

// ═══ B. Box Plot (floating bars) ═══
const groupsPresent = D.groups.filter(g => D.box[g].n > 0);
const bData = {{
    labels: groupsPresent,
    datasets: [
        {{
            label: 'Lower',
            data: groupsPresent.map(g => [D.box[g].min, D.box[g].q1]),
            backgroundColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)] + '22'),
            borderColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)]),
            borderWidth: 1, barPercentage: 0.5,
        }},
        {{
            label: 'Q1-Med',
            data: groupsPresent.map(g => [D.box[g].q1, D.box[g].median]),
            backgroundColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)] + '55'),
            borderColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)]),
            borderWidth: 1.5, barPercentage: 0.5,
        }},
        {{
            label: 'Med-Q3',
            data: groupsPresent.map(g => [D.box[g].median, D.box[g].q3]),
            backgroundColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)] + '44'),
            borderColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)]),
            borderWidth: 1.5, barPercentage: 0.5,
        }},
        {{
            label: 'Upper',
            data: groupsPresent.map(g => [D.box[g].q3, D.box[g].max]),
            backgroundColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)] + '22'),
            borderColor: groupsPresent.map((g,i) => D.group_colors[D.groups.indexOf(g)]),
            borderWidth: 1, barPercentage: 0.5,
        }},
    ]
}};
new Chart(document.getElementById('boxChart').getContext('2d'), {{
    type: 'bar', data: bData,
    options: {{
        responsive: true, maintainAspectRatio: true,
        plugins: {{
            legend: {{ display: false }},
            tooltip: {{
                callbacks: {{
                    label: function(ctx) {{
                        const g = groupsPresent[ctx.dataIndex];
                        const s = D.box[g];
                        return ['Min:'+s.min,' Q1:'+s.q1,' Median:'+s.median,' Mean:'+s.mean,' Q3:'+s.q3,' Max:'+s.max];
                    }}
                }},
                backgroundColor: '#000',
            }}
        }},
        scales: {{
            x: {{
                ticks: {{ font:{{family:"Georgia",size:10}}, color:'#000', maxRotation:0 }},
                grid: {{ display:false }},
                border: {{ color:'#000', width:1 }},
            }},
            y: {{
                title: {{ display:true, text:'Hb (g/dL)', font:{{family:"Georgia",size:12,weight:'bold'}}, color:'#000' }},
                ticks: {{ font:{{family:"Georgia",size:11}}, color:'#000', stepSize:2 }},
                grid: {{ color:'#E8E6DE', lineWidth:0.5 }},
                border: {{ color:'#000', width:1 }},
                min: 6,
            }}
        }},
        animation: {{
            duration: 800,
            onComplete: function() {{
                const ch = this; const c2 = ch.ctx;
                c2.font = 'bold 10px Georgia'; c2.fillStyle = '#000'; c2.textAlign = 'center';
                groupsPresent.forEach((g,i) => {{
                    const meta = ch.getDatasetMeta(1).data[i];
                    const yPix = ch.scales.y.getPixelForValue(D.box[g].median);
                    c2.fillText('Md:'+D.box[g].median, meta.x, yPix - 5);
                }});
            }}
        }}
    }}
}});

// ═══ C. Scatter Plot ═══
const hplcTypes = [...new Set(D.scatter.map(p => p.hplc))];
const sDatasets = hplcTypes.map(h => ({{
    label: h,
    data: D.scatter.filter(p => p.hplc === h).map(p => ({{ x: p.x, y: p.y }})),
    backgroundColor: (D.hplc_colors[h] || '#999') + 'BB',
    borderColor: D.hplc_colors[h] || '#999',
    borderWidth: 1,
    pointRadius: 5,
    pointHoverRadius: 7,
}}));
new Chart(document.getElementById('scatterChart').getContext('2d'), {{
    type: 'scatter', data: {{ datasets: sDatasets }},
    options: {{
        responsive: true, maintainAspectRatio: true,
        plugins: {{
            legend: {{
                position: 'bottom',
                labels: {{ font:{{family:"Georgia",size:11}}, color:'#333', usePointStyle:true, padding:12 }}
            }},
            tooltip: {{
                backgroundColor: '#000',
                callbacks: {{
                    label: function(ctx) {{
                        const all = D.scatter.filter(p => p.hplc === ctx.dataset.label);
                        const match = all.find(p => p.x === ctx.parsed.x && p.y === ctx.parsed.y);
                        return match ? [match.name, 'Age: '+match.x+' | Hb: '+match.y, 'CBC: '+match.cbc] : '';
                    }}
                }}
            }}
        }},
        scales: {{
            x: {{
                title: {{ display:true, text:'Age (years)', font:{{family:"Georgia",size:12,weight:'bold'}}, color:'#000' }},
                ticks: {{ font:{{family:"Georgia",size:11}}, color:'#000' }},
                grid: {{ color:'#EEE', lineWidth:0.5 }},
                border: {{ color:'#000', width:1 }},
                min: 0,
            }},
            y: {{
                title: {{ display:true, text:'Hemoglobin (g/dL)', font:{{family:"Georgia",size:12,weight:'bold'}}, color:'#000' }},
                ticks: {{ font:{{family:"Georgia",size:11}}, color:'#000', stepSize:2 }},
                grid: {{ color:'#EEE', lineWidth:0.5 }},
                border: {{ color:'#000', width:1 }},
                min: 6,
            }}
        }}
    }}
}});

// ═══ Toggle ═══
let activeList = null;
function toggleList(id) {{
    const p = document.getElementById('panel-' + id);
    const b = document.getElementById('btn-' + id);
    if (activeList && activeList !== id) {{
        document.getElementById('panel-' + activeList).classList.remove('open');
        document.getElementById('btn-' + activeList).classList.remove('active');
    }}
    if (p.classList.contains('open')) {{
        p.classList.remove('open'); b.classList.remove('active'); activeList = null;
    }} else {{
        p.classList.add('open'); b.classList.add('active'); activeList = id;
        setTimeout(() => p.scrollIntoView({{behavior:'smooth',block:'nearest'}}), 120);
    }}
}}
</script>
</body>
</html>
"""

with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"\n✅ Saved → {OUTPUT_PATH}")
