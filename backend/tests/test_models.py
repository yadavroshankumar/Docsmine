from app.models import EMBEDDING_DIM, Base


def test_all_tables_registered():
    assert set(Base.metadata.tables) == {
        "documents", "pages", "chunks", "chat_sessions", "messages", "events","users","user_api_keys",
    }


def test_chunk_has_page_metadata_and_embedding():
    cols = Base.metadata.tables["chunks"].columns
    assert {"pdf_page", "printed_page", "embedding", "extra"} <= set(cols.keys())
    assert cols["embedding"].type.dim == EMBEDDING_DIM