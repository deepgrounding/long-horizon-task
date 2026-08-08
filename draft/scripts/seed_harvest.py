#!/usr/bin/env python3
"""Seed harvest for the long-horizon-task survey corpus.

Eight query threads (see PLAN.md Sec 3.1), each a set of quoted phrases
OR'd together, ANDed with an arXiv category filter and a submittedDate
window. Per-thread depth is capped (disclosed limitation). Results are
deduped by arXiv ID (version-stripped) and passed through a relevance
regex that requires a long-horizon/agent-topic signal term to co-occur
in title+abstract, to control "agent" query bleed.

Output: artifacts/corpus_seed.csv
Columns: arxiv_id, title, year, pub_date, primary_cat, url, summary,
         query_thread, thread_id
"""

import csv
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "corpus_seed.csv"

CATS = ["cs.AI", "cs.CL", "cs.LG", "cs.SE", "cs.MA", "cs.HC", "stat.ML"]
DATE_FROM = "20240101"
DATE_TO = "20260728"
PER_QUERY_CAP = 250          # disclosed limitation: depth cap per thread
PAGE_SIZE = 100
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

THREADS = {
    1: ("long-horizon task/agent/planning", [
        "long-horizon task", "long-horizon agent", "long-horizon planning",
        "multi-step task", "long horizon reasoning",
    ]),
    2: ("LLM agent planning & decomposition", [
        "LLM agent planning", "task decomposition", "hierarchical planning",
        "plan and execute", "plan-and-solve",
    ]),
    3: ("agent memory & context management", [
        "agent memory", "external memory", "memory mechanism",
        "context management", "experience reuse", "long-term memory agent",
    ]),
    4: ("agentic RL & credit assignment", [
        "agentic reinforcement learning", "reinforcement learning for LLM agents",
        "credit assignment", "process reward model",
    ]),
    5: ("agent benchmarks & evaluation", [
        "agent benchmark", "web agent evaluation", "GUI agent",
        "computer use agent", "SWE-bench", "tool use benchmark",
    ]),
    6: ("multi-agent orchestration & scaffolding", [
        "multi-agent orchestration", "sub-agent", "agent framework",
        "agent scaffolding", "tool use pipeline",
    ]),
    7: ("error accumulation & reliability", [
        "error accumulation", "compounding error", "agent failure analysis",
        "reliability of language model agents",
    ]),
    8: ("self-correction & recovery", [
        "self-correction", "reflection agent", "error recovery agent",
        "replanning",
    ]),
}

SIGNAL = re.compile(
    r"\b(long[- ]horizon|multi[- ]?step|multi[- ]?turn|sequential decision|"
    r"episod\w*|trajector\w*|planning|plan\b|memory|benchmark|swe-?bench|"
    r"webarena|gaia\b|agentbench|osworld|tau-?bench|τ-bench|terminal-?bench|"
    r"credit assignment|reflection|self-correct\w*|replan\w*|recovery|"
    r"orchestrat\w*|scaffold\w*|tool use|autonomy|time horizon|harness|"
    r"sub-?agent|multi-agent|decompos\w*|hierarchical)\b", re.I)


def build_query(phrases):
    cat_q = "(" + " OR ".join(f"cat:{c}" for c in CATS) + ")"
    phrase_q = "(" + " OR ".join(f'abs:"{p}" OR ti:"{p}"' for p in phrases) + ")"
    return f"{cat_q} AND {phrase_q} AND submittedDate:[{DATE_FROM}000000 TO {DATE_TO}235959]"


def fetch(query, start, max_results):
    params = {
        "search_query": query,
        "start": start,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:
            print(f"    fetch failed (attempt {attempt}): {e}", file=sys.stderr)
            time.sleep(4 * (attempt + 1))
    return None


def parse(data):
    rows = []
    root = ET.fromstring(data)
    for entry in root.findall("atom:entry", NS):
        id_full = entry.find("atom:id", NS).text
        arxiv_id = re.sub(r"v\d+$", "", id_full.split("/abs/")[-1])
        title = " ".join(entry.find("atom:title", NS).text.split())
        summary = " ".join(entry.find("atom:summary", NS).text.split())
        published = entry.find("atom:published", NS).text
        year = published[:4]
        primary = entry.find("arxiv:primary_category", NS)
        primary_cat = primary.get("term") if primary is not None else ""
        rows.append({
            "arxiv_id": arxiv_id,
            "title": title,
            "year": year,
            "pub_date": published[:10],
            "primary_cat": primary_cat,
            "url": f"https://arxiv.org/abs/{arxiv_id}",
            "summary": summary,
        })
    return rows


def main():
    seen = {}
    thread_counts = {}
    raw_total = 0
    for tid, (label, phrases) in THREADS.items():
        query = build_query(phrases)
        print(f"\n=== thread {tid}: {label} ===")
        got = 0
        for start in range(0, PER_QUERY_CAP, PAGE_SIZE):
            n = min(PAGE_SIZE, PER_QUERY_CAP - start)
            data = fetch(query, start, n)
            if not data:
                break
            rows = parse(data)
            if not rows:
                break
            for r in rows:
                raw_total += 1
                r["query_thread"] = label
                r["thread_id"] = tid
                if r["arxiv_id"] not in seen:
                    seen[r["arxiv_id"]] = r
            got += len(rows)
            print(f"  fetched {got} (start={start}), running unique={len(seen)}")
            time.sleep(3.2)  # arXiv API courtesy delay
            if len(rows) < n:
                break
        thread_counts[label] = got

    print(f"\nraw fetched (with duplicates across threads): {raw_total}")
    print(f"unique after dedupe: {len(seen)}")

    # relevance filter (bleed control)
    kept, dropped = [], []
    for r in seen.values():
        text = r["title"] + " " + r["summary"]
        if SIGNAL.search(text):
            kept.append(r)
        else:
            dropped.append(r)
    print(f"kept after signal-regex filter: {len(kept)}")
    print(f"dropped (no signal term, likely bleed): {len(dropped)}")

    kept.sort(key=lambda r: r["pub_date"])
    fields = ["arxiv_id", "title", "year", "pub_date", "primary_cat", "url",
              "summary", "query_thread", "thread_id"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    print(f"\nwrote {OUT} ({len(kept)} rows)")

    # also dump the dropped set for the bleed-rate sanity sample
    dropped_out = ROOT / "artifacts" / "corpus_seed_dropped_bleed.csv"
    with open(dropped_out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(dropped)
    print(f"wrote {dropped_out} ({len(dropped)} rows, for bleed-rate reporting)")


if __name__ == "__main__":
    main()
