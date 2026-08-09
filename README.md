🚀 Code Radar

AI-Powered Multi-Language Repository Radar & Graph Intelligence Platform

Code Radar is a multi-language repository analysis and AI-assisted codenavigation system designed to help developers understand large and unfamiliarsoftware repositories.

It analyzes repository structure, source-code relationships, dependencies,complexity, and graph-based relationships, and provides semantic code searchover indexed code chunks.

📚 Table of Contents

Overview

Core Modules

Supported Languages

Intermediate Representation

System Architecture

Repository Analysis Pipeline

Repository and Folder Handling

Static Analysis

Repository Knowledge Graph

Graph Algorithms

Semantic Code Search

Hybrid Ranking

Tech Stack

Project Structure

Installation

API Endpoints

Example Workflow

Testing and Verification

Application Screenshots

Limitations

Future Improvements

Security Considerations

License

Author

📌 Overview

Large software repositories can contain thousands of files, classes,functions, dependencies, and multiple programming languages. Understandinghow these components are connected can be difficult and time-consuming.

Code Radar addresses this problem through an automated repository-analysispipeline:

Repository
    ↓
Repository Scanner
    ↓
Language Detection
    ↓
Multi-Language AST Parsing
    ↓
Intermediate Representation (IR)
    ↓
Static Analysis
    ↓
Dependency Resolution
    ↓
Repository Knowledge Graph
    ↓
Graph Algorithms
    ↓
Semantic / Hybrid Search
    ↓
FastAPI Backend
    ↓
React Dashboard

✨ Core Modules

Code Radar is organized into five major modules.

1. 📊 Repository Overview

Provides high-level statistics about the analyzed repository, including:

Source files scanned

Classes and interfaces

Functions and methods

Programming-language distribution

Complexity metrics

Local dependencies

Knowledge Graph nodes and edges

Circular dependency detection

2. 📁 File Explorer

Provides a structured view of the repository and allows developers toinspect individual files and their extracted code structure, including:

Repository tree

File paths

Programming language

Classes

Interfaces

Functions

Methods

Imports

File metadata

3. 🕸️ Repository Graph

Visualizes the analyzed repository as a directed Knowledge Graph.

The graph represents relationships such as:

IMPORTS

CALLS

DEPENDS_ON

CONTAINS

DEFINES

Users can filter relationship types and inspect incoming and outgoingconnections for selected nodes.

4. 💥 Dependency & Impact View

Calculates the potential impact of modifying a selected repository file.

It provides:

Outgoing dependencies

Incoming dependents

Potentially affected components

Dependency depth

Reverse-dependency traversal

Change-impact / blast-radius information

5. 🤖 AI Vector Search (FAISS)

Provides semantic code search using vector similarity and the project'shybrid ranking pipeline.

The ranking combines:

Semantic relevance

Existing structural / AST relevance

Graph relevance

This allows developers to search using natural-language descriptionsinstead of relying only on exact symbol names.

🌐 Supported Languages

Code Radar currently supports the following source languages:

Language

Extension

Status

Python

.py

✅ Supported

JavaScript

.js

✅ Supported

TypeScript

.ts

✅ Supported

Java

.java

✅ Supported

Go

.go

✅ Supported

PHP

.php

✅ Supported

Ruby

.rb

✅ Supported

The language-specific parsers convert source structures into a commonIntermediate Representation so downstream analysis can operate on alanguage-independent model.

🧱 Intermediate Representation

Different programming languages have different syntax and AST structures.

Code Radar converts language-specific parser results into a commonIntermediate Representation (IR).

Python AST ─────────────┐
Java AST ───────────────┤
JavaScript AST ─────────┤
TypeScript AST ─────────┤
Go AST ────────────────┤
PHP AST ───────────────┤
Ruby AST ──────────────┤
                        ▼
              ┌───────────────────┐
              │ Intermediate      │
              │ Representation    │
              │ (IR)              │
              └─────────┬─────────┘
                        │
             ┌──────────┼──────────┐
             ▼          ▼          ▼
         Analyzers    Graph      Ranking

The IR can represent concepts such as:

Files

Classes

Interfaces

Functions

Methods

Variables

Imports

Calls

Comments

Metadata

