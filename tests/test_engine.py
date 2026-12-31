import json
import unittest
from pathlib import Path

from skillbridge.engine import analyze, compare, CATALOG, requirements
from skillbridge.model import PriorityModel


class EngineTests(unittest.TestCase):
    def test_demo(self):
        path = Path(__file__).parents[1] / "skillbridge/web/example.json"
        reports = compare(json.loads(path.read_text(encoding="utf-8")))["reports"]
        self.assertEqual([r["coverage"] for r in reports], [67, 60, 44])
        self.assertEqual(reports[0]["matched"], 8)
        self.assertEqual([s["name"] for s in reports[0]["skills"][:2]], ["Docker", "PostgreSQL"])

    def test_distinct_languages(self):
        self.assertEqual(analyze("JavaScript and C++", "Java, C and C#")["matched"], 0)
        self.assertEqual(analyze("C#", "C#")["matched"], 1)
        self.assertEqual(analyze("JavaScript", "JavaScript and Java")["coverage"], 50)

    def test_each_skill_can_be_recognized(self):
        for name, task in CATALOG.items():
            with self.subTest(name=name):
                self.assertEqual(requirements(name)[0]["options"], [name])
                self.assertTrue(task["hours"] > 0 and task["exercise"])

    def test_aliases_deduplicate(self):
        r = analyze("Used Postgres and k8s", "PostgreSQL, Postgres and Kubernetes")
        self.assertEqual((r["matched"], r["total"]), (2, 2))

    def test_evidence(self):
        r = analyze("Built a tool.\nDeployed with Docker.", "Package with Docker.")
        self.assertEqual(r["skills"][0]["evidence"], "Deployed with Docker.")
        self.assertEqual(r["skills"][0]["job"], "Package with Docker.")

    def test_or(self):
        r = analyze("Django", "Flask or Django")
        self.assertEqual((r["total"], r["matched"]), (1, 1))
        self.assertEqual(r["skills"][0]["focus"], "Django")
        self.assertEqual(analyze("Ruby", "One of Python, Java, or Ruby")["coverage"], 100)

    def test_negated_or_hypothetical(self):
        r = analyze("No experience with Go or Java. Want to learn Python.", "Java, Go, Python")
        self.assertEqual(r["matched"], 0)

    def test_false_positives(self):
        self.assertFalse(requirements("Go to the rest of https://github.com/python"))
        self.assertFalse(requirements("Benefits:\nFree Java classes"))
        self.assertEqual(analyze("GitHub", "Git")["coverage"], 0)

    def test_headings_and_priority(self):
        rows = requirements("Nice to have:\nAWS\nRedis\nRequirements:\nAWS\nLinux")
        self.assertEqual([r["rank"] for r in rows], ["core", "preferred", "core"])
        self.assertEqual(requirements("Docker not required")[0]["rank"], "preferred")

    def test_model(self):
        self.assertEqual(requirements("We would love to see SQL")[0]["rank"], "preferred")
        self.assertEqual(requirements("We need someone comfortable with SQL")[0]["rank"], "core")
        self.assertEqual(PriorityModel().predict("xyz"), "core")

    def test_no_detected_requirements(self):
        with self.assertRaises(ValueError):
            analyze("Python", "Friendly company looking for a curious person")

    def test_validation(self):
        job = {"title": "Intern", "description": "Python"}
        for invalid in (None, {}, [], {"resume":" ","jobs":[job]},
                        {"resume":"A","jobs":[job]*4}, {"resume":"A","jobs":[{}]},
                        {"resume":"x"*40001,"jobs":[job]}):
            with self.assertRaises(ValueError):
                compare(invalid)

    def test_transferable_skills(self):
        self.assertEqual(analyze("REST APIs and unit tests", "APIs and testing")["matched"], 2)
        self.assertEqual(analyze("Data structures; Algorithms", "DSA")["matched"], 1)
        self.assertEqual(analyze("Testing", "Unit testing")["matched"], 0)
