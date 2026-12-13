"""Ingestion, structure-aware chunking and permission-aware hybrid search.

  python rag_pipeline.py --docs data/docs --access data/access.yaml
"""
import argparse, json, os, pickle, re
from pathlib import Path
import numpy as np, yaml, docx, pdfplumber, chromadb
from chromadb.config import Settings
from docx.table import Table as DocxTable
from rank_bm25 import BM25Okapi

ROLES = ["intern","employee","engineer","hr_manager","finance_manager","legal_counsel","executive"]
MOST_RESTRICTIVE = {"sensitivity":"restricted","allowed_roles":["executive"]}
INDEX_DIR = Path(os.getenv("RAG_INDEX", ".index"))
STOP = set("a an and are as at be by can do does for from has have how i in is it its many much of on or our "
           "that the their there this to was we what when where which who will with you your must should may".split())

NORMALISE = {"daily":"day","yearly":"year","travelling":"travel","traveling":"travel"}

def tokens(text):
    out=[]
    for w in re.findall(r"[a-z0-9]+", text.lower().replace(",","")):
        if w in STOP: continue
        if len(w)>4 and w.endswith("ies"): w=w[:-3]+"y"
        elif len(w)>3 and w.endswith("s") and not w.endswith("ss"): w=w[:-1]
        out.append(NORMALISE.get(w,w))
    return out

# ---------- loading: every loader yields ("heading", level, text) | ("text", s) | ("table", rows)
def load_markdown(path):
    lines=path.read_text(encoding="utf-8").splitlines(); i=0; para=[]
    def flush():
        if para: yield ("text"," ".join(para)); para.clear()
    while i<len(lines):
        line=lines[i].strip(); m=re.match(r"^(#{1,6})\s+(.*)",line)
        if m: yield from flush(); yield ("heading",len(m[1]),m[2])
        elif line.startswith("|"):
            yield from flush(); rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c)<=set("-: ") for c in cells): rows.append(cells)
                i+=1
            yield ("table",rows); continue
        elif line: para.append(line)
        else: yield from flush()
        i+=1
    yield from flush()

def load_docx(path):
    for item in docx.Document(str(path)).iter_inner_content():
        if isinstance(item,DocxTable):
            yield ("table",[[c.text.strip() for c in r.cells] for r in item.rows])
        elif item.text.strip():
            style=item.style.name
            if style=="Title": yield ("heading",1,item.text.strip())
            elif style.startswith("Heading"): yield ("heading",int(style.split()[-1])+1,item.text.strip())
            else: yield ("text",item.text.strip())

def load_pdf(path):
    """Headings are detected by font size; tables are kept whole, in reading order."""
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            tables=page.find_tables(); items=[(t.bbox[1],("table",[[c or "" for c in r] for r in t.extract()])) for t in tables]
            def outside(o):
                return not any(t.bbox[0]<=o["x0"]<=t.bbox[2] and t.bbox[1]<=o["top"]<=t.bbox[3] for t in tables) if "top" in o else True
            para=None
            for ln in page.filter(outside).extract_text_lines():
                size=max(c["size"] for c in ln["chars"]); text=ln["text"].strip()
                if size>=13:
                    items.append((ln["top"],("heading",1 if size>=16 else 2,text))); para=None
                elif para and ln["top"]-para[2]<6:
                    para[1]+=" "+text; para[2]=ln["bottom"]
                else:
                    para=[ln["top"],text,ln["bottom"]]; items.append((ln["top"],("para",para)))
            for _,b in sorted(items,key=lambda x:x[0]):
                yield ("text",b[1][1]) if b[0]=="para" else b

LOADERS={".md":load_markdown,".txt":load_markdown,".docx":load_docx,".pdf":load_pdf}

# ---------- chunking
def table_to_text(rows):
    head=rows[0]
    return "\n".join("; ".join(f"{h}: {v}" for h,v in zip(head,r))+"." for r in rows[1:])

