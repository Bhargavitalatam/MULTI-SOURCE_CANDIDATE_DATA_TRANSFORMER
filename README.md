# Multi-Source Candidate Data Transformer

A robust, deterministic, and explainable data pipeline built for Eightfold. It ingests messy candidate records from multiple structured (CSV, JSON) and unstructured (TXT, PDF) sources, resolves field conflicts using source weight priorities, records detailed field-level provenance, and outputs schema-valid JSON that can be dynamically reshaped at runtime.

---

## 🌟 Key Features

1. **Multi-Source Ingestion:** Auto-detects and parses Recruiter CSV, ATS JSON exports, Recruiter free-text notes (.txt), and Resumes (txt/pdf).
2. **Strict Normalization:**
   - **Phones:** Standardized to **E.164** format.
   - **Dates:** Converted to **YYYY-MM** format (with smart mapping for 'Present').
   - **Countries:** Converted to **ISO-3166-1 alpha-2** standard.
   - **Skills:** Canonicalized to industry-standard casing (e.g. `js` &rarr; `JavaScript`).
3. **Deduplication & Union:** Resolves duplicates dynamically. Candidates matching by normalized email, phone, or name are merged into one canonical profile.
4. **Explainable Conflict Resolution:** Automatically selects values from sources with the highest reliability weight.
   - `ATS JSON`: **0.9**
   - `Recruiter CSV`: **0.7**
   - `Resume`: **0.5**
   - `Recruiter Notes`: **0.3**
5. **Detailed Provenance:** Retains a field-level diagnostic log showing which file sourced each value and which method was used.
6. **Dynamic Projection Layer:** Reshapes the output on-the-fly based on a runtime config JSON (supporting field subsets, remapping, nested arrays, custom normalizations, and missing value options).
7. **Local Web GUI:** A visual web-based cockpit to upload files, edit JSON config, run the transformation, and view visual audit trails of conflict resolution.

---

## 🛠️ Folder Structure

```
d:\Assignment\
├── data/                    # Meshed sample inputs
│   ├── recruiter_export.csv # CSV file
│   ├── ats_blob.json        # Semi-structured JSON
│   ├── recruiter_notes.txt  # Free-text interview logs
│   └── resume.txt           # Standard resume prose
├── output/                  # Transformer execution outputs
│   ├── default_output.json  # Raw merged canonical profiles
│   └── projected_output.json# Final projected output (config applied)
├── src/                     # Core python pipeline engine
│   ├── app/                 # Web GUI static assets
│   │   ├── index.html       # Web panel HTML
│   │   ├── styles.css       # Dark-mode styling
│   │   └── app.js           # GUI client js
│   ├── normalizers.py       # E.164, YYYY-MM, ISO-3166, skill normalization
│   ├── parsers.py           # Ingestion and Regex Text Extractors
│   ├── merger.py            # Deduplication, grouping, and conflict resolution
│   ├── projector.py         # Path evaluation, schemas, and on_missing options
│   └── server.py            # Dashboard server (uses python stdlib)
├── tests/                   # Extensive test suites
├── main.py                  # CLI Interface executable
├── generate_pdf.py          # Script compiling the design document PDF
├── config_example.json      # Sample custom schema configuration
└── README.md                # System documentation
```

---

## 🚀 How to Run the System

### 1. Requirements
Ensure Python 3.8+ is installed on your system. ReportLab is required to build the PDF. Install dependencies:
```bash
pip install reportlab pypdf
```

### 2. Run the CLI Pipeline
Ingest all sample files and output the default canonical database:
```bash
python main.py --inputs data/recruiter_export.csv data/ats_blob.json data/recruiter_notes.txt data/resume.txt data/sample.txt
```

Run with a custom projection schema configuration and save output to a file:
```bash
python main.py --inputs data/recruiter_export.csv data/ats_blob.json data/recruiter_notes.txt data/resume.txt data/sample.txt --config config_example.json --output output/projected_output.json
```

### 3. Launch the Local Web GUI Dashboard
Start the local server:
```bash
python src/server.py
```
Open your browser and navigate to: **[http://localhost:8000](http://localhost:8000)**. 
Here, you can dynamically check and uncheck file inputs, modify the runtime JSON configuration, hit "Execute", and inspect the Projected JSON output, the full Canonical DB, and the visual conflict audits.

### 4. Run Unit and Integration Tests
Execute 15 automated tests covering parsing, normalization, merging, and projections:
```bash
python -m unittest discover -s tests
```

---

## 📄 Generating the Technical Design PDF
To regenerate or customize the one-page design document PDF (`Bhargavi_talatambhargavi@gmail.com_Eightfold.pdf`), run the helper script:
```bash
python generate_pdf.py --name "Bhargavi" --email "talatambhargavi@gmail.com"
```
This script enforces a precise, single-page page budget to fulfill the one-pager constraint of Step 1.
