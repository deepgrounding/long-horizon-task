#!/usr/bin/env python3
"""Classify the seed corpus into the survey's taxonomy (PLAN.md Sec 2).

Categories (Axis 1, `category` column):
  planning     - S3 Planning & decomposition       (decompose/search/worldmodel)
  memory       - S4 Memory & context management    (context/external/compress)
  execution    - S5 Execution control & recovery   (loop/orchestration/recovery)
  training     - S6 Training for long horizons     (rl/supervision/trajectory)
  evaluation   - S7 Evaluation & measurement        (benchmark/metric/critique)
  foundations  - S8 Foundations, limits & safety    (no subcategory)
  excluded     - bleed: classical MARL/robotics/forecasting with no
                 LLM-or-foundation-model-agent tie; dropped from corpus_v2,
                 kept in corpus_seed_excluded.csv for the disclosed bleed count

Rules: KMeans cluster (see explore_cluster.py, K=18) -> category DEFAULT,
then keyword rules on title + first 900 chars of abstract for cross-cutting
reassignment and bleed rescue/exclusion, then an explicit OVERRIDES dict
keyed by arXiv ID for rule misfires on cited papers.

Output: artifacts/corpus_v2.csv (non-excluded rows; adds category/subcategory/source)
        artifacts/corpus_seed_excluded.csv (excluded rows, for bleed disclosure)
"""

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "artifacts" / "corpus_seed_clustered.csv"
OUT = ROOT / "artifacts" / "corpus_v2.csv"
OUT_EXCLUDED = ROOT / "artifacts" / "corpus_seed_excluded.csv"

# cluster_id -> (category, subcategory) DEFAULT, from explore_cluster.py K=18 run
CLUSTER_DEFAULT = {
    0:  ("memory", "external"),        # long-horizon agent tasks, hierarchical memory
    1:  ("excluded", ""),              # autoregressive forecasting / physics dynamics
    2:  ("execution", "orchestration"),  # agentic AI frameworks
    3:  ("training", "rl"),            # credit assignment, GRPO, RLHF
    4:  ("memory", "context"),         # context/token/cache management
    5:  ("execution", "recovery"),     # self-correction, intrinsic correction
    6:  ("training", "supervision"),   # process reward models
    7:  ("excluded", ""),              # classical robot manipulation/world-model RL
    8:  ("excluded", ""),              # classical MARL theory
    9:  ("execution", "orchestration"),  # GUI/mobile agents (methods)
    10: ("memory", "external"),        # agent memory systems (Zep, A-MEM, MIRIX)
    11: ("memory", "external"),        # memory surveys, privacy risk in agent memory
    12: ("execution", "orchestration"),  # computer-use agents
    13: ("execution", "orchestration"),  # SWE-bench agent methods
    14: ("excluded", ""),              # diffusion-model planning (vision/robotics)
    15: ("execution", "orchestration"),  # multi-agent frameworks
    16: ("planning", "decompose"),     # LLM planning/decomposition surveys
    17: ("excluded", ""),              # classical robotics path planning
}

# --- signal regexes (title + abstract[:900]) ---

LLM_AGENT_SIGNAL = re.compile(
    r"\b(LLMs?|large language models?|language models?|GPT-?\d\w*|"
    r"language[- ]agents?|foundation models?|chatbots?|instruction[- ]tun\w*|"
    r"in-context|chain-of-thought|RLHF|LLM-based|LLM-powered|VLMs?|"
    r"vision-language models?|multimodal (large )?language models?|"
    r"pretrained (language )?models?|reasoning models?|"
    r"Claude|Llama-?\d\w*|Gemini|PaLM|Mistral-?\w*|DeepSeek\w*|Qwen\w*|"
    r"GUI[- ]agents?|web[- ]agents?|mobile[- ]agents?|computer-use[- ]agents?|"
    r"computer use[- ]agents?|code[- ]agents?|coding[- ]agents?|"
    r"software[- ]agents?|conversational[- ]agents?|dialogue[- ]agents?|"
    r"embodied[- ]agents?|autonomous[- ]agents?|AI[- ]agents?|"
    r"LLM[- ]agents?|agentic)\b", re.I)

