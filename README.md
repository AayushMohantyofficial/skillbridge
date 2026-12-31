# SkillBridge

**Which skill should I practise this weekend?** SkillBridge compares one résumé with up to three software job descriptions, shows the evidence for each match, and turns gaps into a week-by-week project plan.

![SkillBridge example report showing 8 of 12 requirements covered for a backend internship](docs/overview.png)

## Try it in a minute

Use Python 3.11 or newer. On Windows, extract the download and double-click **Start-SkillBridge.cmd**. Keep the console open. The packaged copy includes a verified PDF wheel for offline installation into a local virtual environment.

From a Git clone on any platform, the core app needs only Python.

```sh
python -m skillbridge --open
```

The dashboard normally opens at [127.0.0.1:8765](http://127.0.0.1:8765/). The console prints the actual address. Press Ctrl+C to stop. For another port use `python -m skillbridge --port 8787 --open`.

### Optional PDF support from source

On Windows in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m skillbridge --open
```

On macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.txt
.venv/bin/python -m skillbridge --open
```

The text, Markdown and DOCX features work without pip. PDF extraction uses [pypdf](https://pypi.org/project/pypdf/7.4.2/). The release archive contains the unmodified wheel with its original license. Git ignores the wheel and virtual environment.

## Walk through the example

1. Open the sample **Backend Developer Intern** overview. The fictional applicant covers 8 of 12 requirements. Expand **Flask or Django** to see why Flask satisfies that choice.
2. Filter to **Gaps**. Docker and PostgreSQL are core requirements. Redis and CI/CD appear under preferred qualifications.
3. Open **Learning plan**. Four exercises take an estimated 18 hours. Change the weekly budget from six to four hours and the schedule grows from three weeks to five. Check off an exercise to mark progress across roles.
4. Choose **Compare roles**. Docker is useful for the backend and frontend examples. PostgreSQL overlaps with data analysis.
5. Select **Edit inputs**. In this fictional example, add “Packaged the API using Docker.” to the résumé. Rerun and compare the evidence. Only add work you actually did to a real résumé.
6. Select **New analysis** for your own documents. You can type or paste text, or import a trusted TXT, MD, DOCX or selectable-text PDF. Review extracted text before submitting. Export your report before refreshing.

[Learning plan preview](docs/plan.png) · [Role comparison preview](docs/compare.png) · [Engineering notes and interview exercises](docs/engineering.md)

## How the analysis works

- **Extraction** normalizes Unicode, splits statements and matches a catalogue of 100 skills with aliases. Longest-first matching distinguishes C, C#, C++, Java and JavaScript. Common negations are filtered.
- **Evidence** pairs a job sentence with the first matching résumé sentence. Alternatives such as Flask or Django share one requirement. A few documented relationships support broader matches, e.g. REST APIs imply APIs.
- **Priority** uses explicit wording and section headings first. For other statements, a small local classifier normalizes skill names and compares word and phrase TF-IDF vectors with 40 labelled examples. Three nearest neighbours vote using squared cosine similarity. Each row shows where its priority came from.
- **Coverage** is the rounded share of detected requirements with evidence. A gap means the app did not find a mention. It does not establish proficiency or predict hiring decisions.
- **Scheduling** puts core gaps first, preserves posting order within each tier, and divides estimated practice hours by the user's weekly budget. For an unmatched alternative it suggests the first option.

## Quality checks

```sh
python -m unittest discover -v
python evaluate.py
node --check skillbridge/web/app.js
```

Node is needed only for the last syntax check. The included GitHub Actions workflow runs the test suite on Ubuntu and Windows with Python 3.11 and 3.14. Use the Python interpreter with pypdf installed to include the PDF test.

The evaluation script prints every discrepancy. Results below come from small, hand-authored English fixtures. They measure those examples only.

| Diagnostic | Sample | Result |
| --- | --- | --- |
| Skill extraction | 20 sentences, 35 expected labels | 32 found, 0 extra, 3 missed |
| Micro F1 | Same extraction fixture | 95.5% |
| Priority classifier without heading rules | 10 core and 10 preferred statements | 19/20 correct |

Known misses include bare “Express”, “Ruby on Rails” as a separate framework and “distributed systems”. The classifier interpreted “Use Docker for all new projects” as preferred. These are good starting points for improving the next version. Real postings can include unfamiliar spelling, complex alternatives, false positives and inconsistent headings.

## Privacy and limitations

The Python process runs on loopback. The app uses no external model, API key, CDN, tracking code or cloud database. Inputs stay in working memory during analysis. Refreshing restores the sample. Exercise progress resets on reanalysis. An exported file can contain private résumé excerpts. Keep it out of version control.

This is a personal development app. Use trusted documents only, keep the service local and avoid exposing it as a public file upload endpoint. Import limits are 3 MB, 40,000 résumé characters and 12 PDF pages. Scanned PDF files need OCR elsewhere. Columns, headers and tables can affect reading order. The classifier and catalogue focus on English software roles.

## Project layout

| File | Responsibility |
| --- | --- |
| `skillbridge/engine.py` | Matching, aliases, alternatives, input constraints |
| `skillbridge/model.py` | Labelled data, vectorization and priority classifier |
| `skillbridge/skills.psv` | Canonical skill, aliases, hours and project exercise |
| `skillbridge/documents.py` | In-memory text, Word and PDF parsing |
| `skillbridge/server.py` | Local HTTP API and static asset allowlist |
| `skillbridge/web/` | HTML, CSS, JavaScript, original SVG artwork and fictional examples |
| `tests/` | Engine, document and API tests |
| `evaluate.py` | Reproducible extraction and priority diagnostics |
