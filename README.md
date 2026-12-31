# SwarmCore D.A.M.A.: Agent-Aware Middleware for Autonomous Structured Ledger Enhancement

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25785332.svg)](https://doi.org/10.5281/zenodo.25785332)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

**Official Repository for the Research Manuscript:**  
*"AGENT-AWARE MIDDLEWARE FOR AUTONOMOUS STRUCTURED LEDGER ENHANCEMENT: A DOMAIN-AGNOSTIC APPROACH"*  
**Authors:** Kiruthika T*, Mohana B, Jiji Dharshini G, Kathiravan V, and E. Priya  
**Affiliation:** Department of Artificial Intelligence and Data Science, Tagore Engineering College (Affiliated to Anna University), Chennai, Tamil Nadu, India  
**Zenodo Preprint (v2.0 Peer-Review-Revised Edition):** [https://zenodo.org/records/23769688](https://zenodo.org/records/25785332) (`DOI: 10.5281/zenodo.25785332`)

---

## Publication History & Project Timeline

The foundational multi-agent architecture and structured-ledger testbed of **SwarmCore D.A.M.A.** were originally engineered as the authors' Bachelor of Technology (B.Tech) Final Year Project at Tagore Engineering College (Anna University) in **May 2026** (awarded an `'O'` Outstanding grade) and initially submitted for journal peer review at Elsevier (*Engineering Applications of Artificial Intelligence*, Ref: `EAAI-26-15695`). 

Following constructive peer-review feedback regarding empirical fault-injection denominators, formal construct validity, and multi-agent architectural ablation, the framework was expanded into this **October 2026 v2.0 edition** and deposited on Zenodo (`DOI: 10.5281/zenodo.23769688`). Specifically, this v2.0 release incorporates:
1. **Scaled 1,000-Row Multi-Departmental Enterprise Testbed:** 5 departmental 5-sheet `.xlsx` workbooks (`1,000` structured rows across 25 worksheets) alongside IT Server SLA (`125` rows) and Corporate Finance ledgers.
2. **Programmatic Fault-Injection Taxonomy ($N = 400$):** Evaluates $n = 100$ trials per fault class (`ARITHMETIC_THRESHOLD`, `MALFORMED_JSON`, `SCHEMA_DRIFT`, and `SEMANTIC_WRONG_TARGET`) in `benchmark_suite.py`.
3. **Four-Configuration Architectural Ablation Study (`C1`–`C4`):** Empirically proves why pairing a single-agent LLM with a deterministic validator alone (`Configuration C2`) caps fault-suite completion yield at `25.0%` (`40.0%` across the $N = 500$ executed mixed workload), whereas combining the Two-Stage Deterministic Validation Airlock with our 5-agent Shared Blackboard and `FixerAgent` traceback recovery (`Configuration C4`) achieves `100.0%` Data Integrity and `100.0%` Task Completion Yield.
4. **Zero-Hardcode Policy-RAG Engine:** Dynamically extracts numerical compliance thresholds, database patch literals (`"L"`, `"Maintenance"`), and verbatim HTML Telegram templates (`[TEMPLATE 1]`–`[TEMPLATE 5]`) at runtime from external PDF policy documents (`policies/`).

> **Transparency & AI Declaration Notice:** This repository is maintained by the primary author and system architect (Kiruthika T). During the preparation of this work, the authors used Google Gemini to assist with code generation and manuscript drafting. After using this tool, the authors reviewed, verified, and edited all code and content and take full responsibility for the integrity of the publication. The conceptual architecture, experimental design, domain-agnostic logic, and intellectual novelty are the sole original contributions of the authors.

---

## Architectural Overview & Scope

Enterprise compliance and operational tracking across educational institutions, IT service management, and financial administration still rely heavily on rigid, file-locked tabular registers (Microsoft Excel `.xlsx` multi-sheet workbooks) and local relational databases (`sqlite3`) that lack modern API orchestration.

This repository directly targets **structured tabular ledgers and local relational databases** across four operational invariants:
1. **Schema & Rollup Rigidity:** Intermediate monthly time-series sheets (`1_August`–`4_November`) roll up deterministically into a master summary ledger (`Semester_Summary` / `Quarterly_Summary`).
2. **Primary-Key Target Isolation:** Strict entity ID binding (`2026EDU0136`, `SRV1001`, `CORP8801`) across transactional SQLite queues and master Excel sheets.
3. **Single-Writer OS File-Lock Contention:** Handles Windows `PermissionError` locks, Excel `~$` lock files, 8-character hexadecimal atomic save buffers, and `.global_mission_lock` serialization.
4. **Statutory Policy Governance:** Externalized, multi-page unstructured PDF policy manuals (`COE-REG-2026-V10` and `LEAVE-MGMT-2026-V10`) parsed dynamically at runtime.

*Motivation & Future Work:* While this architecture is motivated by broader modernization challenges in deep legacy environments (e.g., COBOL mainframes, MUMPS clinical systems, and SCADA historians), Excel/SQLite testbeds do **not** replicate mainframe transaction protocols, real-time hardware telemetry, or high-concurrency distributed locking. Direct integration with live legacy backbones is explicitly left as future work.

### Critical Deployment Note: Domain Isolation
To maintain deterministic write-path integrity, **each domain must be executed in strict isolation**. When running the sandbox, ensure that the active institutional policy documents in `policies/` match the loaded ledger nodes in `data/` (e.g., running `EDU` compliance policies against `EDU` database and Excel nodes, or `IT` SLA policies against `IT` network ledgers).

### Core Architectural Novelties
* **The 5-Agent Shared Blackboard (`core/blackboard_orchestrator.py`):** Distributes cognitive execution across ten discrete passes handled by specialized personas: *Concierge* (intent routing and queue recovery), *Data Engineer* (policy condensation and schema scouting), *Transactional Adjudicator* (temporal airlock and Policy-RAG evaluation), *Sandbox Actuator* (two-stage pre-commit verification), *Fixer* (traceback and schema/context repair), and *Compliance Auditor* (master-sheet auditing and 30-day anti-spam alerting).
* **Ghost-Mode Vocabulary Funneling (`core/bridge.py`):** Strips raw tabular rows during Pass 6 macro-planning, transmitting only column data types and unique categorical literals (`['P', 'A', 'Holiday', 'L']`). Under a uniform `len // 4` token estimator, this compresses prompt context by **97.07%** vs. a single sheet and **99.41%** vs. the full 5-sheet workbook (from `5,879` / `29,398` tokens to **`172` tokens/pass**) and isolates the master summary sheet during Pass 7 compliance auditing (**`3,158` tokens/pass**, a **46.28%** single-sheet and **89.26%** full-workbook reduction).
* **Formal Two-Stage Deterministic Validation Airlock (`agents/actor.py`):** Enforces four orthogonal verification gates before any disk write:
  * $\mathcal{V}_{\text{syntax}}$: Stack-based JSON bracket/brace balancer and Python AST sanitizer (`LegacyBridge.parse_architect_response`).
  * $\mathcal{V}_{\text{sem}}$ (**Gate 1A — Semantic Target Lock**): Verifies primary-key equality ($\text{norm}(u.\text{target\_entity\_id}) = \text{norm}(e_{\text{expected}})$) to block valid-but-wrong-entity mutations.
  * $\mathcal{V}_{\text{schema}}$ (**Gate 1B — Schema Drift Lock**): Verifies worksheet column existence across all workbook tabs prior to write execution.
  * $\mathcal{V}_{\text{math}}$ (**Gate 2 — Builtin-Free Dynamic Math Shield**): Evaluates `pass_condition` inequalities inside `eval(c_math, {"__builtins__": None}, {})` to override arithmetic threshold hallucinations in `0.001s`.
* **OS Ghost Writes & Atomic Save Guard (`autonomous_monitor.py` & `agents/actor.py`):** Spoofs `(original_atime, original_mtime)` via `os.utime` during Flow 3 micro-patches so background file watchers are never trapped in infinite self-triggering loops, paired with a `2.0s` settle buffer for Windows Excel atomic saves.

---

## Empirical Benchmark & Ablation Results ($N = 400$ Faults + $N = 100$ Benign Control)

To reproduce the exact tables and telemetry from the manuscript (`benchmark_output/benchmark_summary.json`), run:

    python benchmark_suite.py

### Table 1: Controlled Fault-Injection Taxonomy ($N = 400$ Faults + $N = 100$ Benign Control)
| Fault Taxonomy Category | Trials ($n$) | Shield Detection Rate | Empirical FP Rate ($N=100$ Control) | Single-Agent + Shield Repair (`C2`) | Proposed 5-Agent SwarmCore Repair (`C4`) | Primary Intercept & Recovery Mechanism |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`ARITHMETIC_THRESHOLD`** ($M_i \in [40\%, 74\%]$) | 100 | **100.0%** (`100/100`) | **0.0%** (`0/100`)* | **100.0%** (`100/100`) | **100.0%** (`100/100`) | Gate 2 Math Shield (`eval` override in `0.001s`) |
| **`MALFORMED_JSON`** *(Single Quotes / Commas)* | 100 | **100.0%** (`100/100`) | **0.0%** (`0/100`)* | **0.0%** (`0/100` Aborted) | **100.0%** (`100/100`) | `LegacyBridge` Regex/AST Sanitizer + Stack Balancer |
| **`SCHEMA_DRIFT`** *(Non-Existent Column)* | 100 | **100.0%** (`100/100`) | **0.0%** (`0/100`)* | **0.0%** (`0/100` Aborted) | **100.0%** (`100/100`) | Gate 1B Intercept + `FixerAgent` Schema Re-binding |
| **`SEMANTIC_WRONG_TARGET`** *(Wrong Entity ID)* | 100 | **100.0%** (`100/100`) | **0.0%** (`0/100`)* | **0.0%** (`0/100` Aborted) | **100.0%** (`100/100`) | Gate 1A Intercept + `FixerAgent` Context Lock Re-binding |
| **Total / Aggregate ($N = 400$ Faults + $100$ Control)** | **400** | **100.0%** (`400/400`) | **0.0%** (`0/100` Benign) | **25.0% Fault-Suite Yield** | **100.0% Fault-Suite Yield** | **Decoupled Two-Stage Shield + Pass 10 Fixer Loop** |

*\*Empirical False Positive Rate measured across $N = 100$ benign valid patches (50 valid threshold audits + 50 valid micro-patches).*

### Table 2: Four-Configuration Architectural Ablation Study ($N = 500$ Executed Ops)
| System Configuration | Active Architectural Components | Fault-Suite Integrity ($N=400$) | Fault-Suite Repair Yield ($N=400$) | Executed 500-Op Integrity | Executed 500-Op Yield | Uniform Prompt Tokens / Pass (`len // 4`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`C1`: Naive Single-Agent LLM** | Single LLM + Unfunneled Sheet (No Shield, No Fixer) | 25.0% *(300 corruptions)* | 0.0% *(0/400)* | 40.0% | 20.0% | `5,879` *(1-sh)* / `29,398` *(5-sh)* |
| **`C2`: Single-Agent + Shield Only** | Single LLM + Two-Stage Deterministic Shield (No Fixer) | **100.0%** *(0 corruptions)* | **25.0%** *(300 aborted)* | **100.0%** | **40.0%** *(300 aborted)* | `5,879` *(1-sh)* |
| **`C3`: 5-Agent Swarm (Unshielded)** | 5-Agent Blackboard + Ghost Funnel + Bridge Sanitizer (No Shield) | 25.0% *(300 corruptions)* | 25.0% *(100 JSON fixed)* | 40.0% | 40.0% | `3,158` *(Pass 7 Auditor)* |
| **`C4`: Proposed SwarmCore D.A.M.A.** | **5-Agent Blackboard + Ghost Funnel + Shield + Fixer** | **100.0%** *(400/400 safe)* | **100.0%** *(400/400 fixed)* | **100.0%** | **100.0%** | **`172`** *(Pass 6)* / **`3,158`** *(Pass 7)* |

### Table 3: Operational Latency Distributions & Token Economics
| Operational Metric | Single-Provider Baseline | SwarmCore D.A.M.A. (`Google Gemini 3.5 Flash-Lite`, $n=10$) | SwarmCore D.A.M.A. (`Groq LPU Failover`, $n=5$) | Target Enterprise SLO & Verdict |
| :--- | :---: | :---: | :---: | :--- |
| **Batch Audit Execution Yield (Flows 1 & 2)** | 60.0% (`3/5` nodes) | **100.0% (`5/5` departmental workbooks)** | **100.0% (`5/5` departmental workbooks)** | **SLO: 100% completion** (**MET**) |
| **Single-Pass LLM API Latency ($p50 / p95 / p99$)** | ~28.0s mean | **Mean = 3.86s; `p50 = 4.60s`** (`p95 = 6.56s`, `p99 = 7.19s`) | **`p50 = 1.53s`** (`p95 = 2.16s`, `p99 = 2.28s`) | **SLO: <= 15.0s per pass** (**MET**) |
| **Flow 3 Projected Latency (2-Pass Queue Bypass)** | 87.92s (~90.0s) | **`p50 = 9.64s`** (`p95 = 13.57s`) | **`p50 = 3.51s`** (`p95 = 4.77s`) | **SLO: <= 30.0s interactive** (**MET**) |
| **Flow 3 Projected Latency (3-Pass Unstructured)** | 87.92s (~90.0s) | **`p50 = 14.23s`** (`p95 = 20.14s`) | **`p50 = 5.04s`** (`p95 = 6.94s`) | **SLO: <= 30.0s** (**MET** on both tiers) |

### Scope & Limitations
* **Validator Boundaries:** The reported `100.0%` fault-suite integrity and repair yield apply strictly to the four evaluated write-path fault classes (`ARITHMETIC_THRESHOLD`, `MALFORMED_JSON`, `SCHEMA_DRIFT`, and `SEMANTIC_WRONG_TARGET`). Ambiguous natural-language policy interpretations or nuanced edge cases outside these deterministic rules are not guaranteed to be caught automatically and are therefore routed to **Human-in-the-Loop (HITL)** Telegram review.
* **Concurrency & Throughput:** Because file-locked `.xlsx` ledgers require serialized writes via `.global_mission_lock` (saturating at $C \ge 6$ concurrent arrivals), this architecture is suited for departmental and mid-scale administrative workflows rather than high-concurrency enterprise transaction loads. Scaling to concurrent database engines and live legacy protocols remains future work.

---

## Omnichannel Control Centers & Live Verification Trace

### 1. Centralized Administrative Hub & Explainable AI (XAI) Cognitive Stream
Tracks active departmental structured ledgers (`AI_DS`, `Civil`, `Computer_Science`, `ECE`, `Mechanical`), the Human-in-the-Loop (HITL) intervention queue (`2026EDU0136`, `30-OCT`, `AWAITING OVERRIDE`), and the real-time `ORCHESTRATOR_EMISSION` stream detailing cached `shrunk_policy` rules and violation telemetry.

![SwarmCore Admin Research Terminal](<images/SwarmCore Admin Research Terminal.png>)

### 2. EduNexus Student Web Portal (Awaiting Review -> Executive Approval -> Read-Only Chat)
Web portal for educational statutory compliance and leave requests, featuring real-time Ghost Sync status polling (`/api/v1/resource/status`) and an isolated Read-Only Support Assistant (`/api/v1/chat`).

![EduNexus Awaiting Review](<images/EduNexus Awaiting Review.png>)

![EduNexus Request Approved](<images/EduNexus Request Approved.png>)

![EduNexus Support Assistant Question](<images/EduNexus Support Assistant Question.png>)

![EduNexus Support Assistant Answer](<images/EduNexus Support Assistant Answer.png>)

### 3. Dual-Bot Telegram HITL Adjudication & Student Inquiry Node
Separates executive override cards (routed to the Admin Bot with interactive `Approve` / `Decline` inline buttons) from student document demands, 30-day anti-spam detention alerts, and read-only record inquiries.

![Telegram Admin HITL Override Request](<images/Telegram Admin HITL Override Request.jpeg>)

![Telegram Student Detained Alert and Inquiry](<images/Telegram Student Detained Alert and Inquiry.jpeg>)

### 4. Physical Multi-Sheet Excel Ledger Verification (`3_October` Micro-Patch & `Semester_Summary` Audit)
Confirms the surgical `'L'` micro-patch injected into cell `AH2` (`30-Oct` for `2026EDU0136`) with `os.utime` Ghost Write timestamp spoofing, alongside the 100% audited `Semester_Summary` worksheet (`0` `"Pending Audit"` orphans remaining).

![Excel 3_October Micro-Patch Verification](images/Screenshot%202026-10-27%20120928.png)

![Excel Semester_Summary Audited Verification](images/Screenshot%202026-10-27%20120935.png)

---

## Flow-Driven Execution Lifecycle

1. **Flow 1 — System Boot (Initialization Audit):** Triggered upon startup. The *Data Engineer* compresses raw PDF policies into cached mathematical rules (`system_cache/`), scans all enterprise workbooks, updates `Semester_Summary` / `Quarterly_Summary` standings, applies a 30-day Anti-Spam lock (`alert_spam_cache.json`), and dispatches HTML stakeholder alerts.
2. **Flow 2 — Manual Update (Reactive Self-Healing):** If a human modifies a raw cell in an `.xlsx` ledger, `PredictiveHeartbeat` detects the `mtime` shift after a `2.0s` atomic-save settle buffer, awakens the Blackboard orchestrator, recalculates all derived cross-sheet totals, and re-audits compliance automatically.
3. **Flow 3 — User Request & HITL (Transactional Pipeline):** Omnichannel ingestion from Web Portals or Telegram bots. Enforces temporal rules, document verification (`RULE 2`), and mathematical threshold locks (`< 75.0%` red-line escalation) before applying surgical micro-patches with `os.utime` Ghost Write spoofing.

---

## Sandbox Installation & Setup

**1. Clone & Configure**

    git clone https://github.com/T-kiruthika/SwarmCore-D.A.M.A..git
    cd SwarmCore-D.A.M.A.
    pip install -r requirements.txt

Populate `.env.example` with your Cloud API keys and Telegram Bot tokens, then save it as `.env`.

**2. Generate Structured Ledgers**

    python edu_enterprise_seeder.py
    python it_enterprise_seeder.py

**3. Boot the Full Ecosystem**

    python run_all.py

**4. Run the $N = 400$ Benchmark & Ablation Suite**

    python benchmark_suite.py

**5. Interactive CLI Tester**

    python main.py

---

## Citation (BibTeX)

    @article{kiruthika2026swarmcore,
      title     = {Agent-Aware Middleware for Autonomous Structured Ledger Enhancement: A Domain-Agnostic Approach},
      author    = {Thanikachalam, Kiruthika and B, Mohana and G, Jiji Dharshini and V, Kathiravan and E, Priya},
      year      = {2026},
      month     = oct,
      publisher = {Zenodo},
      doi       = {10.5281/zenodo.25785332},
      url       = {https://doi.org/10.5281/zenodo.25785332}
    }
