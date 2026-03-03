"""
Generate Manuscript-Style Bucket Dashboard
-------------------------------------------
4-bar chart (one per severity bucket) + formal summary table
with expandable patient lists. Pure academic aesthetic.
"""

import pandas as pd
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
INPUT_PATH  = os.path.join(BASE_DIR, 'classification_results.xlsx')
OUTPUT_PATH = os.path.join(BASE_DIR, 'bucket_dashboard.html')

# ---------------------------------------------------------------------------
df = pd.read_excel(INPUT_PATH)
print(f"Loaded {len(df)} records")

# ---------------------------------------------------------------------------
# Bucket definitions
# ---------------------------------------------------------------------------
COLORS = ['#990000', '#CC7722', '#C5B358', '#228B22']  # Red, Orange, Gold, Green

BUCKETS = [
    {'key': 'Severe',   'label': 'Severe',   'range': 'Hb < 8.0 g/dL',
     'note': 'WHO: Hb below 8.0 g/dL. Critically impaired oxygen delivery; may require transfusion. '
             'Normal (AA) patients here suggest non-sickle aetiology (iron deficiency, chronic disease).'},
    {'key': 'Moderate', 'label': 'Moderate', 'range': 'Hb 8.0–10.9 g/dL',
     'note': 'WHO: Hb 8.0–10.9 g/dL. Fatigue, pallor, reduced exercise tolerance. '
             'Trait (AS) carriers may have compounded effects from the sickle gene and nutritional deficiencies.'},
    {'key': 'Mild',     'label': 'Mild',     'range': 'Hb 11.0–11.9 g/dL',
     'note': 'WHO: Hb 11.0–11.9 g/dL. Borderline anaemia. '
             'The 12.0–13.0 range is gender-adjusted: females → Normal (baseline ≥ 12.0), males → Mild (baseline ≥ 13.0).'},
    {'key': 'Normal',   'label': 'Normal',   'range': 'Hb ≥ 13.0 g/dL*',
     'note': 'Adequate haemoglobin. Several Trait (AS) carriers appear here, '
             'demonstrating that the heterozygous sickle genotype does not invariably produce anaemia.'},
]

HPLC_STYLE = {
    'Disease (SS)': ('#8B0000', '#8B00000D'),
    'Sickle-Thal':  ('#8B4513', '#8B45130D'),
    'Trait (AS)':   ('#1B4F72', '#1B4F720D'),
    'Normal (AA)':  ('#145A32', '#145A320D'),
    'Indeterminate': ('#555555', '#5555550D'),
}

# ---------------------------------------------------------------------------
# Build data
# ---------------------------------------------------------------------------
buckets = []
for i, b in enumerate(BUCKETS):
    pts = df[df['CBC_Class'] == b['key']].sort_values('Hb')
    patients = []
    for _, r in pts.iterrows():
        patients.append({
            'id':   str(int(r['Patient id'])) if pd.notna(r['Patient id']) else '—',
            'name': str(r['Patient Name']),
            'hb':   round(float(r['Hb']), 1) if pd.notna(r['Hb']) else '—',
            'hplc': str(r['HPLC_Diagnosis']),
        })
    buckets.append({**b, 'color': COLORS[i], 'count': len(patients), 'patients': patients})
    print(f"  {b['label']:10s}: {len(patients)}")

total = sum(b['count'] for b in buckets)

# Chart data
chart = json.dumps({
    'labels': [['Severe', '(Hb < 8.0)'], ['Moderate', '(8.0–10.9)'], ['Mild', '(11.0–11.9)'], ['Normal', '(≥ 13.0 / ≥ 12.0 ♀)']],
    'counts': [b['count'] for b in buckets],
    'colors': [b['color'] for b in buckets],
})

# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Anemia Severity Classification — n={total}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}

body {{
    font-family: Georgia, 'Times New Roman', Times, serif;
    background: #FFFFFF;
    color: #000000;
    line-height: 1.55;
    max-width: 820px;
    margin: 0 auto;
    padding: 50px 40px;
}}

/* ── Header ── */
.title {{
    text-align: center;
    margin-bottom: 28px;
    padding-bottom: 14px;
    border-bottom: 1.5px solid #000;
}}
.title h1 {{
    font-size: 1.55em;
    font-weight: 700;
    line-height: 1.35;
    margin-bottom: 6px;
}}
.title .meta {{
    font-size: 0.82em;
    color: #555;
    font-style: italic;
}}

/* ── Figure ── */
.figure-container {{
    margin: 24px auto;
    max-width: 520px;
}}
.figure-container canvas {{
    display: block;
    margin: 0 auto;
}}
.figure-legend {{
    font-size: 0.82em;
    color: #333;
    text-align: justify;
    margin-top: 10px;
    line-height: 1.5;
}}
.figure-legend strong {{
    font-style: normal;
}}

/* ── Table ── */
.results-heading {{
    font-size: 1.05em;
    font-weight: 700;
    margin: 30px 0 10px;
    padding-bottom: 4px;
    border-bottom: 1px solid #999;
}}

