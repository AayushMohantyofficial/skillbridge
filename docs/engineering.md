# Engineering notes

## Request flow

```mermaid
flowchart TD
    UI[Browser] -->|Document| Extract[In-memory extractor]
    Extract -->|Editable text| UI
    UI -->|Résumé and roles| API[Local analysis API]
    API --> Skills[Catalogue and alias matching]
    Skills --> Rules[Headings and wording]
    Rules -->|Ambiguous| Model[TF-IDF classifier]
    Model --> Report[Evidence and priority]
    Rules -->|Explicit| Report
    Report --> UI
```

The browser controls the study schedule. Changing pace and marking exercises complete involves no additional upload. The server validates each analysis independently. This avoids a database of private documents and means the user must export results before closing.

## API

Use the port printed at startup. Send UTF-8 JSON to `POST /api/analyze`. Each job needs a title of at most 80 characters and a description of at most 20,000 characters. A single request accepts one to three jobs.

```json
{
  "resume": "Created a Python API using Flask.",
  "jobs": [
    {
      "title": "Platform intern",
      "description": "Required: Python and Docker. Preferred: Flask or Django."
    }
  ]
}
```

The first report should contain two matches out of three. Each skill includes the source clause, matched evidence or null, accepted options, chosen focus, priority, reason, hours and exercise. All have equal coverage weight. The model affects study order only.

`GET /api/health` returns `{"status":"ok"}`. For `POST /api/extract`, send the raw document body with `Content-Type: application/octet-stream` and `X-File-Type` set to `pdf`, `docx`, `md` or `txt`. The response contains a `text` field. The UI displays that text for review before analysis.

The API rejects cross-origin browser requests, unsupported media types, malformed JSON, oversized payloads and job posts with no detected requirements. It never treats an uploaded filename as a filesystem path.

## Decisions worth discussing

**Why combine rules and machine learning?** An explicit “Preferred qualifications” heading carries stronger evidence than word similarity. The classifier helps with sentences such as “We would love to see experience with Redis.” You can inspect both the training examples and the final reason.

**Why normalize skill names?** Replacing names with the same token lets a sentence about Java be compared with a sentence about Python. The model looks at the surrounding language. It uses words and adjacent word pairs and backs off to core when the closest similarity is below 0.32. This threshold is a heuristic.

**Where can this fail?** The first mention may be a weak skill list. A name can be ambiguous. Multiple distinct requirements in a single sentence may have different priorities. Some job listings describe the company stack without expecting prior experience. A missing keyword cannot establish a lack of ability.

**How would you test generalization?** Gather job descriptions with permission, separate organizations across train and test splits, ask two people to annotate independently, and publish only de-identified aggregate results. Compare the model with an always-core baseline and a rules-only approach. Keep a final evaluation set untouched while tuning.

## Exercises for the maintainer

1. Reproduce the missing Express.js label using `python evaluate.py`. Write both a positive test and a negative one for “express your ideas”. Decide if a case-sensitive alias helps.
2. Give users a manual priority override. Check that ordering and export update and coverage stays constant.
3. Measure the effect of adding an evidence-quality label. Distinguish project examples from skill-list mentions without inferring skill level.
4. Add a test covering a PDF with two columns. Document the difference between extracted reading order and visual order.

## Before sharing on GitHub

Keep the example fictional. Review `git status --short`, run the suite, and inspect staged changes. Only include code, tests, documentation, workflow files and sample screenshots. Keep personal documents, report exports, virtual environments and offline packages private. Use your own Git identity and review any generated code before publishing.
