# Final Project Doc Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the gaps the assignment dry-run (2026-12-21) found in the project instructions, so a student can start Milestone 1 without guessing.

**Architecture:** Documentation and repo-setup changes only. No crawler logic changes; those are Team A's Milestone 1 work in [the build plan](2026-12-21-final-project-build.md).

**Tech Stack:** Markdown, Python 3, unittest.

**Spec:** `docs/FINAL_PROJECT.md`, `docs/CONTRACTS.md`; dry-run findings 1 and 7–11.

## Global Constraints

- The contract lives in `docs/CONTRACTS.md`; the README links to it (owner decision, 2026-12-21: "Fix").
- Students may use AI for the UI, for tests, and to learn Flask, schema.org and TF-IDF (owner, 2026-12-21: "If I allow it it is allowed", "They can use ai to learn this"). Do not add how-tos for those topics.
- `[due]` and `[weight]` placeholders stay until the instructor fills them.
- `python -m unittest discover tests` must end with only the 3 known failures in `test_part4_book_crawler.py` and 1 expected failure in `test_contract.py`.

## Review Focus

1. A student reading only the README sees the old six-part contract and builds to it. Task 1 removes it.
2. A Team B or C student has nothing to hand in at Milestone 1. Task 2 gives them a task.
3. `pip install -r requirements.txt` then `import flask` fails. Task 3.
4. A student looks for `tests/test_whole.py` or ten test pages that do not exist. Task 2.
5. A student looks for `docs/DECISIONS.md` and finds nothing. Task 3.

---

### Task 1: One contract, in CONTRACTS.md

**Files:**
- Modify: `README.md` (section "The rule: keep the contract", lines 15–30)

- [x] **Step 1:** (Done differently: the six-part spec was kept, labelled as the earlier class crawler.) Replace the old contract tables in `README.md` with one line: "The final-project contract is in [docs/CONTRACTS.md](docs/CONTRACTS.md). Do not change a function's name, its arguments or what it returns without telling every team that uses it." Keep the line-5 pointer.
- [x] **Step 2:** Run `grep -n "save_page\|save_title" README.md`. Expected: no output.
- [x] **Step 3:** Commit: `docs(readme): point to CONTRACTS.md instead of the old contract`.

### Task 2: Milestone 1 and test pages say what exists

**Files:**
- Modify: `docs/FINAL_PROJECT.md` (around line 55 and the Milestone 1 row near line 196)

- [x] **Step 1:** Replace the "about ten saved pages" sentence with: "`tests/pages` holds the saved test pages. The class adds the rest before Milestone 2." Add after the `tests/test_whole.py` sentence: "Team A creates it at Milestone 2."
- [x] **Step 2:** Replace the Milestone 1 row with: "Teams formed. The contract is in CONTRACTS.md. Teams B and C: `tests/test_contract.py` passes on their stubs. The class crawler runs from start to finish on one approved site."
- [x] **Step 3:** Replace "The repository's history has an earlier `read_book`" with "The repository has an earlier `read_book` in `book_parser.py`".
- [x] **Step 4:** Run `grep -n "about ten\|history has" docs/FINAL_PROJECT.md`. Expected: no output.
- [x] **Step 5:** Commit: `docs(final-project): Milestone 1 task for every team; test pages as they are`.

### Task 3: Files the instructions name exist

**Files:**
- Create: `docs/DECISIONS.md`
- Modify: `requirements.txt`

- [x] **Step 1:** Create `docs/DECISIONS.md` with a heading per team (`## Team A`, `## Team B`, `## Team C`) and the line "Each decision: what you chose, what else you considered, why."
- [x] **Step 2:** Add `flask` to `requirements.txt`.
- [x] **Step 3:** Run `pip install -r requirements.txt` and `python -c "import flask"`. Expected: no error.
- [x] **Step 4:** Run `python -m unittest discover tests`. Expected: failures=3 (test_part4), expected failures=1.
- [x] **Step 5:** Commit: `chore(final-project): add DECISIONS.md and flask`.

## Not in this plan

- The MCON 364 syllabus still says Java; owner: "it's a Python project, the syllabus is outdated". Update it in the course vault.
- Check sandbox.oxylabs.io/products loads from a network that can reach it.
