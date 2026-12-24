# Vector databases and indexes

A vector index stores embeddings and returns the nearest neighbours of a query vector. FAISS is a library from Meta that runs in-process; it has no server, no persistence layer beyond writing the index to a file, and no metadata filtering. The application keeps metadata such as the source document and chunk text alongside, keyed by the vector's position.

Dedicated vector databases such as Weaviate, Qdrant, Milvus and Chroma add a server or embedded process, metadata filters, updates and deletes, and replication. They are worth it when several services share an index or when the collection changes often.

Deleting from a flat FAISS index means rebuilding it without the removed vectors, which is fine for small collections. IndexIDMap allows removal by id for larger ones.

Embedding models must match between indexing and querying. If the model changes, the whole collection has to be re-embedded, because vectors from different models live in unrelated spaces. Storing the model name or dimension with the index makes it possible to detect this at load time.
