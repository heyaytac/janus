# Legal RAG System — Project Plan

## Overview

A legal research and analysis tool powered by Claude (Anthropic API) that uses Retrieval-Augmented Generation to help users research case law, interpret statutes, analyze legal documents, and get structured legal reasoning — all grounded in actual legal sources.

---

## Core Capabilities

### 1. Legal Document Ingestion
- Upload and parse legal documents: court opinions, statutes, contracts, regulations, briefs
- Support formats: PDF (court filings), HTML (online legal databases), TXT, DOCX
- Extract structured metadata: jurisdiction, court level, date, parties, judges, citations
- Handle legal citation formats (e.g., "Brown v. Board of Education, 347 U.S. 483 (1954)")

### 2. Legal Knowledge Base
- Chunk documents intelligently — by section, paragraph, or legal argument (not arbitrary token windows)
- Store embeddings in a vector database for semantic retrieval
- Maintain a citation graph: which cases cite which, how statutes reference each other
- Tag documents by: jurisdiction, area of law, court level, date range, relevance

### 3. Legal Research Assistant
- Natural language queries: "What are the key precedents for wrongful termination in California?"
- Retrieves relevant passages from the knowledge base
- Claude synthesizes an answer grounded in retrieved sources
- Every claim includes a citation back to the source document and passage
- Supports follow-up questions in conversational context

### 4. Document Analysis
- Upload a contract or legal brief for analysis
- Identify key clauses, potential risks, unusual terms
- Compare against standard templates or precedent
- Flag ambiguous language or missing provisions

### 5. Legal Argument Builder
- Given a legal question and a position, build a structured argument
- Find supporting case law and counter-arguments
- Output in standard legal memo format (IRAC: Issue, Rule, Application, Conclusion)

---

## Technical Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Frontend (Vue.js)                   │
│  ┌───────────┐  ┌───────────┐  ┌─────────────────┐  │
│  │  Research  │  │  Document │  │    Argument     │  │
│  │   Chat     │  │  Analyzer │  │    Builder      │  │
│  └─────┬─────┘  └─────┬─────┘  └───────┬─────────┘  │
└────────┼──────────────┼────────────────┼─────────────┘
         │              │                │
         ▼              ▼                ▼
┌─────────────────────────────────────────────────────┐
│               Backend API (Flask)                    │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │            RAG Pipeline                       │   │
│  │  Query → Retrieve → Rerank → Augment → Generate│  │
│  └──────────────────────────────────────────────┘   │
│                                                      │
│  ┌──────────────┐  ┌──────────┐  ┌──────────────┐  │
│  │  Document     │  │ Citation │  │  Legal       │  │
│  │  Processor    │  │ Parser   │  │  Chunker     │  │
│  └──────────────┘  └──────────┘  └──────────────┘  │
└──────────┬──────────────┬───────────────┬────────────┘
           │              │               │
     ┌─────▼─────┐  ┌────▼────┐   ┌──────▼──────┐
     │  Claude    │  │ Vector  │   │  Document   │
     │ (Anthropic │  │   DB    │   │   Store     │
     │   API)     │  │(pgvector│   │ (filesystem │
     │            │  │ / Chroma)│   │  or S3)     │
     └───────────┘  └─────────┘   └─────────────┘
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1-2)

**Document Ingestion Pipeline**
- PDF parser for court opinions and legal filings (PyMuPDF or pdfplumber)
- Legal citation extractor using regex patterns for common formats
  - Federal: "123 F.3d 456", "123 U.S. 456"
  - State: "123 Cal.App.4th 456"
  - Statutes: "42 U.S.C. § 1983"
- Legal-aware text chunker that splits on:
  - Section headings ("I. BACKGROUND", "II. ANALYSIS")
  - Paragraph boundaries
  - Legal argument boundaries (not mid-sentence)
- Metadata extraction: parties, court, date, judge, disposition

**Storage Layer**
- Vector database setup (pgvector with PostgreSQL, or ChromaDB for simpler start)
- Embedding generation using a suitable model (Voyage AI legal embeddings or similar)
- Document metadata store (SQLite or PostgreSQL)
- File storage for original documents

### Phase 2: Core RAG (Week 3-4)

**Retrieval Pipeline**
- Semantic search over legal document chunks
- Hybrid search: combine vector similarity with keyword/citation matching
- Reranking: use Claude to score relevance of retrieved passages to the query
- Citation-aware retrieval: when a case is mentioned, pull its full context

