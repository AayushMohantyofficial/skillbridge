"""Recognize skills, preserve source evidence and attach practical exercises."""
import re
import unicodedata
from pathlib import Path
from .model import PriorityModel

MODEL = PriorityModel()
CATALOG = {}
ALIASES = {}
for row in Path(__file__).with_name("skills.psv").read_text(encoding="utf-8").splitlines():
    name, variants, hours, exercise = row.split("|")
    CATALOG[name] = {"hours": int(hours), "exercise": exercise}
    for alias in [name, *variants.split(",")]:
        if alias:
            ALIASES[alias.casefold()] = name

# Longest-first matching prevents GitHub Actions from being counted as GitHub.
PATTERN = re.compile(r"(?<![\w+#])(?:" + "|".join(
    re.escape(alias) for alias in sorted(ALIASES, key=len, reverse=True)
) + r")(?![\w+#])", re.I)
PREFERRED = re.compile(r"\b(?:nice[- ]to[- ]have|optional|bonus|preferred|a plus|not (?:strictly )?required|desirable|good to have)\b", re.I)
CORE = re.compile(r"\b(?:must|mandatory|essential|required|minimum|need to)\b", re.I)
NEGATIVE = re.compile(r"\b(?:no(?: prior)?(?: experience (?:in|with))?|never (?:used|worked with)|without|not (?:familiar with|proficient in|using)|want to learn|planning to learn|interested in learning)\s+(?:any )?$", re.I)
HEADINGS = {
    "core": {"requirements", "required skills", "required", "must have", "must haves",
             "essential skills", "minimum qualifications", "what you need", "qualifications", "must-have"},
    "preferred": {"preferred", "nice to have", "preferred skills", "preferred qualifications",
                  "optional", "bonus", "bonus skills", "nice-to-have", "good to have", "nice to haves"},
    "skip": {"perks", "benefits", "what we offer", "about us", "compensation", "employee benefits"},
    "neutral": {"responsibilities", "what you will do", "the role", "your role", "skills", "tech stack"},
}


def clauses(text):
    section = "neutral"
    for line in re.split(r"[\r\n•;]+|(?<=[.!?])\s+", unicodedata.normalize("NFKC", text)):
        line = " ".join(line.lstrip(" \t-*#").rstrip(" \t-*").split())
        head, colon, rest = line.partition(":")
        key = head.strip().casefold()
        found = next((k for k, vals in HEADINGS.items() if key in vals), None)
        if found:
            section = found
            line = rest.strip() if colon else ""
        if line:
            yield section, line


def mentions(line):
    last_negated = None
    for m in PATTERN.finditer(line):
        surface = m.group()
        # Short ambiguous names need their conventional case.
        if surface.casefold() in {"go", "c", "ts", "rag"} and surface not in {"Go", "C", "TS", "RAG"}:
            continue
        if surface == "Go" and re.match(r"\s+(?:to|through|ahead|beyond|live|for)\b", line[m.end():], re.I):
            continue
        if re.search(r"(?:https?://|www\.)\S*$", line[:m.start()], re.I):
            continue
        if surface.casefold() == "rest" and surface != "REST" and not re.match(
                r" (?:endpoints?|architecture|interfaces?)\b", line[m.end():], re.I):
            continue
        if (NEGATIVE.search(line[:m.start()]) or
                (last_negated is not None and re.fullmatch(
                    r"[\s,]*(?:or|and|nor)?\s*", line[last_negated:m.start()], re.I))):
            last_negated = m.end()
            continue
        last_negated = None
        yield m, ALIASES[surface.casefold()]


def priority(section, line):
    if PREFERRED.search(line):
        return "preferred", "Explicit wording"
    if CORE.search(line):
        return "core", "Explicit wording"
    if section in {"core", "preferred"}:
        return section, "Section heading"
    return MODEL.predict(PATTERN.sub("tech", line)), "Text model"


def requirements(job):
    result = {}
    for section, line in clauses(job):
        if section == "skip":
            continue
        for part in re.split(r",\s*(?=(?:but |while )?(?:optional|preferred|bonus|required|must.have)\b)|\s+(?:but|while|whereas)\s+", line, flags=re.I):
            rank, source = priority(section, part)
            groups = []
            end = 0
            for m, name in mentions(part):
                if groups and re.fullmatch(r"\s*,?\s*(?:or|and/or)\s*", part[end:m.start()], re.I):
                    groups[-1].append(name)
                else:
                    groups.append([name])
                end = m.end()
            # Handle a list explicitly introduced as alternatives.
            if len(groups) > 1 and re.search(r"\b(?:one of|either)\b", part, re.I):
                if re.search(r"\bor\b", part, re.I) and not re.search(r"\band\b", part, re.I):
                    groups = [[skill for group in groups for skill in group]]
            for names in groups:
                key = tuple(sorted(set(names)))
                if key not in result or (rank == "core" and result[key]["rank"] == "preferred"):
                    result[key] = dict(options=list(dict.fromkeys(names)), rank=rank,
                                       job=part.strip(), reason=source)
    return list(result.values())


def analyze(resume, job):
    evidence = {}
    for _, line in clauses(resume):
        for _, skill in mentions(line):
            evidence.setdefault(skill, line)
    # A compound DSA mention can support either component, and vice versa.
    if "DSA" in evidence:
        for name in ("Data structures", "Algorithms"):
            evidence.setdefault(name, evidence["DSA"])
    elif "Data structures" in evidence and "Algorithms" in evidence:
        evidence["DSA"] = " / ".join(dict.fromkeys([evidence["Data structures"], evidence["Algorithms"]]))
    if "REST APIs" in evidence:
        evidence.setdefault("APIs", evidence["REST APIs"])
    if "Unit testing" in evidence:
        evidence.setdefault("Testing", evidence["Unit testing"])
    rows = requirements(job)
    if not rows:
        raise ValueError("No supported skills found. Include the technical requirements from the job post.")
    for row in rows:
        choices = row["options"]
        picked = next((s for s in choices if s in evidence), choices[0])
        row.update(name=" or ".join(choices), focus=picked, evidence=evidence.get(picked),
                   **CATALOG[picked])
    rows.sort(key=lambda r: (bool(r["evidence"]), r["rank"] != "core"))
    matched = sum(bool(r["evidence"]) for r in rows)
    return {"skills": rows, "total": len(rows), "matched": matched,
            "coverage": round(100 * matched / len(rows)), "gaps": len(rows) - matched}


def compare(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    resume, jobs = data.get("resume"), data.get("jobs")
    if not isinstance(resume, str) or not resume.strip() or len(resume) > 40000:
        raise ValueError("Add a résumé of up to 40,000 characters.")
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 3:
        raise ValueError("Add one to three roles.")
    reports = []
    for job in jobs:
        if not isinstance(job, dict):
            raise ValueError("Each role needs a title and a description.")
        title, body = job.get("title"), job.get("description")
        if not isinstance(title, str) or not title.strip() or len(title) > 80:
            raise ValueError("Each job needs a title of up to 80 characters.")
        if not isinstance(body, str) or not body.strip() or len(body) > 20000:
            raise ValueError("Add a job description of up to 20,000 characters per role.")
        try:
            reports.append({"title": title.strip(), **analyze(resume, body)})
        except ValueError as exc:
            raise ValueError(f"{title.strip()} — {exc}") from exc
    return {"reports": reports, "catalogSize": len(CATALOG)}