This provides a common structure for downstream analysis without requiringevery analyzer to contain separate logic for every supported language.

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
             ┌────────────────────┼────────────────────┐
             │                    │                    │
             ▼                    ▼                    ▼
          Python              JavaScript          TypeScript
          Parser                Parser               Parser
             │                    │                    │
             ├──────────────┬─────┴────────────┬───────┤
                            ▼
                   Java / Go / PHP / Ruby
                         Parsers
                            │
                            ▼
                ┌─────────────────────────┐
                │ Intermediate            │
                │ Representation (IR)     │
                └────────────┬────────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
       Import Analyzer  Dependency      Complexity
                        Resolver         Analyzer
              │              │              │
              └──────────────┼──────────────┘
                             ▼
                   ┌───────────────────┐
                   │ Issue Analyzer    │
                   └─────────┬─────────┘
                             │
                             ▼
                 ┌────────────────────────┐
                 │ Repository Knowledge   │
                 │ Graph                  │
                 └────────────┬───────────┘
                              │
                              ▼
                 ┌────────────────────────┐
                 │ Graph Algorithms       │
                 └────────────┬───────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                    ▼                   ▼
             Repository Analysis   Semantic Search
                                         │
                                         ▼
                                   Code Chunks
                                         │
                                         ▼
                                    Embeddings
                                         │
                                         ▼
                                       FAISS
                    │                   │
                    └─────────┬─────────┘
                              ▼
                   ┌─────────────────────┐
                   │ FastAPI Backend     │
                   └──────────┬──────────┘
                              │
                              ▼
                   ┌─────────────────────┐
                   │ React Dashboard     │
                   └─────────────────────┘

🔄 Repository Analysis Pipeline

Repository
    ↓
Scan Repository
    ↓
Detect Programming Languages
    ↓
Parse Source Files
    ↓
Generate Intermediate Representation
    ↓
Import Analysis
    ↓
Dependency Resolution
    ↓
Complexity Analysis
    ↓
Issue Analysis
    ↓
Build Repository Knowledge Graph
    ↓
Run Graph Algorithms
    ↓
Ranking / Semantic Search
    ↓
FastAPI
    ↓
React Dashboard

📁 Repository and Folder Handling

The repository scanner recursively searches through nested directories.

For example:

repository/
│
├── app.py
│
├── auth/
│   ├── login.py
│   └── models.py
│
├── services/
│   └── user/
│       ├── service.py
│       └── validator.py
│
├── database/
│   └── connection.py
│
└── tests/
    └── test_auth.py

Nested folders are therefore included in repository analysis.

Relative file paths are retained so files with identical names in differentdirectories remain distinguishable.

🔍 Static Analysis

Import Analysis

Identifies imported modules and symbols.

Example:

auth.py
├── models.py      → Local
├── database.py    → Local
└── requests       → External

Dependency Resolution

Resolves imports and distinguishes local repository dependencies fromexternal modules.

Complexity Analysis

Analyzes structural complexity using the metrics supported by the project'scomplexity analyzer.

Issue Analysis

Analyzes issue descriptions and helps identify potentially relevantrepository elements using the implemented issue-analysis and rankingpipeline.

🕸️ Repository Knowledge Graph

The Repository Knowledge Graph represents relationships between repositorycomponents.

Example:

              ┌──────────┐
              │  app.py  │
              └────┬─────┘
                   │
                IMPORTS
                   │
          ┌────────┴────────┐
          ▼                 ▼
     ┌──────────┐      ┌──────────┐
     │ auth.py  │      │  api.py  │
     └────┬─────┘      └──────────┘
          │
       DEPENDS_ON
          │
          ▼
     ┌────────────┐
     │ database.py│
     └──────┬─────┘
            │
           USES
            │
            ▼
      ┌──────────┐
      │ models.py│
      └──────────┘

Graph Entities

Possible graph entities include:

Files

Classes

Functions

Methods

Modules

Repository

Graph Relationships

Possible relationships include:

IMPORTS

DEPENDS_ON

CALLS

CONTAINS

DEFINES

📊 Graph Algorithms

The graph layer supports repository relationship analysis.

Implemented graph analysis includes concepts such as:

Breadth-First Search

Depth-First Search

Dependency traversal

Reverse dependency traversal

Path analysis

Cycle detection

Impact analysis

These algorithms are used to understand relationships between repositorycomponents and to estimate the possible impact of changing a component.

🤖 Semantic Code Search

Semantic search allows developers to search for code using natural-languagedescriptions instead of requiring exact symbol names.

Code
  ↓
Code Chunk
  ↓
Embedding Model
  ↓
Vector
  ↓
FAISS

Example query:

Where is password reset implemented?

Possible results:

1. auth/password_service.py
   reset_password()

2. auth/controller.py
   reset_password_request()

3. user/repository.py
   update_password()

🏆 Hybrid Ranking

Code Radar combines multiple signals to prioritize potentially relevantrepository elements.

Conceptually:

Semantic Relevance
        +
AST / Structural Relevance
        +
Graph Relevance
        ↓
Final Ranking

The exact weights should be kept consistent with the values implemented bythe current ranking engine.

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

📁 Project Structure

code-radar/
│
├── backend/
│   ├── analyzers/
│   ├── ir/
│   ├── models/
│   ├── ranking/
│   ├── repositories/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── config.py
│   ├── app.py
│   └── requirements.txt
│
├── frontend/
│
├── docs/
│   └── images/
│       ├── repository-overview.png
│       ├── file-explore.png
│       ├── repository-graph.png
│       ├── impact-analysis.png
│       └── vector-search.png
│
├── LICENSE
└── README.md

