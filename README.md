# 🔬 CBC Classification Pipeline

> **IISc Sickle Cell Diagnostic & Research Project**

A clinical hematology data-analysis pipeline that classifies patient CBC (Complete Blood Count) records using WHO-approved hemoglobin thresholds and correlates them with HPLC genotype diagnoses. Generates interactive HTML dashboards for clinical visualization and research.

---

## 📊 Dashboards

Open `index.html` in any browser to access the portal, or open individual dashboards directly:

| Dashboard | File | Description |
|---|---|---|
| **Main Overview** | `dashboard.html` | KPI cards, doughnut chart, Hb distribution, searchable patient table |
| **Age-Stratified** | `age_dashboard.html` | WHO age-specific thresholds, scatter plots, reclassification analysis |
| **Gender-Based** | `gender_dashboard.html` | Male vs Female Hb box plots, stacked severity bars |
| **Severity Buckets** | `bucket_dashboard.html` | Academic manuscript-style severity breakdown |
| **CBC × HPLC Correlation** | `IISc_Project_Dashboard.png` | 3-panel Matplotlib figure |

---

## Tech Stack

- **Python 3** — Pandas, NumPy, Matplotlib, openpyxl
- **Chart.js 4.x** — Interactive charts (CDN-hosted)
- **HTML/CSS** — Standalone dashboards, no build step required

---

## Clinical Classification Logic

### CBC — WHO Hemoglobin Thresholds

| Hb Range (g/dL) | Classification |
|---|---|
| < 8.0 | Severe Anemia |
| 8.0 – 10.9 | Moderate Anemia |
| 11.0 – 11.9 | Mild Anemia |
| 12.0 – 13.0 | Gender-dependent (Female → Normal, Male → Mild) |
| > 13.0 | Normal |

### HPLC — Genotype Classification (Relaxed Priority)

| Priority | Genotype | Criteria |
|---|---|---|
| 1 | Disease (SS) | S-window > 45% |
| 2 | Sickle-Thal | S-window > 0 AND A2 > 3.5% |
| 3 | Trait (AS) | S-window 5–45% OR AO 40–70% |
| 4 | Normal (AA) | S-window < 5% OR AO > 70% |

---

## Quick Start

### 1. Run Classification

```bash
# CBC-only classification (82 patients)
python classify_cbc.py

# Dual CBC + HPLC classification (77 patients)
python classify_merged.py
```

### 2. Generate Dashboards

```bash
python generate_dashboard.py           # → dashboard.html
python generate_age_dashboard.py       # → age_dashboard.html
python generate_gender_dashboard.py    # → gender_dashboard.html
python generate_bucket_dashboard.py    # → bucket_dashboard.html
python generate_correlation_dashboard.py  # → IISc_Project_Dashboard.png
```

### 3. Open Portal

Open `index.html` in your browser — it links to all dashboards.

---

## Deployment (Vercel)

This is a static site — deploy directly:

1. Push this folder to a GitHub repository
2. Import the repo in [Vercel](https://vercel.com)
3. Deploy with default settings (no build command needed)

> **Note:** The Python scripts are for data processing only. The deployed site consists of HTML + CSS + Chart.js (CDN). No server-side runtime required.

---

## Data Files

| File | Records | Purpose |
|---|---|---|
| `cbc.xlsx` | 82 | Raw CBC data (Patient ID, Name, Hb) |
| `CbMergedHP.xlsx` | 77 | Merged CBC + HPLC (AO, A2, S-window, F, AGE) |
| `cbc_classification_results.xlsx` | 82 | Output: CBC-only classification |
| `classification_results.xlsx` | 77 | Output: Dual CBC + HPLC classification |

---

## License

IISc Sickle Cell Diagnostic & Research Project — Internal Use