def chunk_structured(blocks, max_words=180):
    """One chunk per section; long sections split between paragraphs; tables never split."""
    path={}; buf=[]; chunks=[]; title=None
    def heading_path(): return " > ".join(path[k] for k in sorted(path))
    def flush():
        if buf: chunks.append({"heading_path":heading_path(),"text":"\n".join(buf)}); buf.clear()
    for b in blocks:
        if b[0]=="heading":
            flush(); level,text=b[1],b[2]; title=title or text
            for k in [k for k in path if k>=level]: del path[k]
            path[level]=text
        elif b[0]=="table" and b[1]:
            buf.append(table_to_text(b[1])); flush()
        elif b[0]=="text":
            if buf and len(" ".join(buf+[b[1]]).split())>max_words: flush()
            buf.append(b[1])
    flush()
    return title, chunks

def chunk_fixed(blocks, size=40):
    """Baseline for the notebook only: ignores structure."""
    words=[]
    for b in blocks:
        words += (b[2] if b[0]=="heading" else b[1] if b[0]=="text" else table_to_text(b[1])).split()
    return [{"heading_path":"","text":" ".join(words[i:i+size])} for i in range(0,len(words),size)]

# ---------- embeddings
class Embedder:
    """hf (BAAI/bge-small-en-v1.5), openai, or lsa (offline TF-IDF + SVD fallback, no downloads)."""
    def __init__(self, kind=None):
        kind=kind or os.getenv("EMBEDDER","auto")
        if kind=="auto":
            try: import sentence_transformers; kind="hf"
            except ImportError: kind="lsa"
        self.kind=kind
    def fit(self, texts):
        if self.kind=="lsa":
            docs=[tokens(t) for t in texts]
            self.vocab={w:i for i,w in enumerate(sorted({w for d in docs for w in d}))}
            df=np.zeros(len(self.vocab))
            for d in docs:
                for w in set(d): df[self.vocab[w]]+=1
            self.idf=np.log((1+len(docs))/(1+df))+1
            _,_,vt=np.linalg.svd(np.array([self._tfidf(t) for t in texts]),full_matrices=False)
            self.components=vt[:64]
        return self
    def _tfidf(self,text):
        v=np.zeros(len(self.vocab))
        for w in tokens(text):
            if w in self.vocab: v[self.vocab[w]]+=1
        v*=self.idf
        return v/(np.linalg.norm(v) or 1)
    def encode(self, texts, query=False):
        if self.kind=="lsa":
            m=np.array([self.components@self._tfidf(t) for t in texts])
            return (m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-9)).tolist()
        if self.kind=="hf":
            if not hasattr(self,"model"):
                from sentence_transformers import SentenceTransformer
                self.model=SentenceTransformer("BAAI/bge-small-en-v1.5")
            prefix="Represent this sentence for searching relevant passages: " if query else ""
            return self.model.encode([prefix+t for t in texts],normalize_embeddings=True).tolist()
        if self.kind=="openai":
            from openai import OpenAI
            r=OpenAI().embeddings.create(model="text-embedding-3-small",input=texts)
            return [d.embedding for d in r.data]
        raise ValueError(f"unknown embedder {self.kind}")

# ---------- ingestion
def build_chunks(docs_dir, access_file, chunker="structured"):
    access=yaml.safe_load(Path(access_file).read_text()) or {}
    out=[]; seen=set()
    for path in sorted(Path(docs_dir).rglob("*")):
        if path.suffix.lower() not in LOADERS: continue
        doc_id=path.stem
        if doc_id in seen: raise ValueError(f"duplicate doc_id {doc_id}")
        seen.add(doc_id)
        blocks=list(LOADERS[path.suffix.lower()](path))
        title,chunks=chunk_structured(blocks)
        if chunker=="fixed": chunks=chunk_fixed(blocks)
        rule=access.get(doc_id) or {}
        roles=rule.get("allowed_roles") or MOST_RESTRICTIVE["allowed_roles"]   # fail closed
        for n,c in enumerate(chunks):
            out.append({**c,"chunk_id":f"{doc_id}:{n}","doc_id":doc_id,"title":title or doc_id,
                        "department":rule.get("department",path.parent.name),
                        "sensitivity":rule.get("sensitivity",MOST_RESTRICTIVE["sensitivity"]),
                        "allowed_roles":roles,"source_path":str(path)})
    return out

def searchable(c): return f"{c['title']} > {c['heading_path']}\n{c['text']}"

