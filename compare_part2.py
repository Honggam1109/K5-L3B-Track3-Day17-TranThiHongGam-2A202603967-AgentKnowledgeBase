"""Checkpoint 2 helper: do gold pages reach the top-6 with fixed vs heading chunks? (no LLM, not submitted)

    python compare_part2.py
"""
from kb.benchmark import load_questions
from kb.retriever import get_retriever

STRATEGIES = ("fixed", "heading")
questions = [q for q in load_questions() if q["gold_pages"]]
complete = dict.fromkeys(STRATEGIES, 0)

for q in questions:
    print(f"\n{q['id']} [{q['type']}] {q['question']}")
    print("  gold   :", ", ".join(q["gold_pages"]))
    for s in STRATEGIES:
        found = {hit["slug"] for hit in get_retriever(s).search(q["question"], 6)}
        missing = [g for g in q["gold_pages"] if g not in found]
        complete[s] += not missing
        print(f"  {s:7s}:", "all gold pages in top-6" if not missing else "MISSING " + ", ".join(missing))

print()
for s in STRATEGIES:
    print(f"{s:7s}: {complete[s]}/{len(questions)} questions have all gold pages in top-6")
