# CONTEXT_SUMMARY — CBC Classification Pipeline
> **Last updated:** 2026-03-03 | **Project:** IISc Sickle Cell Diagnostic & Research

---

## What This Project Does

A clinical hematology data-analysis pipeline that:
1. **Classifies** ~82 patient CBC records using WHO hemoglobin thresholds (Severe/Moderate/Mild/Normal anemia)
2. **Correlates** CBC classifications with HPLC genotype diagnoses (Normal AA / Trait AS / Sickle-Thal / Disease SS)
3. **Generates** interactive HTML dashboards for clinical visualization and research

## Data Sources

| File | Records | Contents |
|---|---|---|
| `cbc.xlsx` | 82 patients | Raw CBC data (Injection_ID, Patient Name, Hb) |
| `CbMergedHP.xlsx` | 77 patients | Merged CBC + HPLC (adds AO, A2, S-window, F, AGE columns) |

## Classification Logic

### CBC (Hemoglobin) — WHO Thresholds
- `Hb < 8.0` → Severe Anemia
- `8.0 ≤ Hb ≤ 10.9` → Moderate Anemia
- `11.0 ≤ Hb ≤ 11.9` → Mild Anemia
- `12.0 ≤ Hb ≤ 13.0` → Gender-dependent (Female=Normal, Male=Mild)
- `Hb > 13.0` → Normal

### HPLC (Genotype) — Relaxed Priority Rules
1. S-window > 45 → Disease (SS)
2. S-window > 0 AND A2 > 3.5 → Sickle-Thal
3. S-window 5–45 OR AO 40–70 → Trait (AS)
4. S-window < 5 OR AO > 70 → Normal (AA)
5. Fallback → Indeterminate

## Key Files Quick Reference

| Purpose | File(s) |
|---|---|
| CBC classification engine | `classify_cbc.py` |
| Dual CBC+HPLC classification | `classify_merged.py` |
| Main interactive dashboard | `generate_dashboard.py` → `dashboard.html` |
| Age-stratified analysis | `generate_age_dashboard.py` → `age_dashboard.html` |
| Gender-stratified analysis | `generate_gender_dashboard.py` → `gender_dashboard.html` |
| Severity buckets (academic) | `generate_bucket_dashboard.py` → `bucket_dashboard.html` |
| CBC×HPLC correlation figure | `generate_correlation_dashboard.py` → `IISc_Project_Dashboard.png` |
| Data inspection utilities | `inspect_data.py`, `inspect_merged.py`, `inspect_age.py` |

## Tech Stack
- **Python 3** (Pandas, NumPy, Matplotlib, openpyxl)
- **Chart.js 4.x** (interactive HTML dashboards)
- **Google Fonts** (Inter for dashboards, Georgia for academic style)

## Gender Inference
Gender is inferred from curated Indian name lists (FEMALE_NAMES / MALE_NAMES sets). Names not in either list are flagged as "ambiguous" / "manual review required". Lists are currently **duplicated** across multiple files.

## Known Issues & Technical Debt
1. **No version control** — initialize a git repo
2. **Hardcoded absolute paths** — all scripts reference `c:\Users\dell\Desktop\CBC classification\`
3. **No `requirements.txt`** — dependencies undocumented
4. **Duplicated code** — gender name lists repeated in 4+ files; should be extracted to a shared module
5. **No automated tests** — classification logic is untested

## Related Work (Other Projects)
- **ML Pipeline**: Supervised learning for HPLC classification (SMOTE, feature engineering) — in separate project
- **Flask + Ollama App**: LLM-powered interface using Llama 3.2 — in separate `app.py`
