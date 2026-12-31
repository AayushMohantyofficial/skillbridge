"""A tiny, inspectable text model. No pretrained weights or remote requests."""
from collections import Counter
from math import log, sqrt
import re

TRAINING = {
    "core": [
        "you will build services using tech", "the successful candidate knows tech",
        "we expect proficiency in tech", "we need someone comfortable with tech",
        "experience working with tech", "you should have experience using tech",
        "you bring strong knowledge of tech", "fluency with tech is essential",
        "our team uses tech every day", "hands on tech experience",
        "you must understand tech", "solid foundation in tech",
        "maintain tech applications", "we depend on tech in production",
        "be familiar with tech", "develop and test tech services",
        "proven expertise in tech", "tech is part of your daily work",
        "build and deploy with tech", "you are confident using tech",
    ],
    "preferred": [
        "tech would be an asset", "tech experience is a bonus",
        "we would love to see tech", "tech is a plus", "tech is helpful",
        "tech would be advantageous", "familiarity with tech is an advantage",
        "you will stand out with tech", "exposure to tech helps",
        "tech would be great", "extra points for tech", "tech is welcome",
        "knowledge of tech is desirable", "tech would be useful",
        "we also appreciate tech experience", "tech is nice to have",
        "tech is beneficial", "tech would be icing on the cake",
        "tech is a differentiator", "we value but do not require tech",
    ],
}


def tokens(sentence):
    words = re.findall(r"[a-z]+", sentence.lower())
    return Counter(words + [" ".join(pair) for pair in zip(words, words[1:])])


class PriorityModel:
    """TF-IDF weighted three-nearest-neighbours with a low-signal fallback."""

    def __init__(self, corpus=TRAINING):
        docs = [(label, tokens(line)) for label, lines in corpus.items() for line in lines]
        freq = Counter(word for _, doc in docs for word in doc)
        self.idf = {w: 1 + log((1 + len(docs)) / (1 + n)) for w, n in freq.items()}
        self.examples = [(label, self.vector(doc)) for label, doc in docs]

    def vector(self, counts):
        raw = {w: n * self.idf[w] for w, n in counts.items() if w in self.idf}
        norm = sqrt(sum(v * v for v in raw.values())) or 1
        return {w: value / norm for w, value in raw.items()}

    def predict(self, sentence):
        query = self.vector(tokens(sentence))
        scores = [(sum(v * query.get(w, 0) for w, v in doc.items()), label)
                  for label, doc in self.examples]
        votes = Counter()
        for score, label in sorted(scores, reverse=True)[:3]:
            votes[label] += score ** 2
        if max(scores)[0] < 0.32 or not votes["preferred"] > votes["core"]:
            return "core"
        return "preferred"
