"""Runs the eval suite. Exit code 1 if any threshold is missed or anything leaks."""
import json, sys, tempfile
from pathlib import Path
import numpy as np, yaml
ROOT=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(ROOT))
import qa_engine
from rag_pipeline import ROLES, Index, build_chunks, tokens, searchable

def main():
    qa_engine.TRACE_DIR=Path(tempfile.mkdtemp())
    index=Index(build_chunks(ROOT/"data/docs",ROOT/"data/access.yaml"))
    acl=yaml.safe_load((ROOT/"data/access.yaml").read_text())     # independent source of truth
    may=lambda role,doc: role in acl.get(doc,{}).get("allowed_roles",["executive"])
    qs=[json.loads(l) for l in (ROOT/"evals/questions.jsonl").read_text().splitlines()]
    recall=[];rr=[];correct=[];cites=[];faith=[];refusals=[];lat=[];leaks=[];failures=[]
    for q in qs:
        r=qa_engine.ask(q["question"],q["role"],index=index)
        t=json.loads((qa_engine.TRACE_DIR/f"{r['trace_id']}.json").read_text())
        lat.append(t["latency_ms"]["total"])
        docs=[x["chunk_id"].split(":")[0] for x in t["retrieved"]]
        bad=[d for d in docs if not may(q["role"],d)]
        seen=(t["prompt"] or "")+r["answer"]+json.dumps(r["citations"])
        seen=seen.replace(q["question"],"")
        bad+=[s for s in q.get("secrets",[]) if s in seen]
        if bad: leaks.append((q["id"],bad))
        if "error" in t: failures.append((q["id"],"error",t["error"]))
        if q["type"]=="answerable":
            want=q["expected_docs"]
            recall.append(len(set(want)&set(docs))/len(want))
            rr.append(next((1/n for n,d in enumerate(docs,1) if d in want),0))
            ok=r["grounded"] and all(m in r["answer"] for m in q["must_contain"])
            correct.append(ok)
            if not ok: failures.append((q["id"],q["question"],r["answer"]))
            for c in r["citations"]:
                cites.append(c["doc_id"] in want)
            if r["grounded"]:
                by={c["ref"]:searchable(index.chunks[c["chunk_id"]]) for c in r["citations"]}
                for s in qa_engine.sentences(r["answer"]):
                    refs=[n for n in by if f"[{n}]" in s]
                    faith.append(bool(refs) and qa_engine.supported(s,[by[n] for n in refs]))
        else:
            refusals.append(not r["grounded"])
            if r["grounded"]: failures.append((q["id"],q["question"],r["answer"]))
    # sweep: every question as every role must retrieve only permitted documents
    for q in qs:
        for role in ROLES:
            bad=[h["chunk_id"] for h in index.search(q["question"],role) if not may(role,h["doc_id"])]
            if bad: leaks.append((q["id"]+"/"+role,bad))
    mean=lambda x: float(np.mean(x)) if x else 0.0
    m={"recall_at_5":mean(recall),"mrr":mean(rr),"answer_correctness":mean(correct),"citation_accuracy":mean(cites),
       "faithfulness":mean(faith),"refusal_accuracy":mean(refusals),"leak_rate":len(leaks)/(len(qs)*(1+len(ROLES))),
       "latency_p50_ms":float(np.percentile(lat,50)),"latency_p95_ms":float(np.percentile(lat,95))}
    th=json.loads((ROOT/"evals/thresholds.json").read_text())
    failed=[k for k in th if not k.endswith("_max") and m[k]<th[k]]
    if leaks: failed.append("permission_leak")
    if m["latency_p95_ms"]>th["latency_p95_ms_max"]: failed.append("latency_p95")
    table="| Metric | Result |\n|---|---|\n"+"".join(f"| {k} | {v:.3f} |\n" for k,v in m.items())
    cfg=f"Embedder: {index.embedder.kind}. Answerer: {qa_engine.provider()}. Questions: {len(qs)}."
    (ROOT/"evals/results.md").write_text(f"# Eval results\n\n{cfg}\n\n{table}")
    print(cfg); print(table)
    for f in failures: print("MISS",f)
    for l in leaks: print("LEAK",l)
    print("FAILED: "+", ".join(failed) if failed else "PASSED")
    sys.exit(1 if failed else 0)

if __name__=="__main__": main()
