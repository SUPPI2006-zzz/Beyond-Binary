# Beyond Binary — Actual Data Structures & Algorithms Inventory

Only algorithms genuinely implemented in the repository are listed below.

| Data Structure / Algorithm | Location | Purpose | Time Complexity |
|---|---|---|---|
| **Hash Maps & Sets** | `backend/algorithms/skill_extractor.py`, `recruitment.py` | O(1) taxonomy alias lookup, skill deduplication, requirement comparison | O(1) average lookup |
| **Directed Graph & Adjacency Lists** | `backend/algorithms/skill_graph.py` | Skill prerequisite modeling from taxonomy | O(V + E) build |
| **DFS Cycle Detection** | `backend/algorithms/skill_graph.py` | Reject malformed circular prerequisite definitions | O(V + E) |
| **Kahn's Topological Sort** | `backend/algorithms/skill_graph.py` | Valid prerequisite-first learning sequence | O(V + E) |
| **Priority Queue (Min-Heap)** | `backend/algorithms/adaptive.py`, `roadmap_optimizer.py` | Prioritize high-impact skills needing evidence or learning | O(log n) push/pop |
| **Binary Search** | `backend/algorithms/adaptive.py` | Difficulty-ordered challenge selection | O(log n) |
| **Greedy Weekly Scheduling (Heuristic)** | `backend/algorithms/roadmap_optimizer.py` | Pack eligible learning tasks into learner's weekly hour budget (heuristic — not guaranteed globally optimal) | O(n log n) |
| **Inverted Index & Weighted Matching** | `backend/routes/recruitment.py` | Fast skill-based candidate discovery & evidence-first scoring | O(k log k) |
| **TF-IDF Lexical Scoring** | `backend/services/rag_retrieval.py` | Keyword ranking & offline fallback retrieval | O(n · m) |
| **Cosine Similarity (Hybrid Retrieval)** | `backend/services/rag_retrieval.py` | Semantic vector ranking over `gemini-embedding-001` (`3072`-dim) vectors | O(n · d) |
| **SHA-256 Digest** | `backend/services/credentials.py` | Immutable evidence fingerprinting for credential payloads | O(n) |
| **Ed25519 Digital Signatures** | `backend/services/credentials.py` | Cryptographic credential signing & public tamper detection | O(1) |
