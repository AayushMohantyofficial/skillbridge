"""Reproducible diagnostics on hand-written English examples, not hiring data."""
from collections import Counter

from skillbridge.engine import requirements

# Each pair represents an independent sentence and expected canonical skills.
EXTRACTION = [
    ("Experience with ReactJS and Node.js.", {"React", "Node.js"}),
    ("Build RESTful APIs with Flask.", {"REST APIs", "Flask"}),
    ("We use C#, C++ and JavaScript.", {"C#", "C++", "JavaScript"}),
    ("Work in Java or Python.", {"Java", "Python"}),
    ("We deploy on K8s and use Postgres.", {"Kubernetes", "PostgreSQL"}),
    ("Use GitHub Actions to run pytest.", {"GitHub Actions", "Pytest"}),
    ("We work with HTML5, CSS3 and JS.", {"HTML", "CSS", "JavaScript"}),
    ("Go to the next page to apply.", set()),
    ("JavaScript only.", {"JavaScript"}),
    ("Learn the rest on the job.", set()),
    ("PostgreSQL, SQL and NoSQL.", {"PostgreSQL", "SQL", "NoSQL"}),
    ("You will build apps using Express and Vue.", {"Express.js", "Vue.js"}),
    ("Knowledge of Python3, pandas and NumPy.", {"Python", "Pandas", "NumPy"}),
    ("Azure DevOps and Git.", {"Azure", "Git"}),
    ("We have team lunches on Fridays.", set()),
    ("Go experience is helpful.", {"Go"}),
    ("Our stack includes Ruby on Rails and Redis.", {"Ruby", "Ruby on Rails", "Redis"}),
    ("Work with shell scripts on Linux.", {"Bash", "Linux"}),
    ("Experience in web accessibility using WCAG.", {"Accessibility"}),
    ("You will need a good grasp of distributed systems.", {"Distributed systems"}),
]

# No explicit headings or exact training sentences. Only the statistical fallback
# is evaluated here. A separate unit test checks the rule-based priority path.
PRIORITY = {
    "core": [
        "We build our services in Python", "You are confident writing SQL",
        "We need someone with strong knowledge of Java", "You should know Git",
        "Our engineers maintain React applications", "Use Docker for all new projects",
        "We depend on PostgreSQL", "We expect experience with Linux",
        "Write clean C++ code", "Strong understanding of algorithms",
    ],
    "preferred": [
        "Familiarity with Kotlin would be helpful", "It helps to know Redis",
        "We would love to see knowledge of Excel", "AWS experience is useful",
        "A background in NLP would be an advantage", "An understanding of Go is welcome",
        "Knowing Docker can help you stand out", "We appreciate exposure to Rust",
        "Extra points for experience in C", "Prior work with Java would be great",
    ],
}


def main():
    hits = false = misses = 0
    for line, truth in EXTRACTION:
        predicted = {s for r in requirements(line) for s in r["options"]}
        hits += len(predicted & truth)
        false += len(predicted - truth)
        misses += len(truth - predicted)
        if predicted != truth:
            print("Extraction difference:", line, "extra", sorted(predicted - truth),
                  "missed", sorted(truth - predicted))
    print(f"Skill mentions: TP={hits}, FP={false}, FN={misses}")
    print(f"Precision={hits/(hits+false):.1%} Recall={hits/(hits+misses):.1%} "
          f"F1={2*hits/(2*hits+false+misses):.1%}")
    matrix = Counter()
    for expected, lines in PRIORITY.items():
        for line in lines:
            row, = requirements(line)
            assert row["reason"] == "Text model"
            matrix[expected, row["rank"]] += 1
            if row["rank"] != expected:
                print("Priority difference:", line, "expected", expected)
    correct = sum(matrix[label, label] for label in PRIORITY)
    count = sum(matrix.values())
    print(f"Priority accuracy={correct}/{count} ({correct/count:.1%})")
    for label in PRIORITY:
        print("Actual", label, "->", {pred:matrix[label,pred] for pred in PRIORITY})


if __name__ == "__main__":
    main()
