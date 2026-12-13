import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(ROOT))
from rag_pipeline import Index, build_chunks
import qa_engine

CHUNKS=build_chunks(ROOT/"data/docs",ROOT/"data/access.yaml")

def test_undeclared_document_defaults_to_executive_only():
    roles=[c["allowed_roles"] for c in CHUNKS if c["doc_id"]=="legal_draft_reorg"]
    assert roles and all(r==["executive"] for r in roles)

def test_unknown_role_retrieves_nothing():
    assert Index(CHUNKS).search("revenue","hacker")==[]

def test_tables_keep_headers_and_heading_path():
    c=next(c for c in CHUNKS if c["doc_id"]=="hr_travel_policy" and "Tier 2" in c["text"])
    assert "Nightly hotel limit: $180" in c["text"] and c["heading_path"].endswith("Lodging")

def test_refusals_are_identical(tmp_path,monkeypatch):
    monkeypatch.setattr(qa_engine,"TRACE_DIR",tmp_path); monkeypatch.setenv("LLM_PROVIDER","extractive")
    idx=Index(CHUNKS)
    hidden=qa_engine.ask("What was Q3 revenue?","intern",idx)
    missing=qa_engine.ask("Who won the cricket world cup?","intern",idx)
    assert hidden["answer"]==missing["answer"]==qa_engine.REFUSAL and hidden["citations"]==[]

def test_uncited_or_invented_claims_are_rejected():
    hits=[{"title":"T","heading_path":"H","text":"The limit is $75 per day."}]
    assert qa_engine.verify("The limit is $75 per day [1].",hits)==[1]
    assert qa_engine.verify("The limit is $75 per day. [1]",hits)==[1]
    assert qa_engine.verify("The limit is $90 per day [1].",hits) is None
    assert qa_engine.verify("The limit is $75 per day.",hits) is None
