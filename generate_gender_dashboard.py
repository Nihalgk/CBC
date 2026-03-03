"""
Generate Gender-Based Analysis Dashboard
------------------------------------------
Reads classification_results.xlsx, infers gender from patient names,
and generates gender_dashboard.html with:
  - Side-by-side box plot: Male vs Female Hb
  - Stacked bar chart: Gender × Anemia Severity
  - Cross-tab tables: Gender × HPLC Diagnosis
  - Key clinical findings summary
"""

import pandas as pd
import json
import numpy as np
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
INPUT_PATH  = os.path.join(BASE_DIR, 'classification_results.xlsx')
OUTPUT_PATH = os.path.join(BASE_DIR, 'gender_dashboard.html')

# ---------------------------------------------------------------------------
# Gender Inference (reused from classify_cbc.py)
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

MALE_NAMES = {
    'MAHESH', 'KALLERAIAH', 'MAHADEVA', 'MURTHY', 'SARU',
    'ADARSH', 'BHUVAN', 'NAGARAJU', 'AJITH', 'KRISHNA',
    'HARSHITH', 'BYRAVA', 'BASAVARAJU', 'VINOD KUMAR', 'VINUTH',
    'YASHWANTH', 'KARTHIK', 'PRAITHAM', 'SHEKARNAYAKA',
    'ABHILASH', 'CHANDU', 'ADHITHYA', 'CHNADU',
    'MANVITH', 'NANJUNDA', 'PUNITH', 'RATHISH',
    'SHARATH', 'SHASHIDHAR', 'SIDDARTH', 'TAKSHIL', 'ABHIJITH',
    'POOJITH', 'INDRA', 'VNAY',
}

def infer_gender(name):
    n = name.strip().upper()
    if n in FEMALE_NAMES: return 'Female'
    elif n in MALE_NAMES: return 'Male'
    else: return 'Unknown'

# ---------------------------------------------------------------------------
# Load & Process
# ---------------------------------------------------------------------------
df = pd.read_excel(INPUT_PATH)
df['Gender'] = df['Patient Name'].apply(infer_gender)
print(f"Loaded {len(df)} records")
print(f"Gender split: {df['Gender'].value_counts().to_dict()}")

# Filter to known genders for analysis
known = df[df['Gender'].isin(['Male', 'Female'])].copy()
print(f"Known gender: {len(known)}")

# ---------------------------------------------------------------------------
# Stats for charts
# ---------------------------------------------------------------------------
# 1. Box plot data: Hb values by gender
male_hb = known[known['Gender'] == 'Male']['Hb'].dropna().sort_values().tolist()
female_hb = known[known['Gender'] == 'Female']['Hb'].dropna().sort_values().tolist()

def box_stats(vals):
    a = np.array(vals)
    q1 = float(np.percentile(a, 25))
    med = float(np.median(a))
    q3 = float(np.percentile(a, 75))
    iqr = q3 - q1
    lo = float(max(a.min(), q1 - 1.5 * iqr))
    hi = float(min(a.max(), q3 + 1.5 * iqr))
    outliers = [float(v) for v in a if v < lo or v > hi]
    return {'min': round(lo,1), 'q1': round(q1,1), 'median': round(med,1),
            'q3': round(q3,1), 'max': round(hi,1), 'mean': round(float(a.mean()),1),
            'outliers': [round(v,1) for v in outliers], 'n': len(a)}

male_stats = box_stats(male_hb)
female_stats = box_stats(female_hb)

# 2. Stacked bar: Gender × Severity
severity_order = ['Severe', 'Moderate', 'Mild', 'Normal']
gender_sev = {}
for g in ['Male', 'Female']:
    counts = []
    for s in severity_order:
        c = len(known[(known['Gender'] == g) & (known['CBC_Class'] == s)])
        counts.append(c)
    gender_sev[g] = counts

# 3. Cross-tab: Gender × HPLC
hplc_order = ['Disease (SS)', 'Sickle-Thal', 'Trait (AS)', 'Normal (AA)', 'Indeterminate']
hplc_present = [h for h in hplc_order if h in known['HPLC_Diagnosis'].values]
gender_hplc = {}
for g in ['Male', 'Female']:
    counts = []
    for h in hplc_present:
        c = len(known[(known['Gender'] == g) & (known['HPLC_Diagnosis'] == h)])
        counts.append(c)
    gender_hplc[g] = counts