.summary-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.92em;
}}
.summary-tbl th {{
    background: #000;
    color: #FFF;
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
    font-size: 0.82em;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}}
.summary-tbl th:first-child {{ border-left: 1px solid #000; }}
.summary-tbl th:last-child  {{ border-right: 1px solid #000; }}

.summary-tbl .s-row {{
    cursor: pointer;
    transition: background 0.12s;
    border-left: 1px solid #AAA;
    border-right: 1px solid #AAA;
}}
.summary-tbl .s-row:hover {{
    background: #F4F4F0;
}}
.summary-tbl .s-row td {{
    padding: 10px 14px;
    border-bottom: 1px solid #CCC;
    vertical-align: middle;
}}

.swatch {{
    display: inline-block;
    width: 12px; height: 12px;
    border: 1px solid #000;
    margin-right: 8px;
    vertical-align: middle;
}}
.bucket-label {{
    font-weight: 700;
}}
.arrow {{
    float: right;
    font-size: 0.7em;
    color: #888;
    transition: transform 0.25s;
}}
.arrow.open {{ transform: rotate(180deg); }}

.total-row {{
    border: 1px solid #AAA;
    border-top: 2px solid #000;
}}
.total-row td {{
    padding: 10px 14px;
    font-weight: 700;
}}

.footnote {{
    font-size: 0.78em;
    color: #666;
    font-style: italic;
    margin-top: 6px;
    line-height: 1.45;
}}

/* ── Patient Panel ── */
.patient-panel {{
    max-height: 0;
    overflow: hidden;
    transition: max-height 0.35s ease-in-out;
}}
.patient-panel.open {{
    max-height: 3000px;
}}
.panel-inner {{
    padding: 12px 20px 16px;
    margin: 0 0 6px;
    border-left: 2.5px solid #AAA;
    border-right: 1px solid #DDD;
    border-bottom: 1px solid #DDD;
    background: #FAFAF8;
}}
.note-box {{
    font-size: 0.85em;
    color: #333;
    padding: 10px 14px;
    background: #F0EFE8;
    border-left: 3px solid #888;
    margin-bottom: 12px;
    line-height: 1.6;
}}

.pt-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.86em;
}}
.pt-tbl th {{
    background: #E8E7E0;
    padding: 8px 12px;
    text-align: left;
    font-weight: 600;
    font-size: 0.78em;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #444;
    border-bottom: 1.5px solid #AAA;
}}
.pt-tbl td {{
    padding: 7px 12px;
    border-bottom: 1px solid #E0DED5;
}}
.pt-tbl tr:hover {{
    background: #F4F4F0;
}}
.hb {{ font-weight: 700; }}
.idx {{ color: #999; font-size: 0.82em; }}

.hplc-tag {{
    display: inline-block;
    padding: 2px 8px;
    border: 1px solid;
    font-size: 0.82em;
    font-weight: 600;
    letter-spacing: 0.2px;
}}

/* ── Footer ── */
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
    <h1>Anemia Severity Classification of {total} Patients<br>by CBC Hemoglobin with HPLC Ground Truth</h1>
    <div class="meta">IISc Sickle Cell Diagnostic &amp; Research Project &bull; WHO Hemoglobin Thresholds &bull; February 2026</div>
</div>

<!-- ═══ Figure 1 ═══ -->
<div class="figure-container">
    <canvas id="barChart" height="260"></canvas>
    <div class="figure-legend">
        <strong>Figure 1.</strong> Distribution of anemia severity across the study cohort (<em>n</em>&thinsp;=&thinsp;{total}).
        Classification based on WHO hemoglobin thresholds and genotype-adjusted normal ranges.
        Bars represent: Severe (Hb&thinsp;&lt;&thinsp;8.0), Moderate (8.0–10.9), Mild (11.0–11.9),
        and Normal (≥&thinsp;13.0, or ≥&thinsp;12.0 for females).
        Patient counts are indicated above each bar.
    </div>
</div>

<!-- ═══ Table 1 ═══ -->
<div class="results-heading">Table 1 &mdash; Classification Summary</div>

<table class="summary-tbl">
    <thead>
        <tr>
            <th style="width:26%">Classification</th>
            <th style="width:26%">Hb Range</th>
            <th style="width:12%"><em>n</em></th>
            <th style="width:14%">%</th>
            <th style="width:22%"></th>
        </tr>
    </thead>
    <tbody>
"""

# Summary rows
for b in buckets:
    pct = round(b['count'] / total * 100, 1)
    html += f"""
        <tr class="s-row" onclick="toggle('{b['key']}')">
            <td>
                <span class="swatch" style="background:{b['color']}"></span>
                <span class="bucket-label">{b['label']}</span>
            </td>
            <td>{b['range']}</td>
            <td>{b['count']}</td>
            <td>{pct}%</td>
            <td><span class="arrow" id="arr-{b['key']}">▼</span></td>
        </tr>
"""

html += f"""
        <tr class="total-row">
            <td>Total</td>
            <td>—</td>
            <td>{total}</td>
            <td>100.0%</td>
            <td></td>
        </tr>
    </tbody>
</table>
<div class="footnote">* The 12.0–13.0 g/dL range is gender-adjusted: females classified as Normal (physiological baseline ≥ 12.0 g/dL), males classified as Mild.</div>
"""

# Patient panels
for b in buckets:
    html += f"""
<div class="patient-panel" id="panel-{b['key']}">
    <div class="panel-inner" style="border-left-color:{b['color']}">
        <div class="note-box" style="border-left-color:{b['color']}">
            <strong>{b['label']}:</strong> {b['note']}
        </div>
        <table class="pt-tbl">
            <thead>
                <tr>
                    <th>#</th>
                    <th>Patient ID</th>
                    <th>Patient Name</th>
                    <th>Hb (g/dL)</th>
                    <th>HPLC Diagnosis</th>
                </tr>
            </thead>
            <tbody>
"""
    for i, p in enumerate(b['patients'], 1):
        c, bg = HPLC_STYLE.get(p['hplc'], ('#555', '#5550D'))
        html += f"""
                <tr>
                    <td class="idx">{i}</td>
                    <td>{p['id']}</td>
                    <td><strong>{p['name']}</strong></td>
                    <td class="hb">{p['hb']}</td>
                    <td><span class="hplc-tag" style="color:{c};border-color:{c};background:{bg}">{p['hplc']}</span></td>
                </tr>
"""
    html += """
            </tbody>
        </table>
    </div>
</div>
"""

# Footer + JS
html += f"""
<div class="footer">
    Classification based on WHO Hemoglobin Thresholds &bull;
    HPLC Ground Truth (Trueheme/SickleCert D10 Kit) &bull;
    IISc Sickle Cell Diagnostic &amp; Research Project
</div>

<script>
const D = {chart};

// Bar Chart
const ctx = document.getElementById('barChart').getContext('2d');
new Chart(ctx, {{
    type: 'bar',
    data: {{
        labels: D.labels,
        datasets: [{{
            data: D.counts,
            backgroundColor: D.colors,
            borderColor: '#000000',
            borderWidth: 1,
            barPercentage: 1.0,
            categoryPercentage: 0.88,
        }}]
    }},
    options: {{
        responsive: true,
        maintainAspectRatio: true,
        plugins: {{
            legend: {{ display: false }},
            tooltip: {{
                backgroundColor: '#000',
                titleFont: {{ family: "Georgia, serif" }},
                bodyFont: {{ family: "Georgia, serif" }},
                cornerRadius: 2,
                callbacks: {{
                    label: ctx => ' ' + ctx.parsed.y + ' patients'
                }}
            }}
        }},
        scales: {{
            x: {{
                title: {{
                    display: true,
                    text: 'Clinical Category',
                    font: {{ family: "Georgia, serif", size: 13, weight: 'bold' }},
                    color: '#000',
                    padding: 8,
                }},
                ticks: {{
                    font: {{ family: "Georgia, serif", size: 12 }},
                    color: '#000',
                }},
                grid: {{ display: false }},
                border: {{ color: '#000', width: 1 }},
            }},
            y: {{
                title: {{
                    display: true,
                    text: 'Frequency (n)',
                    font: {{ family: "Georgia, serif", size: 13, weight: 'bold' }},
                    color: '#000',
                    padding: 8,
                }},
                ticks: {{
                    font: {{ family: "Georgia, serif", size: 11 }},
                    color: '#000',
                    stepSize: 5,
                    precision: 0,
                }},
                grid: {{
                    color: '#DDD',
                    lineWidth: 0.5,
                }},
                border: {{ color: '#000', width: 1 }},
                beginAtZero: true,
            }}
        }},
        animation: {{
            duration: 800,
            easing: 'easeOutQuart',
            onComplete: function() {{
                const chart = this;
                const ctx2 = chart.ctx;
                ctx2.font = 'bold 13px Georgia, serif';
                ctx2.fillStyle = '#000';
                ctx2.textAlign = 'center';
                ctx2.textBaseline = 'bottom';
                chart.data.datasets[0].data.forEach((val, i) => {{
                    const meta = chart.getDatasetMeta(0).data[i];
                    ctx2.fillText(val, meta.x, meta.y - 6);
                }});
            }}
        }}
    }}
}});

// Toggle panels
let active = null;
function toggle(id) {{
    const p = document.getElementById('panel-' + id);
    const a = document.getElementById('arr-' + id);
    if (active && active !== id) {{
        document.getElementById('panel-' + active).classList.remove('open');
        document.getElementById('arr-' + active).classList.remove('open');
    }}
    if (p.classList.contains('open')) {{
        p.classList.remove('open');
        a.classList.remove('open');
        active = null;
    }} else {{
        p.classList.add('open');
        a.classList.add('open');
        active = id;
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