class Index:
    def __init__(self, chunks, embedder=None, path=None):
        self.chunks={c["chunk_id"]:c for c in chunks}
        texts=[searchable(c) for c in chunks]
        self.embedder=embedder or Embedder().fit(texts)
        cfg=Settings(anonymized_telemetry=False)
        self.client=chromadb.PersistentClient(str(path),settings=cfg) if path else chromadb.EphemeralClient(settings=cfg)
        name=f"chunks_{os.urandom(4).hex()}" if not path else "chunks"
        if path:
            try: self.client.delete_collection(name)
            except Exception: pass
        self.col=self.client.create_collection(name,metadata={"hnsw:space":"cosine","hnsw:search_ef":200},embedding_function=None)
        meta=[{"doc_id":c["doc_id"],"department":c["department"],"sensitivity":c["sensitivity"],
               "heading_path":c["heading_path"],**{f"role_{r}":r in c["allowed_roles"] for r in ROLES}} for c in chunks]
        self.col.add(ids=list(self.chunks),embeddings=self.embedder.encode(texts),documents=texts,metadatas=meta)
        self._bm25={}

    def allowed(self, role):
        if role not in ROLES: return []      # unknown role sees nothing
        return [c for c in self.chunks.values() if role in c["allowed_roles"]]

    def bm25(self, role):
        """One keyword index per role, so restricted text never affects ranking or IDF."""
        if role not in self._bm25:
            cs=self.allowed(role)
            self._bm25[role]=(cs,BM25Okapi([tokens(searchable(c)) for c in cs]) if cs else None)
        return self._bm25[role]

    def search(self, query, role, k=5, mode="hybrid", pool=20):
        cs,bm=self.bm25(role)
        if not cs: return []
        sem=[]; kw=[]
        if mode in ("hybrid","semantic"):
            r=self.col.query(query_embeddings=self.embedder.encode([query],query=True),
                             n_results=min(pool,len(cs)),where={f"role_{role}":True})   # filter INSIDE the query
            sem=[(i,1-d) for i,d in zip(r["ids"][0],r["distances"][0])]
        if mode in ("hybrid","keyword"):
            scores=bm.get_scores(tokens(query))
            kw=sorted(((c["chunk_id"],float(s)) for c,s in zip(cs,scores) if s>0),key=lambda x:(-x[1],x[0]))[:pool]
        fused={}
        for ranking in (sem,kw):
            for rank,(cid,_) in enumerate(ranking):
                fused[cid]=fused.get(cid,0)+1/(60+rank+1)
        s,b=dict(sem),dict(kw)
        return [{**self.chunks[i],"semantic_score":s.get(i),"keyword_score":b.get(i),"rrf_score":fused[i]}
                for i in sorted(fused,key=lambda i:(-fused[i],i))[:k]]

def ingest(docs="data/docs", access="data/access.yaml", index_dir=INDEX_DIR):
    index_dir=Path(index_dir); index_dir.mkdir(exist_ok=True)
    chunks=build_chunks(docs,access)
    if not chunks: raise SystemExit(f"no documents found in {docs}")
    index=Index(chunks,path=index_dir/"chroma")
    state={"chunks":chunks,"embedder":{k:v for k,v in vars(index.embedder).items() if k!="model"}}
    (index_dir/"state.pkl").write_bytes(pickle.dumps(state))
    return index

def load_index(index_dir=INDEX_DIR):
    """Loads a locally built index. The pickle is trusted: never load one from someone else."""
    index_dir=Path(index_dir)
    if not (index_dir/"state.pkl").exists(): raise SystemExit("No index. Run: python rag_pipeline.py")
    state=pickle.loads((index_dir/"state.pkl").read_bytes())
    emb=Embedder.__new__(Embedder); emb.__dict__.update(state["embedder"])
    index=Index.__new__(Index)
    index.chunks={c["chunk_id"]:c for c in state["chunks"]}; index.embedder=emb; index._bm25={}
    index.client=chromadb.PersistentClient(str(index_dir/"chroma"),settings=Settings(anonymized_telemetry=False))
    index.col=index.client.get_collection("chunks",embedding_function=None)
    return index

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--docs",default="data/docs"); p.add_argument("--access",default="data/access.yaml")
    a=p.parse_args(); idx=ingest(a.docs,a.access)
    print(f"Indexed {len({c['doc_id'] for c in idx.chunks.values()})} documents, {len(idx.chunks)} chunks ({idx.embedder.kind} embeddings)")
