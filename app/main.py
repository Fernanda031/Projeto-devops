import os
import json
import logging
import time

from fastapi import FastAPI, Depends, HTTPException, Request
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session
from typing import Optional
from app import models, schemas, crud
from app.database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Biblioteca")

# Métricas Prometheus em /metrics (latência, tráfego, erros, CPU e memória do processo)
Instrumentator().instrument(app).expose(app)

# Logs estruturados em JSON, um por requisição
logger = logging.getLogger("library")
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(_handler)
logger.setLevel(logging.INFO)
logger.propagate = False


@app.middleware("http")
async def log_requests(request: Request, call_next):
    inicio = time.perf_counter()
    response = await call_next(request)
    logger.info(json.dumps({
        "event": "http_request",
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "duration_ms": round((time.perf_counter() - inicio) * 1000, 2),
    }))
    return response

@app.get("/")
def root():
    return {"status": "ok", "service": "library-system"}

@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/version")
def version():
    return {"version": os.getenv("APP_VERSION", "dev")}
    
@app.post("/books", response_model=schemas.BookOut)
def create_book(book: schemas.BookCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_book(db, book)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/books", response_model=list[schemas.BookOut])
def list_books(db: Session = Depends(get_db)):
    return crud.get_books(db)

@app.get("/books/search", response_model=list[schemas.BookOut])
def search_books(title: Optional[str] = None, author: Optional[str] = None, db: Session = Depends(get_db)):
    return crud.search_books(db, title=title, author=author)

@app.get("/books/{book_id}", response_model=schemas.BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = crud.get_book(db, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    return book


@app.post("/loans", response_model=schemas.LoanOut)
def create_loan(loan: schemas.LoanCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_loan(db, loan)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/loans/{loan_id}/return", response_model=schemas.LoanOut)
def return_loan(loan_id: int, db: Session = Depends(get_db)):
    try:
        return crud.return_loan(db, loan_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