⚙️ Installation

1. Clone the Repository

Replace the URL with your actual GitHub repository URL:

git clone https://github.com/your-username/code-radar.git
cd code-radar

2. Backend Setup

cd backend
python -m venv venv

Windows

venv\Scripts\activate

Linux / macOS

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

3. Run Backend

uvicorn app:app --reload

Backend:

http://localhost:8000

FastAPI documentation:

http://localhost:8000/docs

4. Frontend Setup

Open a second terminal:

cd frontend
npm install
npm run dev

The frontend dashboard runs at:

http://localhost:5173/

📡 API Endpoints

Keep this table synchronized with the endpoints currently implemented inthe backend.

Method

Endpoint

Description

GET

/

API health check and version status

POST

/repository/analyze

Scans, parses, analyzes, and builds the repository Knowledge Graph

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

Computes dependency impact / blast radius

Note: Only keep an endpoint in this table if it is implemented andworking in the current backend.

🔎 Example Workflow

1. Provide a GitHub or local repository
              ↓
2. Repository is scanned
              ↓
3. Languages are detected
              ↓
4. Source files are parsed
              ↓
5. Parsed data is converted into IR
              ↓
6. Dependencies and complexity are analyzed
              ↓
7. Repository Knowledge Graph is constructed
              ↓
8. Graph algorithms analyze relationships
              ↓
9. Semantic / hybrid search ranks relevant code
              ↓
10. FastAPI exposes the results
              ↓
11. React dashboard visualizes the analysis

🧪 Testing & Verification

Run Backend Unit Tests

cd backend
python -m unittest discover -p "test_*.py"

Build Production Frontend

cd frontend
npm run build

📸 Application Screenshots

The five screenshots below correspond directly to the five core modules inthe Code Radar dashboard.

Screenshot files

docs/
└── images/
    ├── repository-overview.png
    ├── file-explore.png
    ├── repository-graph.png
    ├── impact-analysis.png
    └── vector-search.png

Important: The image paths are relative to README.md. Keep thedocs/images/ folder at the same repository level as README.md.



The following screenshots correspond directly to the five core modulesavailable in the Code Radar dashboard.

1. 📊 Repository Overview



Markdown:

![Code Radar Repository Overview](docs/images/repository-overview.png)

The Repository Overview presents repository-level statistics, languagedistribution, complexity information, dependency counts, and Knowledge Graphstatistics.

2. 📁 File Explorer



Markdown:

![Code Radar File Explorer](docs/images/file-explore.png)

The File Explorer displays the repository tree and the structural elementsdetected inside the selected source file.

3. 🕸️ Repository Knowledge Graph



Markdown:

![Code Radar Repository Knowledge Graph](docs/images/repository-graph.png)

The Knowledge Graph visualizes relationships between repository componentsand supports relationship filtering and connection inspection.

4. 💥 Dependency & Impact View



Markdown:

![Code Radar Dependency and Impact Analysis](docs/images/impact-analysis.png)

The Impact View identifies dependencies, dependents, and potentially affectedcomponents when a repository file is changed.

5. 🤖 AI Vector Search (FAISS)



Markdown:

![Code Radar AI Vector Search](docs/images/vector-search.png)

The AI Vector Search module provides semantic retrieval and hybrid rankingusing semantic, structural, and graph-related signals.

⚠️ Limitations

Static analysis cannot identify every runtime dependency.

Dynamically generated code may not be fully represented.

Semantic search quality depends on the embedding model.

Very large repositories may require significant processing time.

Language support is limited to the implemented parsers.

Graph accuracy depends on information extracted by the parsers andanalyzers.

🔮 Future Improvements

Improved code embedding models

Graph-aware retrieval and RAG

Incremental repository indexing

Improved ranking strategies

Repository history analysis

These are future enhancements and should not be interpreted as currentlyimplemented features.

🔐 Security Considerations

Validate repository paths before processing local repositories.

Avoid allowing arbitrary filesystem access through API parameters.

Never commit GitHub tokens or other secrets.

Store secrets in environment variables.

Do not commit real .env files.

📜 License

Code Radar is distributed under the MIT License.

See the LICENSE file for the complete license text.

👨‍💻 Author

Joseph Tomy

⭐ Project Summary

Code Radar provides a structured way to understand unfamiliar softwarerepositories.

The core architecture combines:

Multi-Language Parsing
        +
Intermediate Representation
        +
Static Analysis
        +
Dependency Analysis
        +
Repository Knowledge Graph
        +
Graph Algorithms
        +
Semantic Code Search
        +
FastAPI
        +
React

The goal is to reduce the time developers spend manually navigating largeand unfamiliar codebases and provide a unified interface for repositoryunderstanding, dependency exploration, impact analysis, and code discovery.
