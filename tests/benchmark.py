from html import escape
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def evaluate() -> dict:
    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    result = {"total": len(cases), "answerable": 0, "correct_with_source": 0,
              "unanswerable": 0, "correct_abstentions": 0, "mistakes": []}
    with TestClient(create_app()) as client:
        for case in cases:
            response = client.post("/ask", json={"question": case["question"]})
            response.raise_for_status()
            actual = response.json()
            if case["section"] is None:
                result["unanswerable"] += 1
                correct = actual["status"] == "not_found" and not actual["sources"]
                result["correct_abstentions"] += int(correct)
            else:
                result["answerable"] += 1
                correct = False
                if actual["status"] == "answered" and actual["sources"]:
                    source = actual["sources"][0]
                    url, _, anchor = source["url"].partition("#")
                    page = client.get(url)
                    correct = (case["answer"].casefold() in actual["answer"].casefold()
                               and source["section"] == anchor == case["section"]
                               and page.status_code == 200 and f'id="{anchor}"' in page.text
                               and escape(source["excerpt"]) in page.text)
                result["correct_with_source"] += int(correct)
            if not correct:
                result["mistakes"].append({"id": case["id"], "actual": actual})
    return result


if __name__ == "__main__":
    report = evaluate()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["correct_with_source"] < 40 or report["correct_abstentions"] != report["unanswerable"]:
        raise SystemExit(1)
