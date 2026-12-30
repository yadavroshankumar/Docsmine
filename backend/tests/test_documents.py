from tests.conftest import make_pdf

BODY = "Photosynthesis converts light energy into chemical energy in plants. " * 4


def upload(client, headers, pdf: bytes, name="book.pdf"):
    return client.post("/documents", headers=headers, files={"file": (name, pdf, "application/pdf")})


def test_upload_extracts_pages(client, auth_headers):
    r = upload(client, auth_headers, make_pdf([BODY, BODY, BODY]))
    assert r.status_code == 202
    doc_id = r.json()["id"]

    doc = client.get(f"/documents/{doc_id}", headers=auth_headers).json()
    assert doc["status"] == "extracted"
    assert doc["page_count"] == 3

    page = client.get(f"/documents/{doc_id}/pages/2", headers=auth_headers).json()
    assert page["footer_text"] == "2"
    assert "Photosynthesis" in page["text"]


def test_rejects_non_pdf(client, auth_headers):
    r = upload(client, auth_headers, b"just some text, not a pdf")
    assert r.status_code == 400


def test_rejects_wrong_extension(client, auth_headers):
    r = upload(client, auth_headers, make_pdf([BODY]), name="book.txt")
    assert r.status_code == 400


def test_duplicate_upload_rejected(client, auth_headers):
    pdf = make_pdf([BODY, BODY])
    assert upload(client, auth_headers, pdf).status_code == 202
    assert upload(client, auth_headers, pdf).status_code == 409


def test_scanned_pdf_marked_failed(client, auth_headers):
    import pymupdf

    blank = pymupdf.open()
    blank.new_page()
    r = upload(client, auth_headers, blank.tobytes())
    doc = client.get(f"/documents/{r.json()['id']}", headers=auth_headers).json()
    assert doc["status"] == "failed"
    assert "scanned" in doc["error"]


def test_users_cannot_see_each_others_documents(client, auth_headers, other_headers):
    doc_id = upload(client, auth_headers, make_pdf([BODY])).json()["id"]

    assert client.get(f"/documents/{doc_id}", headers=other_headers).status_code == 404
    assert client.get("/documents", headers=other_headers).json() == []
    assert client.delete(f"/documents/{doc_id}", headers=other_headers).status_code == 404


def test_requires_login(client):
    r = client.get("/documents")
    assert r.status_code in (401, 403)


def test_delete_document(client, auth_headers):
    doc_id = upload(client, auth_headers, make_pdf([BODY])).json()["id"]
    assert client.delete(f"/documents/{doc_id}", headers=auth_headers).status_code == 204
    assert client.get(f"/documents/{doc_id}", headers=auth_headers).status_code == 404