# 4. Key stats for KPI
male_total = len(known[known['Gender'] == 'Male'])
female_total = len(known[known['Gender'] == 'Female'])
male_anemic = len(known[(known['Gender'] == 'Male') & (known['CBC_Class'] != 'Normal')])
female_anemic = len(known[(known['Gender'] == 'Female') & (known['CBC_Class'] != 'Normal')])
male_trait = len(known[(known['Gender'] == 'Male') & (known['HPLC_Diagnosis'] == 'Trait (AS)')])
female_trait = len(known[(known['Gender'] == 'Female') & (known['HPLC_Diagnosis'] == 'Trait (AS)')])
male_anemic_pct = round(male_anemic / male_total * 100, 1) if male_total else 0
female_anemic_pct = round(female_anemic / female_total * 100, 1) if female_total else 0

# Trait carriers who are anemic
male_trait_anemic = len(known[(known['Gender'] == 'Male') & (known['HPLC_Diagnosis'] == 'Trait (AS)') & (known['CBC_Class'] != 'Normal')])
female_trait_anemic = len(known[(known['Gender'] == 'Female') & (known['HPLC_Diagnosis'] == 'Trait (AS)') & (known['CBC_Class'] != 'Normal')])
male_trait_anemic_pct = round(male_trait_anemic / male_trait * 100, 1) if male_trait else 0
female_trait_anemic_pct = round(female_trait_anemic / female_trait * 100, 1) if female_trait else 0

# 5. Patient lists by gender for detailed view
def build_patient_list(subset):
    pts = []
    for _, r in subset.sort_values('Hb').iterrows():
        pts.append({
            'id': str(int(r['Patient id'])) if pd.notna(r['Patient id']) else '—',
            'name': str(r['Patient Name']),
            'hb': round(float(r['Hb']), 1) if pd.notna(r['Hb']) else '—',
            'cbc': str(r['CBC_Class']),
            'hplc': str(r['HPLC_Diagnosis']),
        })
    return pts

male_patients = build_patient_list(known[known['Gender'] == 'Male'])
female_patients = build_patient_list(known[known['Gender'] == 'Female'])
unknown_patients = build_patient_list(df[df['Gender'] == 'Unknown'])

print(f"\nKey findings:")
print(f"  Males:   {male_total} total, {male_anemic} anemic ({male_anemic_pct}%), median Hb {male_stats['median']}")
print(f"  Females: {female_total} total, {female_anemic} anemic ({female_anemic_pct}%), median Hb {female_stats['median']}")
print(f"  Male Trait carriers anemic:   {male_trait_anemic}/{male_trait} ({male_trait_anemic_pct}%)")
print(f"  Female Trait carriers anemic: {female_trait_anemic}/{female_trait} ({female_trait_anemic_pct}%)")

# ---------------------------------------------------------------------------
# HPLC styling
# ---------------------------------------------------------------------------
HPLC_STYLE = {
    'Disease (SS)': '#8B0000',
    'Sickle-Thal':  '#8B4513',
    'Trait (AS)':   '#1B4F72',
    'Normal (AA)':  '#145A32',
    'Indeterminate': '#555555',
}

CBC_STYLE = {
    'Severe': '#990000',
    'Moderate': '#CC7722',
    'Mild': '#C5B358',
    'Normal': '#228B22',
}

# ---------------------------------------------------------------------------
# Chart JSON
# ---------------------------------------------------------------------------
chart_json = json.dumps({
    'male_hb': male_hb,
    'female_hb': female_hb,
    'male_stats': male_stats,
    'female_stats': female_stats,
    'severity_order': severity_order,
    'gender_sev_male': gender_sev['Male'],
    'gender_sev_female': gender_sev['Female'],
    'sev_colors': ['#990000', '#CC7722', '#C5B358', '#228B22'],
    'hplc_present': hplc_present,
    'gender_hplc_male': gender_hplc['Male'],
    'gender_hplc_female': gender_hplc['Female'],
})

# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def patient_table_html(patients, section_id):
    """Generate an HTML patient table."""
    rows = ""
    for i, p in enumerate(patients, 1):
        hc = HPLC_STYLE.get(p['hplc'], '#555')
        cc = CBC_STYLE.get(p['cbc'], '#555')
        rows += f"""
                <tr>
                    <td class="idx">{i}</td>
                    <td>{p['id']}</td>
                    <td><strong>{p['name']}</strong></td>
                    <td class="hb">{p['hb']}</td>
                    <td><span class="tag" style="color:{cc};border-color:{cc}">{p['cbc']}</span></td>
                    <td><span class="tag" style="color:{hc};border-color:{hc}">{p['hplc']}</span></td>
                </tr>"""
    return f"""
            <table class="pt-tbl">
                <thead><tr>
                    <th>#</th><th>ID</th><th>Name</th><th>Hb</th><th>CBC Class</th><th>HPLC Diagnosis</th>
                </tr></thead>
                <tbody>{rows}</tbody>
            </table>"""


