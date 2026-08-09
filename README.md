🚀 Code Radar

A multi-language repository analysis and AI-assisted code navigation system for understanding large software repositories.

Code Radar helps developers understand unfamiliar codebases by automatically analyzing repository structure, source-code relationships, dependencies, complexity, and graph-based relationships. It also provides semantic code search over indexed code chunks.

📌 Overview

Large open-source repositories can contain thousands of files, classes, functions, dependencies, and multiple programming languages. Understanding how these components are connected can be difficult and time-consuming.

Code Radar addresses this problem through an automated repository-analysis pipeline.

The system:

Scans a repository

Detects programming languages

Parses source files

Converts parsed information into a common Intermediate Representation (IR)

Performs static analysis

Resolves dependencies

Builds a Repository Knowledge Graph

Runs graph algorithms

Provides repository analysis through a FastAPI backend

Provides an interactive React dashboard

Supports semantic code search over indexed code chunks

✨ Core Modules

Code Radar is organized into five major modules:

📊 Repository Overview

Provides high-level statistics about the analyzed repository, including source files, classes and interfaces, functions and methods, language distribution, complexity metrics, local dependencies, Knowledge Graph nodes and edges, and circular dependency detection.

📁 File Explorer

Provides a structured view of the repository and allows developers to inspect individual files and their extracted code structure, including the repository tree, classes, interfaces, functions, methods, imports, and file metadata.

🕸️ Repository Graph

Visualizes the analyzed repository as a directed Knowledge Graph. Users can inspect relationships such as IMPORTS, CALLS, DEPENDS_ON, CONTAINS, and DEFINES, filter relationship types, and inspect incoming and outgoing connections for selected nodes.

💥 Dependency & Impact View

Calculates the potential impact of modifying a selected repository file. The module displays outgoing dependencies, incoming dependents, potentially affected components, dependency depth, and blast radius.

🤖 AI Vector Search (FAISS)

Provides semantic code search using vector similarity and the project's hybrid ranking pipeline. The search combines semantic relevance, existing structural/AST relevance, and graph relevance, allowing users to search using natural-language descriptions rather than relying only on exact symbol names.

🌐 Supported Languages

Language

Extension

Status

Python

.py

✅

JavaScript

.js

✅

TypeScript

.ts

✅

Java

.java

✅

Go

.go

✅

PHP

.php

✅

Ruby

.rb

✅

The parsers convert language-specific source structures into a common Intermediate Representation so downstream analysis does not need separate logic for every language.

🏗️ System Architecture

                     ┌──────────────────────┐
                     │ GitHub / Local Repo  │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Repository Scanner   │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Language Detection   │
                     └──────────┬───────────┘
                                │
         ┌──────────────────────┼──────────────────────┐
         │          │           │          │            │
         ▼          ▼           ▼          ▼            ▼
      Python    JavaScript   TypeScript   Java      Go/PHP/Ruby
      Parser      Parser      Parser     Parser       Parsers
         │          │           │          │            │
         └──────────┴───────────┴──────────┴────────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Intermediate         │
                     │ Representation (IR)  │
                     └──────────┬───────────┘
                                │
          ┌─────────────────────┼─────────────────────┐
          │                     │                     │
          ▼                     ▼                     ▼
   Import Analyzer      Dependency Resolver     Complexity
                                                    Analyzer
          │                     │                     │
          └─────────────────────┼─────────────────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Issue Analyzer       │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Repository Knowledge │
                     │ Graph                │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ Graph Algorithms      │
                     └──────────┬───────────┘
                                │
                   ┌────────────┴────────────┐
                   │                         │
                   ▼                         ▼
            Repository Analysis       Semantic Search
                                             │
                                             ▼
                                       Code Chunks
                                             │
                                             ▼
                                       Embeddings
                                             │
                                             ▼
                                            FAISS
                   │                         │
                   └────────────┬────────────┘
                                ▼
                     ┌──────────────────────┐
                     │ FastAPI Backend      │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌──────────────────────┐
                     │ React Dashboard      │
                     └──────────────────────┘


🔄 Repository Analysis Pipeline

Repository ↓ Scan ↓ Detect Language ↓ Parse Source Files ↓ Generate Intermediate Representation ↓ Import Analysis ↓ Dependency Resolution ↓ Complexity Analysis ↓ Issue Analysis ↓ Build Repository Knowledge Graph ↓ Run Graph Algorithms ↓ Ranking / Search ↓ FastAPI ↓ React Dashboard

📁 Repository and Folder Handling

The repository scanner recursively searches through nested directories.

Example:

repository/ │ ├── app.py │ ├── auth/ │ ├── login.py │ └── models.py │ ├── services/ │ ├── user/ │ │ ├── service.py │ │ └── validator.py │ │ │ └── database/ │ └── connection.py │ └── tests/ └── test_auth.py

Relative file paths are retained so that files with identical names in different folders remain distinguishable.