**Generation Pipeline**
- System prompt engineered for legal reasoning:
  - Always cite sources
  - Distinguish between binding and persuasive authority
  - Note jurisdiction relevance
  - Flag when information may be outdated
- Structured output for legal memos (IRAC format)
- Conversation memory for follow-up research questions

**Claude Integration**
- Use the existing `LLMClient` pattern from MiroFish, extended with:
  - Longer context windows (Claude supports 200K tokens)
  - Streaming responses for long legal analyses
  - Tool use for citation lookup during generation

### Phase 3: Document Analysis (Week 5-6)

**Contract/Brief Analyzer**
- Upload a document for clause-by-clause analysis
- Compare against known templates or standards
- Risk scoring for unusual or missing provisions
- Plain-language summaries of complex legal text

**Argument Builder**
- Input: legal question + position (plaintiff/defendant)
- Claude searches the knowledge base for supporting precedent
- Generates structured legal memo with:
  - Issue statement
  - Applicable rules and statutes
  - Application to facts
  - Conclusion
  - Counter-arguments and rebuttals

### Phase 4: Frontend (Week 7-8)

**Research Interface**
- Chat-based research assistant with source panel
- Click any citation to view the full source document
- Save and organize research sessions
- Export research memos as PDF/DOCX

**Document Upload & Management**
- Drag-and-drop document upload
- Browse knowledge base by jurisdiction, topic, date
- Visual citation graph (D3.js — can reuse MiroFish's frontend dependency)

---

## Key Technical Decisions

### Vector Database
| Option | Pros | Cons |
|--------|------|------|
| **ChromaDB** | Simple setup, good for prototyping | Limited scaling |
| **pgvector** | Production-ready, SQL integration | Requires PostgreSQL |
| **Pinecone** | Managed, scalable | Cost, vendor lock-in |

**Recommendation:** Start with ChromaDB for MVP, migrate to pgvector for production.

### Embedding Model
| Option | Pros | Cons |
|--------|------|------|
| **Voyage Law-2** | Purpose-built for legal text | API cost |
| **OpenAI text-embedding-3-large** | High quality, widely used | Requires OpenAI key |
| **BGE-large** | Free, self-hosted | Lower legal domain accuracy |

**Recommendation:** Voyage Law-2 if budget allows, BGE-large for self-hosted.

### Chunking Strategy
Legal documents have clear structure — use it:
```
Court Opinion → Split by section (Background, Analysis, Holding, Dissent)
  → Each section split by paragraph
    → Long paragraphs split at sentence boundaries (~500 tokens target)
      → Overlap: include section header + previous paragraph summary
```

---

## Data Sources to Consider

- **Public court opinions:** CourtListener (free API), Google Scholar (case law)
- **Federal statutes:** U.S. Code via GovInfo API
- **State statutes:** State legislature websites
- **Regulations:** Federal Register, Code of Federal Regulations
- **User uploads:** Client-specific contracts, briefs, filings

---

## Important Disclaimers to Build In

The system must prominently display:
1. "This is a legal research tool, not a substitute for professional legal advice"
2. "Information may be outdated — always verify currency of cited sources"
3. "AI-generated analysis may contain errors — review all citations"
4. Jurisdiction warnings when results cross state/federal boundaries
5. Date stamps on all retrieved sources

---

## Estimated Dependencies

```
# Backend (Python)
anthropic>=0.39.0          # Claude API
flask>=3.0.0               # Web framework
chromadb>=0.4.0             # Vector database (MVP)
pdfplumber>=0.10.0          # PDF parsing
python-docx>=1.0.0          # DOCX parsing
eyecite>=2.6.0              # Legal citation extraction
sentence-transformers>=2.0  # Embeddings (if self-hosted)
python-dotenv>=1.0.0        # Config

# Frontend (reuse MiroFish stack)
vue@3, vite, axios, d3
```

---

## Estimated Timeline

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| 1. Foundation | 2 weeks | Document ingestion + storage |
| 2. Core RAG | 2 weeks | Working research assistant |
| 3. Analysis | 2 weeks | Contract analyzer + argument builder |
| 4. Frontend | 2 weeks | Full UI |
| **Total** | **~8 weeks** | **Complete MVP** |

---

## What Makes This Different from ChatGPT + Legal Prompt

1. **Grounded in your documents** — not hallucinated case law (a real problem with LLMs)
2. **Citation tracking** — every claim links back to a specific passage in a real document
3. **Jurisdiction-aware** — distinguishes California law from New York law
4. **Persistent knowledge base** — upload once, research forever
5. **Structured output** — legal memo format, not chat responses
