import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_session
from app.deps import get_current_user
from app.models import Document, Page, User
from app.schemas import DocumentOut, PageOut
from app.services.extract import process_document
from app.storage import NotAPdf, UploadTooLarge, delete_file, save_pdf

router = APIRouter(prefix="/documents", tags=["documents"])


def get_owned_document(db: Session, user: User, document_id: uuid.UUID) -> Document:
    doc = db.scalar(select(Document).where(Document.id == document_id, Document.user_id == user.id))
    if doc is None:
        # 404, not 403: don't reveal that someone else's document exists
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("", response_model=DocumentOut, status_code=202)
def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = Form(default=None, max_length=500),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    doc_id = uuid.uuid4()
    try:
        relative_path, size, sha = save_pdf(file.file, user.id, doc_id)
    except NotAPdf:
        raise HTTPException(status_code=400, detail="File is not a valid PDF")
    except UploadTooLarge:
        raise HTTPException(status_code=413, detail="File is too large")

    duplicate = db.scalar(select(Document.id).where(Document.user_id == user.id, Document.sha256 == sha))
    if duplicate:
        delete_file(relative_path)
        raise HTTPException(status_code=409, detail="You already uploaded this file")

    doc = Document(
        id=doc_id,
        user_id=user.id,
        title=((title or "").strip() or Path(filename).stem)[:500],
        filename=filename[:500],
        status="processing",
        file_path=relative_path,
        file_size=size,
        sha256=sha,
    )
    db.add(doc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        delete_file(relative_path)
        raise HTTPException(status_code=409, detail="You already uploaded this file")
    db.refresh(doc)

    background.add_task(process_document, doc.id)
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_session)):
    stmt = select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc())
    return db.scalars(stmt).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_session)):
    return get_owned_document(db, user, document_id)


@router.get("/{document_id}/pages/{pdf_page}", response_model=PageOut)
def get_page(
    document_id: uuid.UUID,
    pdf_page: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    get_owned_document(db, user, document_id)
    page = db.scalar(select(Page).where(Page.document_id == document_id, Page.pdf_page == pdf_page))
    if page is None:
        raise HTTPException(status_code=404, detail="Page not found")
    return page


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_session)):
    doc = get_owned_document(db, user, document_id)
    path = doc.file_path
    db.delete(doc)  # cascades to pages, chunks and chat sessions
    db.commit()
    delete_file(path)