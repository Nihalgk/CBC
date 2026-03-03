"""
Generate a standalone HTML dashboard for CBC Classification results.
Reads the classification Excel and produces an interactive dashboard.
"""

import pandas as pd
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load classified data
df = pd.read_excel(os.path.join(BASE_DIR, 'cbc_classification_results.xlsx'))

# Prepare data as JSON for embedding
records = df.to_dict(orient='records')
records_json = json.dumps(records)

# Classification counts
counts = df['Classification'].value_counts().to_dict()
counts_json = json.dumps(counts)

# Hb distribution data
hb_values = df['Hb Value'].tolist()
hb_json = json.dumps(hb_values)
names_json = json.dumps(df['Patient Name'].tolist())

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CBC Classification Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #0f0c29 0%, #1a1a3e 40%, #24243e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 24px;
        }}

        .header {{
            text-align: center;
            margin-bottom: 32px;
            padding: 32px 24px;
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(139, 92, 246, 0.1) 100%);
            border-radius: 20px;
            border: 1px solid rgba(99, 102, 241, 0.2);
            backdrop-filter: blur(10px);
        }}

        .header h1 {{
            font-size: 28px;
            font-weight: 700;
            background: linear-gradient(135deg, #818cf8, #c084fc, #f472b6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 8px;
        }}

        .header p {{
            font-size: 14px;
            color: #94a3b8;
            font-weight: 400;
        }}

        .header .badge {{
            display: inline-block;
            margin-top: 12px;
            padding: 6px 16px;
            background: rgba(99, 102, 241, 0.2);
            border: 1px solid rgba(99, 102, 241, 0.3);
            border-radius: 20px;
            font-size: 12px;
            color: #a5b4fc;
            font-weight: 500;
        }}

        /* KPI Cards */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 28px;
        }}

        .kpi-card {{
            padding: 24px;
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,0.08);
            backdrop-filter: blur(10px);
            text-align: center;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}

        .kpi-card:hover {{
            transform: translateY(-4px);
            box-shadow: 0 12px 40px rgba(0,0,0,0.3);
        }}

        .kpi-card .count {{
            font-size: 42px;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 8px;
        }}

        .kpi-card .label {{
            font-size: 13px;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .kpi-card.severe {{
            background: linear-gradient(135deg, rgba(239, 68, 68, 0.15), rgba(185, 28, 28, 0.1));
            border-color: rgba(239, 68, 68, 0.25);
        }}
        .kpi-card.severe .count {{ color: #fca5a5; }}
        .kpi-card.severe .label {{ color: #f87171; }}

        .kpi-card.moderate {{
            background: linear-gradient(135deg, rgba(251, 146, 60, 0.15), rgba(234, 88, 12, 0.1));
            border-color: rgba(251, 146, 60, 0.25);
        }}
        .kpi-card.moderate .count {{ color: #fdba74; }}
        .kpi-card.moderate .label {{ color: #fb923c; }}

        .kpi-card.mild {{
            background: linear-gradient(135deg, rgba(250, 204, 21, 0.15), rgba(202, 138, 4, 0.1));
            border-color: rgba(250, 204, 21, 0.25);
        }}
        .kpi-card.mild .count {{ color: #fde68a; }}
        .kpi-card.mild .label {{ color: #facc15; }}

        .kpi-card.normal {{
            background: linear-gradient(135deg, rgba(34, 197, 94, 0.15), rgba(22, 163, 74, 0.1));
            border-color: rgba(34, 197, 94, 0.25);
        }}
        .kpi-card.normal .count {{ color: #86efac; }}
        .kpi-card.normal .label {{ color: #4ade80; }}

        .kpi-card.total {{
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(79, 70, 229, 0.1));
            border-color: rgba(99, 102, 241, 0.25);
        }}
        .kpi-card.total .count {{ color: #a5b4fc; }}
        .kpi-card.total .label {{ color: #818cf8; }}

        /* Charts Row */
        .charts-row {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 28px;
        }}

        .chart-card {{
            background: rgba(30, 30, 60, 0.6);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 24px;
            backdrop-filter: blur(10px);
        }}

        .chart-card h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #c4b5fd;
            margin-bottom: 16px;
        }}

        .chart-container {{
            position: relative;
            height: 300px;
        }}

        /* Table Section */
        .table-section {{
            background: rgba(30, 30, 60, 0.6);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 24px;
            backdrop-filter: blur(10px);
        }}

        .table-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
            flex-wrap: wrap;
            gap: 12px;
        }}

        .table-header h3 {{
            font-size: 16px;
            font-weight: 600;
            color: #c4b5fd;
        }}

        .table-controls {{
            display: flex;
            gap: 10px;
            align-items: center;
        }}

        .search-box {{
            padding: 8px 14px;
            border-radius: 10px;
            border: 1px solid rgba(255,255,255,0.12);
            background: rgba(255,255,255,0.05);
            color: #e0e0e0;
            font-family: 'Inter', sans-serif;
            font-size: 13px;
            outline: none;
            width: 220px;
            transition: border-color 0.2s;
        }}

        .search-box:focus {{
            border-color: rgba(139, 92, 246, 0.5);
        }}

        .filter-btn {{
            padding: 7px 14px;
            border-radius: 8px;
            border: 1px solid rgba(255,255,255,0.12);
            background: rgba(255,255,255,0.05);
            color: #94a3b8;
            font-family: 'Inter', sans-serif;
            font-size: 12px;
            cursor: pointer;
            transition: all 0.2s;
            font-weight: 500;
        }}

        .filter-btn:hover, .filter-btn.active {{
            background: rgba(99, 102, 241, 0.2);
            border-color: rgba(99, 102, 241, 0.4);
            color: #a5b4fc;
        }}

        .data-table {{
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
        }}

        .data-table thead th {{
            padding: 12px 16px;
            text-align: left;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: #94a3b8;
            font-weight: 600;
            border-bottom: 1px solid rgba(255,255,255,0.08);
            position: sticky;
            top: 0;
            background: rgba(30, 30, 60, 0.95);
            cursor: pointer;
        }}

        .data-table thead th:hover {{
            color: #c4b5fd;
        }}

        .data-table tbody tr {{
            transition: background 0.15s;
        }}

        .data-table tbody tr:hover {{
            background: rgba(99, 102, 241, 0.08);
        }}

        .data-table tbody td {{
            padding: 10px 16px;
            font-size: 13px;
            border-bottom: 1px solid rgba(255,255,255,0.04);
        }}

        .classification-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.3px;
        }}

        .badge-severe {{
            background: rgba(239, 68, 68, 0.15);
            color: #fca5a5;
            border: 1px solid rgba(239, 68, 68, 0.3);
        }}

        .badge-moderate {{
            background: rgba(251, 146, 60, 0.15);
            color: #fdba74;
            border: 1px solid rgba(251, 146, 60, 0.3);
        }}

        .badge-mild {{
            background: rgba(250, 204, 21, 0.15);
            color: #fde68a;
            border: 1px solid rgba(250, 204, 21, 0.3);
        }}

        .badge-normal {{
            background: rgba(34, 197, 94, 0.15);
            color: #86efac;
            border: 1px solid rgba(34, 197, 94, 0.3);
        }}

        .table-wrapper {{
            max-height: 500px;
            overflow-y: auto;
            border-radius: 10px;
        }}

        .table-wrapper::-webkit-scrollbar {{
            width: 6px;
        }}
        .table-wrapper::-webkit-scrollbar-track {{
            background: transparent;
        }}
        .table-wrapper::-webkit-scrollbar-thumb {{
            background: rgba(139, 92, 246, 0.3);
            border-radius: 3px;
        }}

        .record-count {{
            font-size: 12px;
            color: #64748b;
            margin-top: 12px;
        }}

        @media (max-width: 768px) {{
            .charts-row {{ grid-template-columns: 1fr; }}
            .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
        }}
    </style>
</head>
<body>

<div class="header">
    <h1>CBC Classification Dashboard</h1>
    <p>WHO Hemoglobin Thresholds &mdash; Trueheme / SickleCert D10 Kit</p>
    <span class="badge">IISc Hematology Research &bull; {len(df)} Patients</span>
</div>

<div class="kpi-grid">
    <div class="kpi-card severe">
        <div class="count" id="kpi-severe">0</div>
        <div class="label">Severe Anemia</div>
    </div>
    <div class="kpi-card moderate">
        <div class="count" id="kpi-moderate">0</div>
        <div class="label">Moderate Anemia</div>
    </div>
    <div class="kpi-card mild">
        <div class="count" id="kpi-mild">0</div>
        <div class="label">Mild Anemia</div>
    </div>
    <div class="kpi-card normal">
        <div class="count" id="kpi-normal">0</div>
        <div class="label">Normal</div>
    </div>
    <div class="kpi-card total">
        <div class="count" id="kpi-total">0</div>
        <div class="label">Total Patients</div>
    </div>
</div>

<div class="charts-row">
    <div class="chart-card">
        <h3>Classification Distribution</h3>
        <div class="chart-container">
            <canvas id="doughnutChart"></canvas>
        </div>
    </div>
    <div class="chart-card">
        <h3>Hemoglobin Distribution</h3>
        <div class="chart-container">
            <canvas id="barChart"></canvas>
        </div>
    </div>
</div>

<div class="table-section">
    <div class="table-header">
        <h3>Patient Records</h3>
        <div class="table-controls">
            <input type="text" class="search-box" id="searchInput" placeholder="Search by name or ID...">
            <button class="filter-btn active" data-filter="All" onclick="filterTable('All', this)">All</button>
            <button class="filter-btn" data-filter="Severe Anemia" onclick="filterTable('Severe Anemia', this)">Severe</button>
            <button class="filter-btn" data-filter="Moderate Anemia" onclick="filterTable('Moderate Anemia', this)">Moderate</button>
            <button class="filter-btn" data-filter="Mild Anemia" onclick="filterTable('Mild Anemia', this)">Mild</button>
            <button class="filter-btn" data-filter="Normal" onclick="filterTable('Normal', this)">Normal</button>
        </div>
    </div>
    <div class="table-wrapper">
        <table class="data-table" id="dataTable">
            <thead>
                <tr>
                    <th onclick="sortTable(0)">#</th>
                    <th onclick="sortTable(1)">Patient ID</th>
                    <th onclick="sortTable(2)">Patient Name</th>
                    <th onclick="sortTable(3)">Hb Value (g/dL)</th>
                    <th onclick="sortTable(4)">Classification</th>
                </tr>
            </thead>
            <tbody id="tableBody"></tbody>
        </table>
    </div>
    <div class="record-count" id="recordCount"></div>
</div>

<script>
    const data = {records_json};
    const counts = {counts_json};
    let currentFilter = 'All';
    let currentSearch = '';
    let sortCol = -1;
    let sortAsc = true;

    // Badge class helper
    function getBadgeClass(cls) {{
        if (cls.includes('Severe')) return 'badge-severe';
        if (cls.includes('Moderate')) return 'badge-moderate';
        if (cls.includes('Mild')) return 'badge-mild';
        if (cls.includes('Normal')) return 'badge-normal';
        return '';
    }}

    // Animate KPI counters
    function animateCounter(id, target) {{
        const el = document.getElementById(id);
        let current = 0;
        const step = Math.max(1, Math.floor(target / 30));
        const interval = setInterval(() => {{
            current += step;
            if (current >= target) {{
                current = target;
                clearInterval(interval);
            }}
            el.textContent = current;
        }}, 30);
    }}

    // Initialize KPIs
    animateCounter('kpi-severe', counts['Severe Anemia'] || 0);
    animateCounter('kpi-moderate', counts['Moderate Anemia'] || 0);
    animateCounter('kpi-mild', counts['Mild Anemia'] || 0);
    animateCounter('kpi-normal', counts['Normal'] || 0);
    animateCounter('kpi-total', data.length);

    // Render table
    function renderTable() {{
        const tbody = document.getElementById('tableBody');
        let filtered = data.filter(r => {{
            const matchFilter = currentFilter === 'All' || r['Classification'] === currentFilter;
            const matchSearch = currentSearch === '' ||
                r['Patient Name'].toLowerCase().includes(currentSearch) ||
                String(r['Patient ID']).toLowerCase().includes(currentSearch);
            return matchFilter && matchSearch;
        }});

        if (sortCol >= 0) {{
            const keys = ['', 'Patient ID', 'Patient Name', 'Hb Value', 'Classification'];
            const key = keys[sortCol];
            if (key) {{
                filtered.sort((a, b) => {{
                    let va = a[key], vb = b[key];
                    if (typeof va === 'string') va = va.toLowerCase();
                    if (typeof vb === 'string') vb = vb.toLowerCase();
                    if (va < vb) return sortAsc ? -1 : 1;
                    if (va > vb) return sortAsc ? 1 : -1;
                    return 0;
                }});
            }}
        }}

        tbody.innerHTML = filtered.map((r, i) => `
            <tr>
                <td style="color:#64748b">${{i + 1}}</td>
                <td style="font-weight:500">${{r['Patient ID']}}</td>
                <td>${{r['Patient Name']}}</td>
                <td style="font-weight:600">${{r['Hb Value']}}</td>
                <td><span class="classification-badge ${{getBadgeClass(r['Classification'])}}">${{r['Classification']}}</span></td>
            </tr>
        `).join('');

        document.getElementById('recordCount').textContent = `Showing ${{filtered.length}} of ${{data.length}} records`;
    }}

    function filterTable(filter, btn) {{
        currentFilter = filter;
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        renderTable();
    }}

    function sortTable(col) {{
        if (sortCol === col) {{ sortAsc = !sortAsc; }}
        else {{ sortCol = col; sortAsc = true; }}
        renderTable();
    }}

    document.getElementById('searchInput').addEventListener('input', function() {{
        currentSearch = this.value.toLowerCase();
        renderTable();
    }});

    renderTable();

    // Doughnut Chart
    const doughnutCtx = document.getElementById('doughnutChart').getContext('2d');
    new Chart(doughnutCtx, {{
        type: 'doughnut',
        data: {{
            labels: ['Severe Anemia', 'Moderate Anemia', 'Mild Anemia', 'Normal'],
            datasets: [{{
                data: [
                    counts['Severe Anemia'] || 0,
                    counts['Moderate Anemia'] || 0,
                    counts['Mild Anemia'] || 0,
                    counts['Normal'] || 0
                ],
                backgroundColor: [
                    'rgba(239, 68, 68, 0.7)',
                    'rgba(251, 146, 60, 0.7)',
                    'rgba(250, 204, 21, 0.7)',
                    'rgba(34, 197, 94, 0.7)'
                ],
                borderColor: [
                    'rgba(239, 68, 68, 1)',
                    'rgba(251, 146, 60, 1)',
                    'rgba(250, 204, 21, 1)',
                    'rgba(34, 197, 94, 1)'
                ],
                borderWidth: 2,
                hoverOffset: 8
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            plugins: {{
                legend: {{
                    position: 'bottom',
                    labels: {{
                        color: '#94a3b8',
                        padding: 16,
                        usePointStyle: true,
                        pointStyleWidth: 10,
                        font: {{ family: 'Inter', size: 12 }}
                    }}
                }}
            }}
        }}
    }});

    // Bar Chart - Hb distribution histogram
    const hbValues = {hb_json};
    const bins = [0, 6, 8, 10, 11, 12, 13, 15, 22];
    const binLabels = ['<6', '6-8', '8-10', '10-11', '11-12', '12-13', '13-15', '>15'];
    const binCounts = new Array(binLabels.length).fill(0);
    const binColors = [
        'rgba(239, 68, 68, 0.7)',
        'rgba(239, 68, 68, 0.5)',
        'rgba(251, 146, 60, 0.7)',
        'rgba(251, 146, 60, 0.5)',
        'rgba(250, 204, 21, 0.7)',
        'rgba(250, 204, 21, 0.5)',
        'rgba(34, 197, 94, 0.6)',
        'rgba(34, 197, 94, 0.7)'
    ];

    hbValues.forEach(v => {{
        for (let i = 0; i < bins.length - 1; i++) {{
            if (v >= bins[i] && v < bins[i + 1]) {{
                binCounts[i]++;
                break;
            }}
        }}
        if (v >= bins[bins.length - 1]) binCounts[binCounts.length - 1]++;
    }});

    const barCtx = document.getElementById('barChart').getContext('2d');
    new Chart(barCtx, {{
        type: 'bar',
        data: {{
            labels: binLabels,
            datasets: [{{
                label: 'Patients',
                data: binCounts,
                backgroundColor: binColors,
                borderColor: binColors.map(c => c.replace('0.7', '1').replace('0.5', '0.8').replace('0.6', '0.9')),
                borderWidth: 1,
                borderRadius: 6,
                maxBarThickness: 50
            }}]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{
                legend: {{ display: false }},
            }},
            scales: {{
                x: {{
                    grid: {{ color: 'rgba(255,255,255,0.04)' }},
                    ticks: {{ color: '#94a3b8', font: {{ family: 'Inter', size: 11 }} }},
                    title: {{ display: true, text: 'Hb (g/dL)', color: '#64748b', font: {{ family: 'Inter' }} }}
                }},
                y: {{
                    grid: {{ color: 'rgba(255,255,255,0.04)' }},
                    ticks: {{ color: '#94a3b8', stepSize: 5, font: {{ family: 'Inter', size: 11 }} }},
                    title: {{ display: true, text: 'Count', color: '#64748b', font: {{ family: 'Inter' }} }}
                }}
            }}
        }}
    }});
</script>
</body>
</html>
"""

output_path = os.path.join(BASE_DIR, 'dashboard.html')
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"Dashboard generated: {output_path}")
