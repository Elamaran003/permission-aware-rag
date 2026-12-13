# Demo video (3-4 minutes)
1. Ingest, then ask "What was Q3 revenue?" with --role intern, then --role finance_manager.
2. Open traces/<trace_id>.json: show the filter, retrieved chunks, scores, prompt, citations, latency.
3. Break it on a branch: in rag_pipeline.py delete `,where={f"role_{role}":True}` and open a pull request. CI fails with permission_leak.
4. Show evals/results.md (metrics table).