# clusters that are agent-systems-specific by construction (confirmed by
# eyeballing samples in explore_cluster.py output): trust the cluster
# default fully, skip the no-LLM-signal exclusion gate for these
AGENT_NATIVE_CLUSTERS = {2, 9, 10, 11, 12, 13, 15}

BENCHMARK_NAME = re.compile(
    r"\b(SWE-?bench|WebArena|AgentBench|GAIA\b|OSWorld|(?:τ|tau)-bench|"
    r"terminal-?bench|Android Arena|ALFWorld|MiniWoB|WebShop|ScienceWorld|"
    r"AndroidWorld|Mind2Web|VisualWebArena)\b")
BENCHMARK_TITLE = re.compile(
    r"\b(benchmark|-bench\b|bench:|\barena\b|testbed)\b", re.I)

RECOVERY = re.compile(
    r"\b(self-correct\w*|self correction|reflection|replan\w*|recover\w*|"
    r"error correct\w*|verify[- ]and[- ]retry|retrospect\w*)\b", re.I)
TRAINING_RL = re.compile(
    r"\b(RLHF|RLVR|GRPO|PPO\b|DPO\b|reward model|process reward|"
    r"credit assignment|policy optimization|reinforcement learning|"
    r"fine-?tun\w*|post-?train\w*|distill\w*|RL training)\b", re.I)
MEMORY_EXTERNAL = re.compile(
    r"\b(external memory|memory (store|bank|system)|retrieval-augmented|"
    r"knowledge graph memory|vector (store|database)|long-term memory|"
    r"persistent memory|cross-session|episodic memory)\b", re.I)
MEMORY_CONTEXT = re.compile(
    r"\b(context (window|management|compression|cach\w*)|long context|"
    r"context length|kv[- ]cache|prompt compress\w*)\b", re.I)
PLANNING_SEARCH = re.compile(
    r"\b(tree of thought|monte carlo tree search|\bMCTS\b|beam search|"
    r"graph of thought(s)?|tree search)\b", re.I)
PLANNING_WORLDMODEL = re.compile(
    r"\b(world model|model-based planning|model predictive control|"
    r"simulation-based planning)\b", re.I)
ORCHESTRATION = re.compile(
    r"\b(multi-agent|sub-?agent|orchestrat\w*|agent framework|scaffold\w*|"
    r"agent workflow)\b", re.I)
LOOP = re.compile(
    r"\b(ReAct\b|agent loop|tool[- ]use loop|perception-action loop|"
    r"act-then-observe)\b", re.I)
FOUNDATIONS = re.compile(
    r"\b(scaling law|time horizon|autonomy time|oversight|long-running agent|"
    r"reliability of\w* agents?|failure mode|error accumulation|"
    r"compounding error)\b", re.I)
# "long-horizon ... agent(s)" co-occurring within ~40 chars is treated as an
# agent-tie even without an explicit "LLM" token (2024-2026 usage in
# cs.AI/cs.CL almost always means an LM-driven agent); robotics-manipulation
# phrasing is excluded from this rescue (handled as anchor-only per PLAN.md)
LONG_HORIZON_AGENT = re.compile(
    r"\blong[- ]horizon\w*\b(?:(?!\b(robot\w*|manipulation)\b).){0,40}\bagents?\b|"
    r"\bagents?\b(?:(?!\b(robot\w*|manipulation)\b).){0,40}\blong[- ]horizon\w*\b",
    re.I)

# explicit overrides: papers whose section placement is fixed by citation
# context, or clear rule misfires. Filled in as writing surfaces them.
OVERRIDES = {}


