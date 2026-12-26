# Beyond Binary — Actual Data Structures & Algorithms Inventory

Only algorithms genuinely implemented in the repository are listed below.

| Data Structure / Algorithm | Location | Purpose | Time Complexity |
|---|---|---|---|
| **Hash Maps & Sets** | `backend/algorithms/skill_extractor.py`, `recruitment.py`, `claim_verifier.py` | O(1) taxonomy alias lookup, skill deduplication, requirement & claim comparison | O(1) average lookup |
| **Directed Graph & Adjacency Lists** | `backend/algorithms/knowledge_graph.py`, `proof_graph.py` | Skill prerequisite modeling & unified Claim → Evidence → Skill → Credential → Role Proof Graph | O(V + E) build |
| **DFS Cycle Detection & Reachability** | `backend/algorithms/knowledge_graph.py`, `proof_graph.py` | Reject malformed circular prerequisite definitions & trace role blockers | O(V + E) |
| **Kahn's Topological Sort** | `backend/algorithms/knowledge_graph.py`, `proof_graph.py`, `readiness_simulator.py` | Valid prerequisite-first learning & unlock sequence | O((V + E) log V) |
| **Priority Queue (Min-Heap)** | `backend/algorithms/adaptive_engine.py`, `roadmap_optimizer.py`, `proof_freshness.py`, `routes/journey.py` | Prioritize high-impact skills, stale-skill freshness decay, and next-best-action queue | O(log n) push/pop |
| **Binary Search** | `backend/algorithms/adaptive_engine.py` | Difficulty-ordered challenge selection | O(log n) |
| **Greedy Weekly Scheduling (Heuristic)** | `backend/algorithms/roadmap_optimizer.py`, `readiness_simulator.py` | Pack eligible learning tasks into learner's weekly hour budget (heuristic — not guaranteed globally optimal) | O(n log n) |
| **Inverted Index & Weighted Matching** | `backend/algorithms/candidate_search.py`, `routes/recruitment.py` | Fast skill-based candidate discovery & evidence-first scoring | O(k log k) |
| **TF-IDF Lexical Scoring** | `backend/services/rag_retrieval.py` | Keyword ranking & offline fallback retrieval | O(n · m) |
| **Cosine Similarity (Hybrid Retrieval)** | `backend/services/rag_retrieval.py` | Semantic vector ranking over `gemini-embedding-001` (`3072`-dim) vectors | O(n · d) |
| **SHA-256 Digest & Canonical Manifest** | `backend/services/credential_service.py`, `evidence_receipts.py`, `portable_bundle.py` | Immutable fingerprinting for credentials, Evidence Receipts, and Portable Proof Bundles | O(n) |
| **Ed25519 Digital Signatures** | `backend/services/credential_service.py`, `crypto_keys.py` | Cryptographic credential signing & public tamper detection | O(1) |
| **Static AST Traversal** | `backend/routes/assessments.py` | Safe Python syntax & control-flow inspection without executing untrusted server code | O(nodes) |
| **Statistical Wilson-Style Confidence Interval** | `backend/services/evidence_receipts.py` | Bounded confidence intervals around proficiency estimates | O(1) |