🧩 Intermediate Representation

Different programming languages have different syntax and AST structures.

Code Radar converts language-specific parser results into a common Intermediate Representation.

Python AST ───────────┐ Java AST ─────────────┤ JavaScript AST ───────┤ TypeScript AST ───────┤ Go AST ───────────────┤ PHP AST ──────────────┤ Ruby AST ─────────────┤ ▼ Intermediate Representation │ ┌─────────────┼─────────────┐ ▼ ▼ ▼ Analyzers Graph Ranking

The IR can represent concepts such as:

Files

Classes

Functions

Methods

Interfaces

Variables

Imports

Calls

Comments

Metadata

🔍 Static Analysis

Import Analysis

Identifies imported modules and symbols.

Dependency Resolution

Distinguishes local repository dependencies from external modules.

Example:

auth.py │ ├── models.py → Local ├── database.py → Local └── requests → External

Complexity Analysis

Analyzes structural complexity using the metrics supported by the project's complexity analyzer.

Issue Analysis

Analyzes issue descriptions and helps identify potentially relevant repository elements using the implemented issue-analysis and ranking pipeline.

🕸️ Repository Knowledge Graph

The Repository Knowledge Graph represents relationships between repository components.

             ┌──────────┐
             │  app.py  │
             └────┬─────┘
                  │
              IMPORTS
                  │
      ┌───────────┴───────────┐
      ▼                       ▼
 ┌──────────┐           ┌──────────┐
 │ auth.py  │           │ api.py   │
 └────┬─────┘           └──────────┘
      │
  DEPENDS_ON
      │
      ▼


┌──────────────┐ │ database.py │ └──────┬───────┘ │ USES │ ▼ ┌──────────┐ │ models.py│ └──────────┘

Possible graph entities include:

Files

Classes

Functions

Methods

Modules

Possible relationships include:

IMPORTS

DEPENDS_ON

CALLS

CONTAINS

📊 Graph Algorithms

The graph layer supports repository relationship analysis.

Examples include:

Breadth-First Search

Depth-First Search

Dependency traversal

Reverse dependency traversal

Path analysis

Cycle detection

Impact analysis

🤖 Semantic Code Search

Semantic search allows users to search for code using natural-language descriptions instead of requiring exact symbol names.

Code ↓ Code Chunk ↓ Embedding Model ↓ Vector ↓ FAISS

Example query:

Where is password reset implemented?

Example results:

auth/password_service.py reset_password()

auth/controller.py reset_password_request()

user/repository.py update_password()

🏆 Ranking

The ranking layer prioritizes potentially relevant repository elements.

Conceptually:

Semantic Relevance + AST / Code Structure + Graph Relationships ↓ Final Ranking

If explicit weights are implemented, document the actual values used by the current ranking engine.

🧱 Backend Architecture

backend/ │ ├── analyzers/ │ ├── ast_parser.py │ ├── file_scanner.py │ ├── import_analyzer.py │ ├── dependency_resolver.py │ ├── complexity_analyzer.py │ ├── issue_analyzer.py │ └── language_detector.py │ ├── embeddings/ │ └── embedding_service.py │ ├── ir/ │ ├── models.py │ ├── validators.py │ └── converter.py │ ├── models/ ├── ranking/ ├── repositories/ ├── routers/ ├── schemas/ │ ├── services/ │ ├── github_service.py │ ├── repo_service.py │ └── analysis_service.py │ ├── config.py ├── app.py └── requirements.txt

🎨 Frontend Architecture

React Application │ ├── Repository Dashboard ├── File Explorer ├── Repository Graph ├── Dependency Analysis ├── Impact Analysis └── Semantic Search │ ▼ FastAPI

🛠️ Tech Stack

Backend

Python

FastAPI

Language parsers / AST analysis

Intermediate Representation

Repository Knowledge Graph

Graph algorithms

Sentence Transformers

FAISS

Frontend

React

Vite

JavaScript / TypeScript

Development

Git

GitHub

Python virtual environment

npm

⚙️ Installation

Clone the Repository

git clone https://github.com/your-username/code-radar.git cd code-redar

Backend Setup

cd backend python -m venv venv

Windows

venv\Scripts\activate

Linux / macOS

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Run Backend

uvicorn app:app --reload

Backend:

http://localhost:8000

FastAPI documentation:

http://localhost:8000/docs

⚛️ Frontend Setup

Open a second terminal:

cd frontend npm install npm run dev

The frontend dashboard runs at:

http://localhost:5173/

📡 API Endpoints Reference

Method

Endpoint

Description

GET

/

API health check and version status

POST

/repository/analyze

Scans, parses, analyzes, and builds the repository knowledge graph

GET

/repository/{id}/graph

Returns nodes and edges for Knowledge Graph rendering

GET

/repository/{id}/search

Executes semantic similarity search over indexed code chunks

POST

/ranking/hybrid

Runs the implemented hybrid ranking strategy