def classify(row):
    aid = re.sub(r"v\d+$", "", (row.get("arxiv_id") or "").strip())
    if aid in OVERRIDES:
        return OVERRIDES[aid]

    cid = int(row["cluster_id"])
    cat, sub = CLUSTER_DEFAULT[cid]
    title = row["title"] or ""
    text = title + " || " + (row["summary"] or "")[:900]

    has_llm = LLM_AGENT_SIGNAL.search(text) or LONG_HORIZON_AGENT.search(text)
    has_bench = BENCHMARK_NAME.search(text) or BENCHMARK_TITLE.search(title)

    # bleed rescue: classical-default cluster but the paper is actually
    # LLM/agent-tied -> route by keyword instead of excluding
    if cat == "excluded":
        if has_llm or has_bench:
            if PLANNING_WORLDMODEL.search(text):
                return "planning", "worldmodel"
            if RECOVERY.search(text):
                return "execution", "recovery"
            if TRAINING_RL.search(text):
                return "training", "rl"
            if FOUNDATIONS.search(text):
                return "foundations", ""
            return "planning", "decompose"
        return "excluded", ""

    # bleed catch: on-topic cluster but no LLM/agent/benchmark tie at all
    # and not a foundations-style diagnostic paper -> likely stray classical.
    # Skipped for agent-native clusters (already on-topic by construction).
    if cid not in AGENT_NATIVE_CLUSTERS:
        if not has_llm and not has_bench and not FOUNDATIONS.search(text):
            return "excluded", ""

    # 1) benchmark extraction (any technical cluster)
    if has_bench and cat != "foundations":
        return "evaluation", "benchmark"

    # 2) cross-cutting keyword reassignment
    if RECOVERY.search(text):
        return "execution", "recovery"
    if MEMORY_CONTEXT.search(text) and cat != "training":
        return "memory", "context"
    if MEMORY_EXTERNAL.search(text) and cat not in ("training",):
        return "memory", "external"
    if PLANNING_SEARCH.search(text):
        return "planning", "search"
    if PLANNING_WORLDMODEL.search(text):
        return "planning", "worldmodel"
    if cat == "execution" and LOOP.search(text) and not ORCHESTRATION.search(text):
        return "execution", "loop"
    if cat not in ("training", "memory") and TRAINING_RL.search(text) and \
            re.search(r"\b(train\w*|fine-?tun\w*|distill\w*|RL)\b", title, re.I):
        return "training", "rl"

    return cat, sub


def main():
    rows = list(csv.DictReader(open(SRC)))
    counts, moved = Counter(), []
    kept, excluded = [], []
    for r in rows:
        cat, sub = classify(r)
        default_cat = CLUSTER_DEFAULT[int(r["cluster_id"])][0]
        if cat != default_cat:
            moved.append((r["cluster_id"], default_cat, cat, r["title"][:80]))
        r["category"], r["subcategory"], r["source"] = cat, sub, "seed"
        counts[(cat, sub)] += 1
        (excluded if cat == "excluded" else kept).append(r)

    fields = [f for f in list(rows[0].keys())]
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    with open(OUT_EXCLUDED, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(excluded)

    print("=== category counts ===")
    cat_totals = Counter()
    for (cat, sub), n in sorted(counts.items()):
        print(f"  {cat:12s} {sub:12s} {n}")
        cat_totals[cat] += n
    print("=== totals ===")
    for cat, n in cat_totals.most_common():
        print(f"  {cat:12s} {n}")
    print(f"\n{len(moved)} papers moved off their cluster default; samples:")
    for cid, d, cat, title in moved[:25]:
        print(f"  [cluster {cid}: {d} -> {cat}] {title}")
    print(f"\nkept (corpus_v2): {len(kept)}")
    print(f"excluded (bleed): {len(excluded)}  ({len(excluded)/len(rows):.1%} of seed)")
    print(f"wrote {OUT}")
    print(f"wrote {OUT_EXCLUDED}")


if __name__ == "__main__":
    main()
