import nbformat as nbf
from nbclient import NotebookClient
nb=nbf.v4.new_notebook(); C=nb.cells
md=lambda s:C.append(nbf.v4.new_markdown_cell(s)); code=lambda s:C.append(nbf.v4.new_code_cell(s))
md("# Experiments\nMetric: **hit@K** = a top-K chunk from the expected document actually contains the answer. This is stricter than document-level recall, which saturates on a small corpus.")
code('''import sys,json; sys.path.insert(0,"..")
import rag_pipeline as rp, qa_engine
qs=[json.loads(l) for l in open("../evals/questions.jsonl")]
qs=[q for q in qs if q["type"]=="answerable"]
def build(chunker): return rp.Index(rp.build_chunks("../data/docs","../data/access.yaml",chunker))
def score(index,mode="hybrid"):
    out={}
    for k in (1,3,5):
        hits=[any(h["doc_id"] in q["expected_docs"] and all(m in h["text"] for m in q["must_contain"])
              for h in index.search(q["question"],q["role"],k,mode)) for q in qs]
        out[f"hit@{k}"]=round(sum(hits)/len(hits),3)
    return out''')
md("## 1. Structure-aware vs fixed-size chunking (40 words)")
code('''S,F=build("structured"),build("fixed")
print("structured",len(S.chunks),"chunks",score(S)); print("fixed     ",len(F.chunks),"chunks",score(F))''')
md("## 2. Semantic vs keyword vs hybrid")
code('''for mode in ("semantic","keyword","hybrid"): print(f"{mode:9}",score(S,mode))''')
md("### Harder test: paraphrased questions\nThe eval questions reuse document wording, so every method can score 1.0. These avoid it.")
code('''hard=[("How much vacation do I get per year?","intern","hr_leave_policy","24 days"),
("Can I work from home, and how often?","employee","hr_remote_work","3 days"),
("Who signs off on a $60,000 purchase?","employee","fin_procurement","Chief Financial Officer"),
("My computer was stolen. How fast must I tell someone?","intern","eng_security","1 hour"),
("How soon are suppliers paid?","employee","fin_invoicing","45 day"),
("Can I accept a present from a supplier?","intern","hr_code_of_conduct","$50"),
("When can we not ship code to prod?","engineer","eng_deployments","Fridays"),
("How long do we keep CVs from applicants?","employee","legal_data_retention","1 year")]
qs=[{"question":a,"role":b,"expected_docs":[c],"must_contain":[d]} for a,b,c,d in hard]
for mode in ("semantic","keyword","hybrid"): print(f"{mode:9}",score(S,mode))
print("structured",score(S)); print("fixed     ",score(F))''')
md("## 3. A failure found by the evals\nThe first eval run refused *“What is the daily meal limit when travelling?”* although the right chunk was retrieved. The policy says *per day*, so the answer gate did not match *daily*. The fix is a small word-normalisation table. Below: before and after.")
code('''q="What is the daily meal limit when travelling?"
saved=dict(rp.NORMALISE)
for label,table in (("before",{}),("after",saved)):
    rp.NORMALISE.clear(); rp.NORMALISE.update(table)
    i=build("structured")
    print(label, "->", qa_engine.extractive(q,i.search(q,"employee"),i,"employee"))''')
md("**Second failure:** a finance manager asking *“What was Q3 revenue?”* got one segment row ($10.1M) instead of the total ($14.2M). The answer was cited and grounded, yet wrong, and no eval question covered it. Fix: rank down table rows whose label was not asked about, and add the question to the eval set.\n\nA normalisation table only covers words someone has listed. An LLM answerer handles paraphrase better, and needs its own eval run.\n\n## Reranking\nNot implemented (optional in the brief).")
NotebookClient(nb,timeout=200,resources={"metadata":{"path":"notebooks"}}).execute()
nbf.write(nb,"notebooks/experiments.ipynb")
for c in C:
    if c.cell_type=="code": print("".join(o.get("text","") for o in c.outputs))
