# 🚀 Code Radar

**AI-Powered Multi-Language Repository Radar & Graph Intelligence Platform**

![Python](https://img.shields.io/badge/Python-3.10%2B-3d8b67?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-3d8b67?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-2f7d86?style=flat-square&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-8-47657d?style=flat-square&logo=vite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-ede4d6?style=flat-square)

Code Radar is a multi-language repository analysis and AI-assisted code navigation platform designed to help developers understand large and unfamiliar software repositories.

It analyzes repository structure, source-code symbols, dependencies, complexity, and directed graph relationships — and combines **FAISS vector search** (`all-MiniLM-L6-v2`) with **AST relevance** and **Knowledge Graph connectivity** inside a clean FastAPI + React dashboard.

---

## 📚 Table of Contents

- [Overview](#-overview)
- [Core Modules](#-core-modules)
- [Supported Languages](#-supported-languages)
- [Intermediate Representation (IR)](#-intermediate-representation-ir)
- [System Architecture](#-system-architecture)
- [Repository Analysis Pipeline](#-repository-analysis-pipeline)
- [Static Analysis & Repository Handling](#-static-analysis--repository-handling)
- [Repository Knowledge Graph & Algorithms](#-repository-knowledge-graph--algorithms)
- [Semantic Search & Hybrid Ranking](#-semantic-search--hybrid-ranking)
- [Caching & GitHub Cloning](#-caching--github-cloning)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation & Quick Start](#-installation--quick-start)
- [API Endpoints](#-api-endpoints)
- [Testing & Verification](#-testing--verification)
- [Application Screenshots](#-application-screenshots)
- [Limitations](#-limitations)
- [Future Improvements](#-future-improvements)
- [Security Considerations](#-security-considerations)
- [License](#-license)
- [Author](#-author)

---

## 📌 Overview

Large software repositories can contain hundreds or thousands of files across multiple programming languages. Understanding how modules, classes, functions, and dependencies connect can be slow and error-prone.

Code Radar automates this workflow end-to-end:

```text
GitHub URL / Local Repository
            ↓
   Repository Scanner (single-pass, ignored-dir pruning)
            ↓
   Language Detection
            ↓
   Multi-Language AST Parsing (9 extensions / 7 language families)
            ↓
   Unified Intermediate Representation (IR)
            ↓
   Static Analysis (Imports · Dependencies · Complexity · Issues)
            ↓
   Repository Knowledge Graph (NetworkX MultiDiGraph + O(1) indexes)
            ↓
   Graph Algorithms (BFS/DFS · Cycles · Centrality · Blast Radius)
            ↓
   Symbol-Aware Chunks → SentenceTransformers → FAISS + Hybrid Ranking
            ↓
   FastAPI Backend (LRU-cached, thread-safe)
            ↓
   React + Vite Dashboard (Sage & Warm Cream theme)
```

---

## ✨ Core Modules

Code Radar is organized into five interactive dashboard views:

### 1. 📊 Repository Overview
- Accepts either a **local directory path** (e.g., `.`) or a **public GitHub URL** (HTTPS or SSH).
- Quick presets (`Current Directory (.)`, `Flask Sample (GitHub)`), auto-select on focus, and an input **Clear** button.
- Displays source files scanned, **classes & interfaces**, **functions & methods**, language breakdown (distinguishing AST-parsed languages from config/docs files), lines of code, average function length, cyclomatic complexity, local dependencies, graph node/edge counts, and circular dependency alerts.

### 2. 📁 File Explorer
- Interactive directory tree preserving full relative paths.
- Inspects each parsed file's language, **classes**, **interfaces**, **functions**, **methods**, **imports**, and metadata.

### 3. 🕸️ Repository Graph
- Visualizes the analyzed repository as a directed Knowledge Graph.
- Supports edge-type filtering (`ALL`, `IMPORTS`, `CALLS`, `DEPENDS_ON`, `CONTAINS`, `DEFINES`, etc.), zoom controls, and per-node inspection of outgoing connections and metadata.
- Memoized node/edge lookups (`useMemo`) keep exploration responsive on larger repositories.

### 4. 💥 Dependency & Impact View
- Computes direct outgoing **dependencies**, direct incoming **dependents**, and reverse-dependency **blast radius** (configurable `max_depth`).
- Highlights risk level (`LOW RISK` vs. `HIGH BLAST RADIUS`) along with relationship type, traversal depth, and impact score for each affected component.

### 5. 🤖 AI Vector Search (FAISS)
- Natural-language semantic code search over symbol-aware code chunks (classes, methods, functions, interfaces).
- Interactive **hybrid ranking weight sliders** combining semantic similarity, AST/issue relevance, and Knowledge Graph connectivity.
- Displays the matched code snippet, normalized score breakdown using the active weights, and a **graph context explanation tree** (`imports`, `calls`, `depends_on`).

---

## 🌐 Supported Languages

All supported AST extensions are converted into a shared Intermediate Representation so downstream analyzers, graph builders, and ranking engines operate uniformly across languages.

| Language | Extension(s) | Parser | Status |
| :--- | :--- | :--- | :--- |
| Python | `.py` | `ast_parser.py` (stdlib `ast`, supports `async def`, nested methods, base classes, calls, docstrings, line spans) | ✅ AST Supported |
| JavaScript / React | `.js`, `.jsx` | `js_ast_parser.py` | ✅ AST Supported |
| TypeScript / React | `.ts`, `.tsx` | `ts_ast_parser.py` | ✅ AST Supported |
| Java | `.java` | `java_ast_parser.py` | ✅ AST Supported |
| Go | `.go` | `go_ast_parser.py` | ✅ AST Supported |
| PHP | `.php` | `php_ast_parser.py` | ✅ AST Supported |
| Ruby | `.rb` | `ruby_ast_parser.py` | ✅ AST Supported |

Non-AST files (e.g., Markdown, JSON, YAML, HTML, CSS, Rust, C/C++, C#, Kotlin, SQL, Shell, Dockerfiles) are still detected and counted in the Repository Overview language breakdown using centralized extension mappings in `backend/config.py`.

---

## 🧱 Intermediate Representation (IR)

Because every language has different syntax and AST structures, Code Radar normalizes parser outputs into a language-independent `RepositoryIR`:

```text
Python AST (.py) ─────────────┐
JavaScript / JSX (.js/.jsx) ──┤
TypeScript / TSX (.ts/.tsx) ──┤
Java AST (.java) ─────────────┤
Go AST (.go) ─────────────────┤
PHP AST (.php) ───────────────┤
Ruby AST (.rb) ───────────────┘
                ▼
      ┌───────────────────┐
      │ Intermediate      │
      │ Representation    │
      │ (RepositoryIR)    │
      └─────────┬─────────┘
                │
     ┌──────────┼──────────┐
     ▼          ▼          ▼
 Analyzers    Graph      Ranking & FAISS
```

The IR captures **files**, **classes**, **interfaces**, **functions**, **methods**, **parameters**, **base classes**, **implemented interfaces**, **imports**, **calls**, **docstrings**, **line spans (`start_line` / `end_line`)**, **comments**, and **metadata** (including `lines_of_code`).

---

## 🏗️ System Architecture

```text
                  ┌────────────────────────┐
                  │  GitHub / Local Repo   │
                  └───────────┬────────────┘
                              │
                              ▼
                  ┌────────────────────────┐
                  │   Repository Scanner   │  (single-pass os.walk, pruned dirs)
                  └───────────┬────────────┘
                              │
                              ▼
                  ┌────────────────────────┐
                  │   Language Detection   │  (centralized EXTENSION_MAP)
                  └───────────┬────────────┘
                              │
            ┌─────────────────┼─────────────────┐
            ▼                 ▼                 ▼
       Python AST         JS / JSX          TS / TSX
            │                 │                 │
            └────────────┬────┴─────────────────┘
                         ▼
                Java / Go / PHP / Ruby
                   (comment-stripped)
                         │
                         ▼
              ┌───────────────────────┐
              │   Unified IR Layer    │
              └──────────┬────────────┘
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
    Import Analyzer  Dependency    Complexity
                      Resolver      Analyzer
          │              │              │
          └──────────────┼──────────────┘
                         ▼
              ┌───────────────────────┐
              │    Issue Analyzer     │  (optional query)
              └──────────┬────────────┘
                         │
                         ▼
              ┌───────────────────────┐
              │  Repository Knowledge │  (NetworkX MultiDiGraph + O(1) indexes)
              │         Graph         │
              └──────────┬────────────┘
                         │
                         ▼
              ┌───────────────────────┐
              │   Graph Algorithms    │  (Tarjan SCC + Johnson Cycles,
              └──────────┬────────────┘   Impact, Centrality, Paths)
                         │
                ┌────────┴────────┐
                ▼                 ▼
        Analysis Cache     Semantic Search
        (LRU, thread-safe)        │
                │                 ▼
                │           Code Chunks
                │                 │
                │                 ▼
                │      all-MiniLM-L6-v2 (singleton)
                │                 │
                │                 ▼
                │         FAISS IndexFlatIP
                └────────┬────────┘
                         ▼
              ┌───────────────────────┐
              │    FastAPI Backend    │
              └──────────┬────────────┘
                         │
                         ▼
              ┌───────────────────────┐
              │   React Dashboard     │
              └───────────────────────┘
```

---

## 🔄 Repository Analysis Pipeline

1. **Path Validation & Cloning** — Validates local directory paths or shallow-clones (`--depth 1`) verified GitHub URLs into `backend/repositories/`.
2. **Single-Pass Repository Scan** — Recursively scans nested directories with in-place pruning of ignored directories (`.git`, `node_modules`, `venv`, `site-packages`, `__pycache__`, `dist`, `build`, `vendor`, dot-directories), and automatically skips `backend/repositories/` when scanning the app root itself.
3. **Language Detection** — Classifies extensions using the centralized `EXTENSION_MAP`.
4. **Multi-Language Parsing** — Parses supported files with per-file error isolation (a broken or non-UTF-8 file is logged in `errors` without aborting the pipeline). Non-Python parsers strip comments and string literals while preserving line numbers via `backend/analyzers/_comment_stripper.py`.
5. **IR Conversion** — Converts AST outputs into validated `RepositoryIR` with SHA-based deterministic repository IDs.
6. **Import Analysis** — Single-pass classification of imports across the repository.
7. **Dependency Resolution** — Resolves local imports (repo-relative, `./`/`../`, slash package paths, dot notation, language-scoped stem fallback) vs. external modules.
8. **Complexity Analysis** — Calculates lines of code, function/method/class/interface totals, average function length, and cyclomatic complexity.
9. **Optional Issue Analysis** — Scores relevant symbols against an issue description when supplied.
10. **Knowledge Graph Construction & Analysis** — Builds the `RepositoryGraph` reusing the dependency report, computes statistics, and detects cycles using **Tarjan's SCC + Johnson's algorithm**.
11. **Caching & Serialization** — Stores results in the thread-safe LRU cache and returns JSON including the serialized graph (reused directly by the frontend without a redundant `GET /graph` request).

---

## 🔍 Static Analysis & Repository Handling

- **Nested folders & duplicate filenames:** Full relative paths are preserved so files with the same name in different directories (e.g., `a/utils.py` vs. `b/utils.py`) stay distinct.
- **Import Analysis:** Classifies local vs. external imports across all 7 language families.
  ```text
  auth.py
  ├── models.py      → Local
  ├── database.py    → Local
  └── requests       → External
  ```
- **Dependency Resolution:** Uses shared lookup tables (`build_file_lookup_tables()` / `resolve_local_import()`) so resolution logic stays consistent across analyzers and graph construction.
- **Complexity Analysis:** Tracks LOC, class/interface/function/method counts, average function length, and cyclomatic complexity (empty files stay at `0`).
- **Issue Analysis:** Matches issue keywords/tokens to relevant IR symbols with deterministic SHA-256 comment IDs.

---

## 🕸️ Repository Knowledge Graph & Algorithms

Built on a **`networkx.MultiDiGraph`** backed by O(1) adjacency and lookup indexes (`outgoing_edges()`, `incoming_edges()`, `find_nodes_by_path()`, `find_nodes_by_name()`).

- **Node Types (`NodeType`):** `Repository`, `Package`, `Folder`, `File`, `Class`, `Interface`, `Method`, `Function`, `Variable`, `Import`, `Comment`
- **Edge Types (`EdgeType`) & Default Weights:**
  - `CALLS` (`1.0`) — scoped to same file → imported local files → unique global match
  - `INHERITS` (`0.9`) · `IMPLEMENTS` (`0.8`)
  - `DEPENDS_ON` (`0.7`)
  - `CONTAINS` (`0.6`) · `DECLARES` (`0.6`)
  - `IMPORTS` (`0.5`) · `OVERRIDES` (`0.5`)
  - `USES` (`0.3`) · `REFERENCES` (`0.2`)

### Implemented Graph Algorithms (`backend/graph/`)
- **Traversal:** BFS & DFS (`traversal.py`)
- **Path Finding:** Shortest unweighted & weighted paths (`path_finder.py`, cost = `1 / max(weight, 0.01)`)
- **Cycle Detection:** O(V + E) cycle existence check (`has_cycle`) and **iterative Tarjan's SCC + Johnson's algorithm** (`find_cycles`, bounded by `max_cycles`) — reduced cycle search on `backend/` from **8,618 ms** to **~3 ms**
- **Impact Analysis:** Dependencies, dependents, and reverse-dependency blast radius (`impact_analysis.py`)
- **Centrality:** Degree and weighted betweenness centrality (`centrality.py`, with `heapq` Dijkstra fallback)
- **Context & Subgraphs:** Call graph, subgraph extraction, and GraphRAG context expansion (`algorithms.py`, `graph_queries.py`)

---

## 🤖 Semantic Search & Hybrid Ranking

1. **Chunking (`ai/code_chunk_generator.py`):** Extracts symbol-aware code chunks with line spans (auto-locating declarations when line metadata is missing).
2. **Embeddings (`embeddings/embedding_service.py`):** Thread-safe singleton loader for `sentence-transformers/all-MiniLM-L6-v2` (384-dim). Prefers `local_files_only=True` to avoid slow offline retries and only downloads when local cache files are missing.
3. **Vector Search (`embeddings/faiss_service.py`):** L2-normalized `faiss.IndexFlatIP` cosine similarity search returning scores clamped to `[0.0, 1.0]`, enriched with Knowledge Graph context (`imports`, `calls`, `depends_on`).
4. **Hybrid Ranking (`ranking/ranking_engine.py`):** Reuses cached analysis/IR whenever available and computes a normalized weighted score:

$$\text{Final Score} = \frac{w_s \cdot S_{\text{semantic}} + w_e \cdot S_{\text{existing}} + w_g \cdot S_{\text{graph}}}{w_s + w_e + w_g}$$

Default weights: **`w_semantic = 0.6`**, **`w_existing = 0.2`**, **`w_graph = 0.2`** (customizable via query parameters and UI sliders).

---

## 💾 Caching & GitHub Cloning

To keep memory and disk usage bounded automatically:

- **In-memory LRU Cache (`backend/services/analysis_service.py`):**
  - Thread-safe via `threading.RLock()`.
  - Primary caches (`_ANALYSIS_CACHE`, `_GRAPH_CACHE`, `_IR_CACHE`, `_CHUNKS_CACHE`, `_FAISS_CACHE`) are keyed strictly by canonical **`repository_id`**, with separate `_NAME_TO_ID` and `_PATH_TO_ID` alias maps so two repos sharing the same folder name never evict each other.
  - Automatically evicts least-recently-used repos beyond **`MAX_CACHED_REPOS = 2`**.
  - Properly updates recency even on non-canonical path lookups (e.g., trailing slash or relative path).
- **Safe GitHub Cloning & Disk Pruning (`backend/services/github_service.py`):**
  - Strictly validates and normalizes HTTPS (`https://github.com/<owner>/<repo>`) and SSH (`git@github.com:<owner>/<repo>.git`, `ssh://git@github.com/<owner>/<repo>.git`) URLs; rejects spaces, backslashes, `..` traversal segments, and lookalike hosts; supports dot-prefixed repo names such as `.github`.
  - Shallow clones (`--depth 1`, `--` option terminator, 15s default timeout, non-interactive `GIT_TERMINAL_PROMPT=0`).
  - Handles Windows read-only `.git` pack files on cleanup (`_force_remove_readonly`), removes partial/corrupt dirs on failure or timeout, and atomically swaps via a temp dir on `force_reclone=True` to avoid duplicate `<owner>_<repo>_<timestamp>` folders.
  - Automatically prunes `backend/repositories/` when cloning: evicts **oldest-first** beyond **`MAX_CLONED_REPOS = 2`**, and **largest-first** if total size exceeds **`MAX_REPOSITORY_SIZE_MB = 500`** (so one oversized repo never wipes healthy smaller clones).
- **Manual Cache Reset:** `DELETE /repository/cache?include_clones=true` clears all in-memory caches and optionally removes cloned directories and stray files inside `backend/repositories/`.

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, Pydantic, Uvicorn, NetworkX, FAISS (`faiss-cpu`), NumPy, SentenceTransformers (`all-MiniLM-L6-v2`) |
| **Frontend** | React 19, Vite 8, `lucide-react`, CSS design tokens (sage green `#3d8b67` & warm cream `#ede4d6`), `oxlint` |
| **Tooling** | Git, GitHub, Python `venv`, `unittest`, npm |

---

## 📁 Project Structure

```text
opensource_navigator/
├── backend/
│   ├── ai/                         # Symbol-aware code chunk generator
│   ├── analyzers/                  # Scanner, language detector, 7 AST parsers, comment stripper,
│   │                               # import/dependency/complexity/issue analyzers
│   ├── embeddings/                 # Singleton SentenceTransformers & FAISS IndexFlatIP services
│   ├── graph/                      # Knowledge Graph, builder, serializer, statistics,
│   │   └── tests/                  # SCC/Johnson cycles, centrality, impact, paths, traversal (32 tests)
│   ├── ir/                         # Unified RepositoryIR models, converter, validator, serializer
│   ├── models/                     # Domain models
│   ├── ranking/                    # Hybrid ranking engine
│   ├── repositories/               # Dynamically cloned GitHub repos (gitignored, auto-pruned)
│   ├── routers/                    # FastAPI routers (repository, issue, ranking)
│   ├── schemas/                    # Pydantic request schemas
│   ├── services/                   # analysis_service, github_service, repo_service
│   ├── app.py                      # FastAPI entry point
│   ├── config.py                   # Supported languages, EXTENSION_MAP, cache/clone limits
│   ├── requirements.txt
│   └── test_*.py                   # Backend unit & API integration tests
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── OverviewView.jsx
│   │   │   ├── FileExplorerView.jsx
│   │   │   ├── RepositoryGraphView.jsx
│   │   │   ├── ImpactView.jsx
│   │   │   └── VectorSearchView.jsx
│   │   ├── App.jsx
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│   ├── SRS.md
│   └── images/
│       ├── repository-overview.png
│       ├── file-explore.png
│       ├── repository-graph.png
│       ├── impact-analysis.png
│       └── vector-search.png
│
├── test_repo_all_langs/            # Multi-language & edge-case fixture repo
├── .gitignore
├── LICENSE
└── README.md
```

---

## ⚙️ Installation & Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/joseph-tomy/opensource-navigator.git
cd opensource-navigator/opensource_navigator
```

*(Adjust the inner folder path if your clone places `backend/` and `frontend/` at the repo root.)*

### 2. Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `venv\Scripts\Activate.ps1`
- **Windows (CMD):** `venv\Scripts\activate.bat`
- **Linux / macOS:** `source venv/bin/activate`

Install dependencies and run the API:

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

- API base URL: `http://localhost:8000`
- Interactive Swagger docs: `http://localhost:8000/docs`

### 3. Frontend Setup

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

- Dashboard URL: `http://localhost:5173/`

> **Note:** `backend/requirements.txt` lists the core dependencies (`fastapi`, `uvicorn`, `pydantic`, `GitPython`, `sentence-transformers`). Ensure `faiss-cpu`, `networkx`, and `numpy` are also installed in your Python environment if setting up fresh.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API health check and version status |
| `POST` | `/repository/analyze` | Analyze a local path or GitHub URL (returns IR, static analysis, stats, and graph) |
| `DELETE` | `/repository/cache?include_clones=true` | Clear in-memory caches and optionally delete cloned repos in `backend/repositories/` |
| `GET` | `/repository/{id}/files` | List parsed files and extracted symbol metadata |
| `GET` | `/repository/{id}/graph?format=standard` | Return graph in `standard`, `react_flow`, or `cytoscape` format (`400` on invalid format) |
| `POST` | `/repository/graph` | Legacy endpoint to analyze a repo and return its graph directly |
| `GET` | `/repository/{id}/dependencies/{file_path}` | Get direct outgoing dependencies and incoming dependents |
| `GET` | `/repository/{id}/impact/{file_path}?max_depth=3` | Compute reverse-dependency blast radius |
| `GET` | `/repository/{id}/statistics` | Return language, complexity, and graph statistics summary |
| `GET` | `/repository/{id}/chunks` | Return symbol-aware code chunks generated from `RepositoryIR` |
| `GET` | `/repository/{id}/search?q=...&top_k=5` | Semantic FAISS vector search (`top_k` validated `1..50`) |
| `POST` | `/repository/{id}/search` | Semantic FAISS vector search accepting JSON body or query params |
| `POST` | `/issue/analyze` | Analyze an issue description against a cached IR or repo path |
| `POST` | `/ranking/hybrid?w_semantic=0.6&w_existing=0.2&w_graph=0.2` | Hybrid ranking combining semantic, AST/issue, and graph scores |
| `POST` | `/ranking/` | Legacy hybrid ranking wrapper |

Invalid paths, malformed GitHub URLs, empty issue descriptions, invalid graph formats, and `top_k < 1` return clean HTTP `400` / `422` errors.

---

## 🧪 Testing & Verification

### Backend Unit & Integration Tests

```bash
cd backend
python -m unittest discover -s . -p "test_*.py" -v
```

### Graph Engine Test Suite

```bash
cd backend
python -m unittest discover -s graph/tests -p "test_*.py" -v
```

### Frontend Lint & Production Build

```bash
cd frontend
npm run lint
npm run build
```

**Latest Verified Results:**
- **Backend test discovery:** `80/80` tests passing (`10.1s`)
- **Graph test suite:** `32/32` tests passing (`0.48s`)
- **Cycle detector benchmark (`backend/`):** `3.05 ms` (down from `8,618.7 ms`)
- **Frontend:** `oxlint` (`0` warnings, `0` errors) and `vite build` clean
- **Real-world GitHub test (`tiangolo/full-stack-fastapi-template`):** `223` files, `64` classes/interfaces, `404` functions/methods, `1,282` nodes, `1,630` edges, `12,277` LOC, `83` local dependencies, `0` cycles

---

## 📸 Application Screenshots

The five screenshots below correspond directly to the five core modules in the Code Radar dashboard.

### 1. 📊 Repository Overview
![Code Radar Repository Overview](docs/images/repository-overview.png)
Presents repository-level statistics, language distribution (AST vs. non-AST), complexity metrics, local dependency counts, and circular dependency status.

### 2. 📁 File Explorer
![Code Radar File Explorer](docs/images/file-explore.png)
Displays the nested repository tree and the structural elements (classes, interfaces, functions, methods, imports) extracted from the selected file.

### 3. 🕸️ Repository Knowledge Graph
![Code Radar Repository Knowledge Graph](docs/images/repository-graph.png)
Visualizes relationships between repository components with edge-type filtering, zoom controls, and outgoing connection inspection.

### 4. 💥 Dependency & Impact View
![Code Radar Dependency and Impact Analysis](docs/images/impact-analysis.png)
Identifies direct dependencies, incoming dependents, and potentially affected downstream components when a file is modified.

### 5. 🤖 AI Vector Search (FAISS)
![Code Radar AI Vector Search](docs/images/vector-search.png)
Provides semantic code retrieval with interactive hybrid ranking weights, score breakdowns, and graph relationship explanations.

---

## ⚠️ Limitations

- Static analysis cannot capture every dynamic or runtime dependency.
- Dynamically generated code or reflection may not be fully represented.
- Semantic search quality depends on the embedding model (`all-MiniLM-L6-v2`).
- Very large repositories may take noticeable time to embed on CPU.
- AST symbol extraction is limited to the implemented language parsers (regex/comment-stripped parsers for JS/TS/Java/Go/PHP/Ruby; stdlib `ast` for Python).
- Graph accuracy depends on the information extracted by the parsers and dependency resolver.

---

## 🔮 Future Improvements

- Dedicated Clear Cache button in the frontend UI wired to `DELETE /repository/cache?include_clones=true`
- Tree-sitter–based AST parsing for non-Python languages
- Improved code-specific embedding models
- Full graph-aware RAG workflows
- Incremental repository indexing and Git history analysis

---

## 🔐 Security Considerations

- GitHub URLs are strictly validated and normalized before invoking `git clone --` with non-interactive settings (`GIT_TERMINAL_PROMPT=0`).
- Clone cleanup and pruning strictly confine deletions inside `backend/repositories/` and skip symlinks.
- Never commit GitHub tokens, real `.env` files, cloned repositories, or virtual environments.
- Keep `backend/repositories/`, `backend/venv/`, and `__pycache__/` excluded via `.gitignore`.
- Avoid exposing arbitrary local filesystem paths if deploying the API publicly.

---

## 📜 License

Code Radar is distributed under the **MIT License**. See the [LICENSE](LICENSE) file for the full text.

---

## 👨‍💻 Author

**Joseph Tomy**