html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Gender-Based Anemia Analysis — IISc Project</title>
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

/* Header */
.title {{
    text-align: center;
    margin-bottom: 26px;
    padding-bottom: 14px;
    border-bottom: 1.5px solid #000;
}}
.title h1 {{
    font-size: 1.5em;
    font-weight: 700;
    line-height: 1.35;
    margin-bottom: 5px;
}}
.title .meta {{
    font-size: 0.82em;
    color: #555;
    font-style: italic;
}}

/* KPI Strip */
.kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 28px;
}}
@media (max-width: 650px) {{
    .kpi-strip {{ grid-template-columns: repeat(2, 1fr); }}
}}
.kpi {{
    border: 1px solid #CCC;
    padding: 16px;
    text-align: center;
}}
.kpi .num {{
    font-size: 2em;
    font-weight: 700;
    line-height: 1.1;
}}
.kpi .lab {{
    font-size: 0.78em;
    color: #555;
    margin-top: 4px;
    font-family: Arial, sans-serif;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* Section */
.section {{
    font-size: 1.05em;
    font-weight: 700;
    margin: 28px 0 12px;
    padding-bottom: 4px;
    border-bottom: 1px solid #999;
}}

/* Charts row */
.charts-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
    margin-bottom: 10px;
}}
@media (max-width: 700px) {{
    .charts-row {{ grid-template-columns: 1fr; }}
}}
.chart-box {{
    border: 1px solid #CCC;
    padding: 18px;
}}
.chart-box h3 {{
    font-family: Arial, sans-serif;
    font-size: 0.8em;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #444;
    text-align: center;
    margin-bottom: 12px;
}}

.fig-legend {{
    font-size: 0.8em;
    color: #444;
    font-style: italic;
    margin: 8px 0 24px;
    line-height: 1.5;
}}

