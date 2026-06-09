# Org Knowledge GraphRAG Framework Draft

## One-Liner

My RAG app helps employees, managers, and internal agents answer organization knowledge questions from a Neo4j graph of people, projects, skills, documents, and decisions in a notebook or internal API with 95% faithfulness and 90% answer relevance.

Latency target: return the first complete answer in under 8 seconds for normal queries over the sample org knowledge graph.

## Worked Example

My RAG app helps employees answer questions like "Who worked on the last compliance audit and what tools did they use?" from a Neo4j organization knowledge graph containing people, projects, skills, documents, and decisions in a notebook or internal API with 95% faithfulness.

## Framework

| Field | Fill in |
| --- | --- |
| Use case | The app answers cross-functional organization knowledge questions for employees, managers, and internal agents. It shows up first in `Org_knowledge.ipynb`, and could later become a Slack bot, internal search widget, or API. |
| Corpus | The corpus is a Neo4j knowledge graph built from employee records, project summaries, skill tags, four short documents, and four decision records. The current sample has 44 nodes across `Person`, `Project`, `Skill`, `Document`, `Decision`, and `KnowledgeChunk`, with the source of truth owned by the internal operations or knowledge management team. |
| Ingestion + cleaning | Data is loaded from `employee_graph_sample.py` into Neo4j using `reset_and_ingest_employee_graph.py`. Cleaning is minimal for the sample, but production ingestion should normalize names, strip markup from documents, remove boilerplate, validate IDs, and deduplicate people, projects, skills, documents, and decisions before graph creation. |
| Ingestion + freshness | The sample is manually refreshed by rerunning `python reset_and_ingest_employee_graph.py`. In production, employee/project metadata should refresh daily, while documents and decisions should refresh within 1 hour of source updates. |
| Chunking + embedding | Documents and decisions are converted into `KnowledgeChunk` nodes, with one small chunk per source record in the sample. For production, use semantic chunking around 300 to 600 tokens with overlap only when sections are long, and embed with `text-embedding-3-small` for a cost-effective baseline. |
| Retrieve | Neo4j stores both the graph and vector embeddings. Stage 1 uses dense vector retrieval over `KnowledgeChunk` nodes with top-k around 5, then Stage 2 augments results by traversing graph relationships to connected people, projects, skills, documents, decisions, approvers, and supporting documents. |

## Success Metrics

| Metric | Target |
| --- | --- |
| Faithfulness | 95% of generated claims must be supported by retrieved graph or document evidence. |
| Relevance | 90% of answers should directly address the user's question without unrelated graph context. |
| Latency | Complete answer under 8 seconds for normal internal questions. |
| Citation coverage | 100% of answers should include at least one cited document, decision, project, or graph relationship. |

## Example Questions

- Who worked on the last compliance audit and what tools did they use?
- What decisions were made about our pricing model and who approved them?
- Which people authored documents about the compliance audit?
- Which documents support the pricing model decision?
- Who worked on the secure portal launch and what skills do they have?
- What decisions are connected to the secure portal project?
- Which project used data quality checks and who owned the related runbook?
- Who has security or compliance skills and what projects did they work on?
- Which decisions were supported by documents written by Marcus Lee?
- Across the organization, which people connect projects, documents, and decisions?
