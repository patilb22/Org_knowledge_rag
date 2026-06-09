# Org Knowledge GraphRAG

This project models organization knowledge as a graph so employees can ask questions that need both semantic search and structured relationship traversal.

Example questions:

- Who worked on the last compliance audit and what tools did they use?
- What decisions were made about our pricing model and who approved them?
- Which documents support the pricing model decision?
- Who has security or compliance skills and what projects did they work on?

Traditional vector RAG can retrieve relevant text, but it often misses relationships such as who authored a document, who approved a decision, or which skills belong to the people connected to a project. GraphRAG adds those relationships back into the retrieval process.

## Goal

Build a small organization knowledge graph with people, projects, skills, documents, and decisions, then compare:

1. Traditional vector-based RAG over embedded knowledge chunks.
2. GraphRAG that augments vector results with Neo4j relationship traversal.

The target app helps employees, managers, and internal agents answer organization knowledge questions from a Neo4j graph in a notebook or internal API with 95% faithfulness and 90% relevance.

## Files

| File | Description |
| --- | --- |
| `employee_graph_sample.py` | Sample organization data: people, projects, skills, documents, and decisions. |
| `reset_and_ingest_employee_graph.py` | Clears the previous sample graph from Neo4j Aura and ingests the org knowledge sample. |
| `Org_knowledge.ipynb` | Main notebook for the Org Knowledge GraphRAG workflow. |
| `org_knowledge_rag_framework.md` | Draft RAG product framing and design decisions. |
| `.env` | Local credentials for OpenAI and Neo4j Aura. Do not commit real secrets. |

## Graph Model

The sample graph uses these node labels:

- `Person`
- `Project`
- `Skill`
- `Document`
- `Decision`
- `KnowledgeChunk`

Core relationships:

```text
(Person)-[:HAS_SKILL]->(Skill)
(Person)-[:WORKED_ON]->(Project)
(Person)-[:AUTHORED]->(Document)
(Person)-[:MADE_DECISION]->(Decision)
(Document)-[:ABOUT_PROJECT]->(Project)
(Decision)-[:ABOUT_PROJECT]->(Project)
(Decision)-[:SUPPORTED_BY]->(Document)
(KnowledgeChunk)-[:ABOUT_PROJECT]->(Project)
(KnowledgeChunk)-[:FROM_DOCUMENT]->(Document)
(KnowledgeChunk)-[:FROM_DECISION]->(Decision)
```

The current sample database contains 44 nodes:

```text
Decision:        4
Document:        4
KnowledgeChunk: 8
Person:          4
Project:         4
Skill:          20
```

## Setup

Install dependencies:

```powershell
pip install -r requirements.txt
```

Or, if using the included `uv` project files:

```powershell
uv sync
```

Create or update `.env` with:

```env
OPENAI_API_KEY=your_openai_key
NEO4J_URI=neo4j+s://your-aura-host.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password
```

## Ingest The Graph

Run this script from the project folder:

```powershell
python reset_and_ingest_employee_graph.py
```

The script:

1. Drops the old `project_chunks` vector index from the earlier recruitment GraphRAG notebook.
2. Deletes old sample labels such as `Candidate`, `Company`, `Role`, `Chunk`, `Person`, `Project`, `Document`, and `Decision`.
3. Creates constraints for the org graph.
4. Ingests people, projects, skills, documents, and decisions.

This modifies your Neo4j Aura database, so only run it when you want to reset the sample graph.

## Run The Notebook

Open:

```text
Org_knowledge.ipynb
```

Run the cells top to bottom.

The notebook has three main retrieval stages:

### Stage 1: Semantic Query

The notebook embeds the user question with `text-embedding-3-small` and searches `KnowledgeChunk` nodes using the Neo4j vector index:

```text
org_knowledge_chunks
```

This produces vector-only evidence from documents and decisions.

### Stage 2: Filter And Augmented Query

The notebook starts from the semantically relevant projects and traverses the graph to collect:

- people who worked on the project
- skills those people have
- documents they authored
- decisions they made
- decision approvers
- supporting documents

This is the GraphRAG step.

### Stage 3: Generate And Compare Answers

The notebook asks the LLM to answer each question twice:

1. Vector-only answer.
2. GraphRAG answer.

It then explains why the graph helped.

The output is stored in:

```python
comparison_report
```

## Example Query Set

The notebook includes 10 sample user queries:

```text
Who worked on the last compliance audit and what tools did they use?
What decisions were made about our pricing model and who approved them?
Which people authored documents about the compliance audit?
Which documents support the pricing model decision?
Who worked on the secure portal launch and what skills do they have?
What decisions are connected to the secure portal project?
Which project used data quality checks and who owned the related runbook?
Who has security or compliance skills and what projects did they work on?
Which decisions were supported by documents written by Marcus Lee?
Across the organization, which people connect projects, documents, and decisions?
```

## Why GraphRAG Helps

Vector search is strong when the question can be answered from text similarity alone. For example, it can find a document mentioning a compliance audit.

GraphRAG is stronger when the answer depends on relationships:

- who worked on a project
- which skills those people have
- who authored a supporting document
- who approved a decision
- which document supports that decision

Those relationships are explicit graph edges, so the answer can be grounded in structure rather than inferred from similar text.

## Validation Queries

Count nodes by label:

```cypher
MATCH (n)
RETURN labels(n) AS labels, count(*) AS count
ORDER BY labels
```

Find people connected to the compliance audit:

```cypher
MATCH (person:Person)-[:WORKED_ON]->(project:Project)
WHERE toLower(project.name) CONTAINS 'compliance'
OPTIONAL MATCH (person)-[:HAS_SKILL]->(skill:Skill)
RETURN project.name AS project,
       person.name AS person,
       collect(skill.name) AS skills
ORDER BY person
```

Find pricing decisions and approvers:

```cypher
MATCH (decision:Decision)-[:ABOUT_PROJECT]->(project:Project)
WHERE toLower(project.name) CONTAINS 'pricing'
OPTIONAL MATCH (approver:Person)-[:MADE_DECISION]->(decision)
OPTIONAL MATCH (decision)-[:SUPPORTED_BY]->(doc:Document)
RETURN decision.title AS decision,
       decision.outcome AS outcome,
       collect(DISTINCT approver.name) AS approved_by,
       collect(DISTINCT doc.title) AS supporting_documents
```

## Notes

- The sample is intentionally small for teaching and debugging.
- Production data should include stronger identity resolution, document versioning, access control, and citation-level evaluation.
- The Neo4j warning about `db.index.vector.queryNodes` being deprecated is informational. The notebook still works, but future Neo4j versions may prefer the newer vector search syntax.