/* Cross-tab table */
.xtab {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88em;
    font-family: Arial, sans-serif;
    margin-bottom: 6px;
}}
.xtab th {{
    background: #000;
    color: #FFF;
    padding: 10px 12px;
    text-align: center;
    font-size: 0.8em;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
.xtab th:first-child {{ text-align: left; }}
.xtab td {{
    padding: 9px 12px;
    border-bottom: 1px solid #DDD;
    text-align: center;
}}
.xtab td:first-child {{
    text-align: left;
    font-weight: 600;
}}
.xtab tr:last-child td {{
    border-bottom: 2px solid #000;
    font-weight: 700;
}}
.xtab .highlight {{
    background: #FFFDE7;
    font-weight: 700;
}}

/* Patient table toggle */
.toggle-btn {{
    display: inline-block;
    cursor: pointer;
    padding: 8px 18px;
    border: 1px solid #AAA;
    background: #F8F8F5;
    font-family: Arial, sans-serif;
    font-size: 0.82em;
    font-weight: 600;
    margin: 8px 8px 8px 0;
    transition: background 0.15s;
}}
.toggle-btn:hover {{ background: #EEEEE8; }}
.toggle-btn.active {{ background: #E8E7DE; border-color: #666; }}

.patient-panel {{
    max-height: 0;
    overflow: hidden;
    transition: max-height 0.4s ease-in-out;
}}
.patient-panel.open {{
    max-height: 5000px;
}}
.panel-inner {{
    padding: 12px 0;
}}

.pt-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85em;
    font-family: Arial, sans-serif;
}}
.pt-tbl th {{
    background: #E8E7E0;
    padding: 9px 12px;
    text-align: left;
    font-size: 0.78em;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #444;
    border-bottom: 1.5px solid #AAA;
}}
.pt-tbl td {{
    padding: 7px 12px;
    border-bottom: 1px solid #E8E6DE;
}}
.pt-tbl tr:hover {{ background: #F8F8F5; }}
.hb {{ font-weight: 700; }}
.idx {{ color: #999; font-size: 0.82em; }}
.tag {{
    display: inline-block;
    padding: 2px 8px;
    border: 1px solid;
    font-size: 0.82em;
    font-weight: 600;
    background: transparent;
}}

/* Finding box */
.finding {{
    border: 1px solid #CCC;
    padding: 16px 20px;
    margin: 16px 0;
    background: #FAFAF8;
    font-size: 0.92em;
    line-height: 1.7;
}}
.finding strong {{ color: #333; }}

.footer {{
    text-align: center;
    margin-top: 36px;
    padding-top: 12px;
    border-top: 1px solid #CCC;
    font-size: 0.75em;
    color: #999;
}}
</style>
</head>
<body>

<div class="title">
    <h1>Gender-Based Analysis of Anemia Severity<br>in Sickle Cell Screening Cohort</h1>
    <div class="meta">IISc Sickle Cell Diagnostic &amp; Research Project &bull; n = {len(known)} patients with confirmed gender &bull; February 2026</div>
</div>

<!-- KPI Strip -->
<div class="kpi-strip">
    <div class="kpi">
        <div class="num" style="color:#2E5E8E">{male_total}</div>
        <div class="lab">Male Patients</div>
    </div>
    <div class="kpi">
        <div class="num" style="color:#8B3A62">{female_total}</div>
        <div class="lab">Female Patients</div>
    </div>
    <div class="kpi">
        <div class="num" style="color:#2E5E8E">{male_anemic_pct}%</div>
        <div class="lab">Males Anemic</div>
    </div>
    <div class="kpi">
        <div class="num" style="color:#8B3A62">{female_anemic_pct}%</div>
        <div class="lab">Females Anemic</div>
    </div>
</div>

<!-- Figure 1: Box Plot + Stacked Bar -->
<div class="section">Figure 1 — Hemoglobin Distribution by Gender</div>

<div class="charts-row">
    <div class="chart-box">
        <h3>A. Hb Distribution (Box Plot)</h3>
        <canvas id="boxChart" height="280"></canvas>
    </div>
    <div class="chart-box">
        <h3>B. Severity × Gender</h3>
        <canvas id="stackedBar" height="280"></canvas>
    </div>
</div>

<div class="fig-legend">
    <strong>Figure 1.</strong> (A) Box plot of hemoglobin distribution comparing male and female patients.
    Horizontal line = median, box = IQR (25th–75th percentile), whiskers = 1.5×IQR.
    (B) Stacked bar chart showing anemia severity classification by gender.
    Male median Hb = {male_stats['median']} g/dL (n={male_total}); Female median Hb = {female_stats['median']} g/dL (n={female_total}).
</div>

<!-- Key Finding -->
<div class="finding">
    <strong>Key Finding:</strong> Among Sickle Cell Trait (AS) carriers,
    <strong>{female_trait_anemic_pct}%</strong> of females show anemia
    ({female_trait_anemic}/{female_trait})
    compared to <strong>{male_trait_anemic_pct}%</strong> of males
    ({male_trait_anemic}/{male_trait}),
    suggesting {'a potential gender-based vulnerability in female carriers' if female_trait_anemic_pct > male_trait_anemic_pct else 'comparable anemia rates across genders'}.
</div>

<!-- Table 1: Cross-Tab -->
<div class="section">Table 1 — Gender × HPLC Diagnosis Cross-Tabulation</div>

<table class="xtab">
    <thead>
        <tr>
            <th>HPLC Diagnosis</th>
            <th style="color:#7CB9E8">Male</th>
            <th style="color:#F4A4C0">Female</th>
            <th>Total</th>
        </tr>
    </thead>
    <tbody>
"""

for h in hplc_present:
    m = len(known[(known['Gender'] == 'Male') & (known['HPLC_Diagnosis'] == h)])
    f = len(known[(known['Gender'] == 'Female') & (known['HPLC_Diagnosis'] == h)])
    highlight = ' class="highlight"' if h in ['Disease (SS)', 'Trait (AS)'] else ''
    html += f"""
        <tr{highlight}>
            <td>{h}</td>
            <td>{m}</td>
            <td>{f}</td>
            <td>{m + f}</td>
        </tr>"""

html += f"""
        <tr>
            <td>Total</td>
            <td>{male_total}</td>
            <td>{female_total}</td>
            <td>{male_total + female_total}</td>
        </tr>
    </tbody>
</table>

<!-- Table 2: Gender × Severity -->
<div class="section">Table 2 — Gender × Anemia Severity Cross-Tabulation</div>

<table class="xtab">
    <thead>
        <tr>
            <th>CBC Classification</th>
            <th style="color:#7CB9E8">Male</th>
            <th style="color:#F4A4C0">Female</th>
            <th>Total</th>
        </tr>
    </thead>
    <tbody>
"""

for s in severity_order:
    m = len(known[(known['Gender'] == 'Male') & (known['CBC_Class'] == s)])
    f = len(known[(known['Gender'] == 'Female') & (known['CBC_Class'] == s)])
    highlight = ' class="highlight"' if s == 'Severe' else ''
    html += f"""
        <tr{highlight}>
            <td>{s}</td>
            <td>{m}</td>
            <td>{f}</td>
            <td>{m + f}</td>
        </tr>"""

html += f"""
        <tr>
            <td>Total</td>
            <td>{male_total}</td>
            <td>{female_total}</td>
            <td>{male_total + female_total}</td>
        </tr>
    </tbody>
</table>

<!-- Patient Lists -->
<div class="section">Appendix — Patient Lists by Gender</div>

<div>
    <span class="toggle-btn" id="btn-male" onclick="toggleList('male')">♂ Male ({male_total})</span>
    <span class="toggle-btn" id="btn-female" onclick="toggleList('female')">♀ Female ({female_total})</span>
    {'<span class="toggle-btn" id="btn-unknown" onclick="toggleList(\'unknown\')">? Unknown (' + str(len(unknown_patients)) + ')</span>' if unknown_patients else ''}
</div>

<div class="patient-panel" id="panel-male">
    <div class="panel-inner">
        {patient_table_html(male_patients, 'male')}
    </div>
</div>

<div class="patient-panel" id="panel-female">
    <div class="panel-inner">
        {patient_table_html(female_patients, 'female')}
    </div>
</div>
"""

if unknown_patients:
    html += f"""
<div class="patient-panel" id="panel-unknown">
    <div class="panel-inner">
        {patient_table_html(unknown_patients, 'unknown')}
    </div>
</div>
"""

# JS + Footer
html += f"""
<div class="footer">
    Gender inferred from patient names &bull;
    WHO Hemoglobin Thresholds &bull;
    IISc Sickle Cell Diagnostic &amp; Research Project
</div>

<script>
const D = {chart_json};

// ═══ Box Plot (using bar chart hack) ═══
const bCtx = document.getElementById('boxChart').getContext('2d');

// Draw box plots using floating bars
new Chart(bCtx, {{
    type: 'bar',
    data: {{
        labels: [
            ['Male', '(n=' + D.male_stats.n + ')'],
            ['Female', '(n=' + D.female_stats.n + ')']
        ],
        datasets: [
            // Whisker low → Q1
            {{
                label: 'Lower Whisker',
                data: [
                    [D.male_stats.min, D.male_stats.q1],
                    [D.female_stats.min, D.female_stats.q1]
                ],
                backgroundColor: ['rgba(46, 94, 142, 0.15)', 'rgba(139, 58, 98, 0.15)'],
                borderColor: ['#2E5E8E', '#8B3A62'],
                borderWidth: 1,
                barPercentage: 0.5,
            }},
            // Q1 → Median
            {{
                label: 'Q1 to Median',
                data: [
                    [D.male_stats.q1, D.male_stats.median],
                    [D.female_stats.q1, D.female_stats.median]
                ],
                backgroundColor: ['rgba(46, 94, 142, 0.45)', 'rgba(139, 58, 98, 0.45)'],
                borderColor: ['#2E5E8E', '#8B3A62'],
                borderWidth: 1.5,
                barPercentage: 0.5,
            }},
            // Median → Q3
            {{
                label: 'Median to Q3',
                data: [
                    [D.male_stats.median, D.male_stats.q3],
                    [D.female_stats.median, D.female_stats.q3]
                ],
                backgroundColor: ['rgba(46, 94, 142, 0.3)', 'rgba(139, 58, 98, 0.3)'],
                borderColor: ['#2E5E8E', '#8B3A62'],
                borderWidth: 1.5,
                barPercentage: 0.5,
            }},
            // Q3 → Whisker high
            {{
                label: 'Upper Whisker',
                data: [
                    [D.male_stats.q3, D.male_stats.max],
                    [D.female_stats.q3, D.female_stats.max]
                ],
                backgroundColor: ['rgba(46, 94, 142, 0.15)', 'rgba(139, 58, 98, 0.15)'],
                borderColor: ['#2E5E8E', '#8B3A62'],
                borderWidth: 1,
                barPercentage: 0.5,
            }},
        ]
    }},
    options: {{
        responsive: true,
        maintainAspectRatio: true,
        indexAxis: 'x',
        plugins: {{
            legend: {{ display: false }},
            tooltip: {{
                callbacks: {{
                    title: ctx => ctx[0].label.replace(',', ' '),
                    label: function(ctx) {{
                        const s = ctx.dataIndex === 0 ? D.male_stats : D.female_stats;
                        return [
                            'Min: ' + s.min,
                            'Q1: ' + s.q1,
                            'Median: ' + s.median,
                            'Mean: ' + s.mean,
                            'Q3: ' + s.q3,
                            'Max: ' + s.max,
                        ];
                    }}
                }},
                backgroundColor: '#000',
            }}
        }},
        scales: {{
            x: {{
                stacked: false,
                ticks: {{ font: {{ family: "Georgia", size: 12 }}, color: '#000' }},
                grid: {{ display: false }},
                border: {{ color: '#000', width: 1 }},
            }},
            y: {{
                title: {{
                    display: true,
                    text: 'Hemoglobin (g/dL)',
                    font: {{ family: "Georgia", size: 12, weight: 'bold' }},
                    color: '#000',
                }},
                ticks: {{ font: {{ family: "Georgia", size: 11 }}, color: '#000', stepSize: 2 }},
                grid: {{ color: '#E8E6DE', lineWidth: 0.5 }},
                border: {{ color: '#000', width: 1 }},
                min: 6,
            }}
        }},
        animation: {{
            duration: 800,
            onComplete: function() {{
                const chart = this;
                const ctx2 = chart.ctx;
                ctx2.font = 'bold 11px Georgia';
                ctx2.fillStyle = '#000';
                ctx2.textAlign = 'center';
                // Draw median lines
                [D.male_stats, D.female_stats].forEach((s, i) => {{
                    const meta = chart.getDatasetMeta(1).data[i];
                    const yPix = chart.scales.y.getPixelForValue(s.median);
                    ctx2.fillText('Md: ' + s.median, meta.x, yPix - 6);
                }});
            }}
        }}
    }}
}});

// ═══ Stacked Bar ═══
const sCtx = document.getElementById('stackedBar').getContext('2d');
new Chart(sCtx, {{
    type: 'bar',
    data: {{
        labels: ['Male', 'Female'],
        datasets: D.severity_order.map((sev, i) => ({{
            label: sev,
            data: [D.gender_sev_male[i], D.gender_sev_female[i]],
            backgroundColor: D.sev_colors[i] + 'CC',
            borderColor: D.sev_colors[i],
            borderWidth: 1,
        }}))
    }},
    options: {{
        responsive: true,
        maintainAspectRatio: true,
        plugins: {{
            legend: {{
                position: 'bottom',
                labels: {{
                    font: {{ family: "Georgia", size: 11 }},
                    color: '#333',
                    usePointStyle: true,
                    pointStyleWidth: 10,
                    padding: 12,
                }}
            }},
            tooltip: {{
                backgroundColor: '#000',
                titleFont: {{ family: "Georgia" }},
                bodyFont: {{ family: "Georgia" }},
            }}
        }},
        scales: {{
            x: {{
                stacked: true,
                ticks: {{ font: {{ family: "Georgia", size: 12 }}, color: '#000' }},
                grid: {{ display: false }},
                border: {{ color: '#000', width: 1 }},
            }},
            y: {{
                stacked: true,
                title: {{
                    display: true,
                    text: 'Number of Patients',
                    font: {{ family: "Georgia", size: 12, weight: 'bold' }},
                    color: '#000',
                }},
                ticks: {{ font: {{ family: "Georgia", size: 11 }}, color: '#000', stepSize: 5 }},
                grid: {{ color: '#E8E6DE', lineWidth: 0.5 }},
                border: {{ color: '#000', width: 1 }},
                beginAtZero: true,
            }}
        }}
    }}
}});

// ═══ Toggle Patient Lists ═══
let activeList = null;
function toggleList(id) {{
    const p = document.getElementById('panel-' + id);
    const b = document.getElementById('btn-' + id);
    if (activeList && activeList !== id) {{
        document.getElementById('panel-' + activeList).classList.remove('open');
        document.getElementById('btn-' + activeList).classList.remove('active');
    }}
    if (p.classList.contains('open')) {{
        p.classList.remove('open');
        b.classList.remove('active');
        activeList = null;
    }} else {{
        p.classList.add('open');
        b.classList.add('active');
        activeList = id;
        setTimeout(() => p.scrollIntoView({{ behavior:'smooth', block:'nearest' }}), 120);
    }}
}}
</script>
</body>
</html>
"""

with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"\n✅ Saved → {OUTPUT_PATH}")
