from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from math import log
from pathlib import Path
import re

from qdrant_client import QdrantClient, models


STOP = set("как каков какова какой какая какие какое сколько где когда чем через ли для при по после за к в из и с до на есть или требуется система".split())
ALIASES = {"ждет": "ожид", "ждем": "ожид", "зани": "разм", "сохр": "хран", "бэка": "резе"}
HEADING = re.compile(r"^## ([A-Z]+-\d+) (.+)$", re.MULTILINE)


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-zа-я]+(?:-\d+)?", text.casefold().replace("ё", "е"))
    stems = [word[:4] if re.match(r"[а-я]", word) else word for word in words
             if len(word) > 1 and word not in STOP]
    return [ALIASES.get(stem, stem) for stem in stems]


@dataclass(frozen=True)
class Passage:
    document: str
    section: str
    title: str
    text: str


def read_passages(directory: Path) -> list[Passage]:
    passages = []
    for path in sorted(directory.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        headings = list(HEADING.finditer(content))
        for index, heading in enumerate(headings):
            end = headings[index + 1].start() if index + 1 < len(headings) else len(content)
            section, title = heading.groups()
            for line in content[heading.end():end].splitlines():
                if line.startswith("- "):
                    passages.append(Passage(path.stem, section.lower(), title, line[2:].strip()))
    if not passages:
        raise ValueError("The documentation corpus has no passages")
    return passages


class Index:
    def __init__(self, passages: list[Passage], client: QdrantClient):
        self.passages = passages
        self.client = client
        terms = [tokens(passage.text) for passage in passages]
        frequency = Counter(term for document in terms for term in set(document))
        self.vocab = sorted(frequency)
        self.idf = {term: 1 + log((1 + len(terms)) / (1 + count)) for term, count in frequency.items()}
        fingerprint = sha256(repr(passages).encode()).hexdigest()[:16]
        self.collection = f"technical-docs-{fingerprint}"
        if not client.collection_exists(self.collection):
            client.create_collection(self.collection, vectors_config=models.VectorParams(
                size=len(self.vocab), distance=models.Distance.COSINE))
        client.upsert(self.collection, wait=True, points=[
            models.PointStruct(id=index, vector=self.vector(document))
            for index, document in enumerate(terms)
        ])

    def vector(self, words: list[str]) -> list[float]:
        counts = Counter(words)
        return [counts[word] * self.idf[word] for word in self.vocab]

    def search(self, question: str) -> tuple[Passage, float] | None:
        words = tokens(question)
        query_terms = set(words)
        vector = self.vector(words)
        if not any(vector):
            return None
        results = self.client.query_points(self.collection, query=vector, limit=1).points
        if not results:
            return None
        hit = results[0]
        passage = self.passages[int(hit.id)]
        overlap = len(query_terms & set(tokens(passage.text)))
        if hit.score < 0.24 or overlap < 2 or overlap / len(query_terms) < 0.42:
            return None
        return passage, float(hit.score)