GET

/repository/{id}/impact/{file_path}

Computes the dependency impact/blast radius

Keep an endpoint in this table only if it is implemented and working in the current backend.

🔎 Example Workflow

Provide a GitHub/local repository ↓

Repository is scanned ↓

Languages are detected ↓

Source files are parsed ↓

Parsed data is converted into IR ↓

Dependencies and complexity are analyzed ↓

Repository Knowledge Graph is constructed ↓

Graph algorithms analyze relationships ↓

Results are exposed through FastAPI ↓

React dashboard visualizes the results

🧪 Testing & Verification

Run Backend Unit Tests

cd backend python -m unittest discover -p "test_*.py"

Build Production Frontend Bundle

cd frontend npm run build

📸 Application Screenshots

The following screenshots correspond directly to the five core modulesavailable in the Code Radar dashboard.

📊 Repository Overview

The overview presents repository-level statistics, language distribution,complexity information, dependency counts, and Knowledge Graph statistics.

Markdown used:

📁 File Explorer

The File Explorer displays the repository tree and the structural elementsdetected inside the selected source file.

Markdown used:

🕸️ Repository Knowledge Graph

The Knowledge Graph visualizes relationships between repository componentsand supports relationship filtering and connection inspection.

Markdown used:

💥 Dependency & Impact View

The Impact View identifies dependencies, dependents, and potentiallyaffected components when a repository file is changed.

Markdown used:

🤖 AI Vector Search (FAISS)

The AI Vector Search module provides semantic retrieval and hybrid rankingusing semantic, structural, and graph-related signals.

Markdown used:

📁 Required Screenshot Folder

Your repository should contain:

Code-Radar/ │ ├── docs/ │ └── images/ │ ├── repository-overview.png │ ├── file-explore.png │ ├── repository-graph.png │ ├── impact-analysis.png │ └── vector-search.png │ ├── backend/ ├── frontend/ ├── LICENSE └── README.md

GitHub will automatically render the images when the paths in theMarkdown point to these files relative to README.md.

⚠️ Limitations

Static analysis cannot identify every runtime dependency.

Dynamically generated code may not be fully represented.

Semantic search quality depends on the embedding model.

Very large repositories may require significant processing time.

Language support is limited to the implemented parsers.

Graph accuracy depends on information extracted by the parsers and analyzers.

🔮 Future Improvements

Additional programming languages

Improved code embedding models

Hybrid keyword + semantic retrieval

Graph-aware retrieval

Retrieval-Augmented Generation (RAG)

Improved issue-to-code localization

Incremental repository indexing

Improved ranking strategies

Repository history analysis

Cloud deployment

These are future enhancements and should not be interpreted as currently implemented features.

🎓 Research Relevance

Code Radar combines concepts from:

Program analysis

Source-code parsing

Intermediate representations

Software dependency analysis

Knowledge graphs

Graph algorithms

Code search

Semantic embeddings

Repository-level developer tools

The system can be evaluated using repository-analysis and code-search tasks.

📊 Evaluation

Repository Analysis

Possible evaluation metrics:

File detection accuracy

Language detection accuracy

Parser success rate

Dependency resolution accuracy

Graph construction accuracy

Semantic Search

Possible metrics:

Top-1 accuracy

Top-3 accuracy

Top-5 accuracy

Relevant-file retrieval rate

🔐 Security Considerations

Validate repository paths before processing local repositories.

Avoid allowing arbitrary filesystem access through API parameters.

Never commit GitHub tokens or other secrets.

Store secrets in environment variables.

Do not commit real .env files.

📜 License

Distributed under the MIT License.

See LICENSE for the complete license text.

👨‍💻 Author

Joseph Tomy

⭐ Project Summary

Code Radar provides a structured way to understand unfamiliar software repositories.

The core architecture combines:

Multi-Language Parsing + Intermediate Representation + Static Analysis + Dependency Analysis + Repository Knowledge Graph + Graph Algorithms + Semantic Code Search + FastAPI + React

The goal is to reduce the time developers spend manually navigating large and unfamiliar codebases and provide a unified interface for repository understanding and code discovery.

📸 Application Screenshots

The following screenshots correspond directly to the five core modulesavailable in the Code Radar dashboard.

1. 📊 Repository Overview



The overview presents repository-level statistics, language distribution,complexity information, dependency counts, and Knowledge Graph statistics.

2. 📁 File Explorer



The File Explorer displays the repository tree and the structural elementsdetected inside the selected source file.

3. 🕸️ Repository Knowledge Graph



The Knowledge Graph visualizes relationships between repository componentsand supports relationship filtering and connection inspection.

4. 💥 Dependency & Impact View



The Impact View identifies dependencies, dependents, and potentially affectedcomponents when a repository file is changed.

5. 🤖 AI Vector Search (FAISS)



The AI Vector Search module provides semantic retrieval and hybrid rankingusing semantic, structural, and graph-related signals.
