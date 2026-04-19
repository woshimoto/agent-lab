# RAG and Tool Use Notes

Retrieval augmented generation reduces hallucination by grounding model output
in a searchable knowledge base. A simple TF-IDF index is often enough for a
small local demo because it is deterministic, dependency-free, and easy to
inspect. Production systems can swap the retriever for embedding vectors,
hybrid search, reranking, or knowledge graph traversal.

Tools should be registered behind a stable interface. The agent should not know
whether search comes from local files, a vector database, or an external API.
The same pattern applies to artifact writing, memory lookup, browser actions,
and code execution.

Tool boundaries matter. File-writing tools should restrict output paths to a
workspace directory. Risky tools should require explicit policy checks,
argument validation, and trace logging.
