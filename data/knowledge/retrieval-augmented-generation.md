# Retrieval-augmented generation

RAG answers a question by first retrieving passages from a document collection and then asking the language model to answer using only those passages. It reduces hallucination on domain questions and lets the answer cite where each claim came from.

A basic pipeline has four parts. Documents are split into chunks of a few hundred tokens, usually on sentence or paragraph boundaries with a small overlap so that a fact split across a boundary is not lost. Each chunk is embedded with a sentence-embedding model such as all-MiniLM-L6-v2, which maps text to a 384-dimensional vector. The vectors are stored in an index such as FAISS. At query time the question is embedded with the same model and the nearest chunks are returned.

Chunk size is a trade-off. Small chunks give precise matches but lose surrounding context. Large chunks keep context but dilute the embedding, so a chunk that mentions the answer once among unrelated text may not rank highly.

Cosine similarity on normalised vectors equals the inner product, which is why FAISS IndexFlatIP is commonly used after L2-normalising embeddings. A flat index compares the query against every vector; it is exact and fast enough up to roughly a million vectors. Beyond that, approximate indexes such as IVF or HNSW trade a little recall for much lower latency.

Dense retrieval struggles with exact identifiers like error codes and product names. Hybrid retrieval adds a keyword retriever such as BM25 and merges the two ranked lists, often with reciprocal rank fusion. A cross-encoder or LLM reranker can then reorder the top candidates.

A retrieval score threshold matters. Without one, the retriever always returns something, and the model will confidently answer from irrelevant passages. It is better to return nothing and let the model say the knowledge base does not cover the question.
