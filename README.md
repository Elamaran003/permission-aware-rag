# Permission-aware RAG (sample company: Meridian Labs, fictional)

## Run
    python -m venv .venv && source .venv/bin/activate     # Python 3.12
    pip install -r requirements-hf.txt                    # requirements.txt = offline, smaller
    python data/make_dataset.py                           # only if you edit the corpus
    python rag_pipeline.py                                # ingest
    python qa_engine.py "What was Q3 revenue?" --role finance_manager
    python qa_engine.py "What was Q3 revenue?" --role intern
    pytest -q tests && python evals/run_evals.py

Traces are written to traces/<trace_id>.json. They contain source text, so restrict access to them.

## Models
| Setting | Options |
|---|---|
| EMBEDDER | hf (bge-small-en-v1.5), openai, lsa (offline fallback). Default: hf if installed, else lsa |
| LLM_PROVIDER | anthropic, openai, extractive (no LLM). Default: chosen by which API key is set |
| LLM_MODEL | overrides the model name |

For openai, also `pip install openai`. Re-ingest after changing EMBEDDER.

## Design
- Chunks follow sections; tables stay whole and each row keeps its column names.
- Fields per chunk: chunk_id, doc_id, title, heading_path, department, sensitivity, allowed_roles, source_path.
- Access rules live in data/access.yaml. A document with no rule is executive-only.
- The role filter is applied inside the Chroma query, and BM25 is built separately per role.
- Rankings are merged with reciprocal rank fusion (K=5).
- Uncited or unsupported sentences turn the whole answer into the same refusal used for hidden documents.
- The role is trusted as given. A real system must take it from authentication.

## Limits
- Faithfulness and support checks are word and number overlap, not an LLM judge.
- The extractive answerer quotes one sentence or table row. Its refusal threshold was tuned on the eval set.
- The corpus is small and the eval questions mostly reuse its wording, so scores are optimistic.
- Reranking (optional) is not implemented.
- Loaders are written here; swap in your Milestone 1 file tools in rag_pipeline.py (LOADERS).
