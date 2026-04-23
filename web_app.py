from __future__ import annotations

import io
import re
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable
from uuid import uuid4

import pandas as pd
from docx import Document
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

APP_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = APP_DIR / "frontend"
INDEX_FILE = FRONTEND_DIR / "index.html"

app = FastAPI(title="Acervo fácil")

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

REGEX_CNJ = re.compile(
    r"\b\d{7}[-.\s]?\d{2}[-.\s]?\d{4}[-.\s]?\d[-.\s]?\d{2}[-.\s]?\d{4}\b"
)
SUPPORTED_EXTENSIONS = {".docx", ".xlsx", ".xls"}
MAX_CACHED_REPORTS = 50
REPORT_CACHE: dict[str, dict[str, str]] = {}
REPORT_ORDER: deque[str] = deque()


@dataclass
class FileProcessResult:
    filename: str
    status: str
    numbers: list[str]
    detail: str = ""


def clean_and_format_cnj(number: str) -> str:
    only_digits = re.sub(r"\D", "", number)
    if len(only_digits) == 20:
        return (
            f"{only_digits[:7]}-{only_digits[7:9]}."
            f"{only_digits[9:13]}.{only_digits[13:14]}."
            f"{only_digits[14:16]}.{only_digits[16:]}"
        )
    return number.strip()


def extract_docx_text(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    text_parts: list[str] = []

    for paragraph in document.paragraphs:
        text_parts.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                text_parts.append(cell.text)

    for section in document.sections:
        for container in (section.header, section.footer):
            for paragraph in container.paragraphs:
                text_parts.append(paragraph.text)

    return "\n".join(text_parts)


def extract_excel_text(data: bytes) -> str:
    excel = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str)
    text_parts: list[str] = []

    for dataframe in excel.values():
        text_parts.append(dataframe.fillna("").to_string(index=False))

    return "\n".join(text_parts)


def extension(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ""
    return f".{filename.rsplit('.', 1)[1].lower()}"


def extract_cnjs_from_text(text: str) -> Iterable[str]:
    for match in REGEX_CNJ.findall(text):
        yield clean_and_format_cnj(match)


async def process_uploaded_file(file: UploadFile) -> FileProcessResult:
    filename = file.filename or "(sem_nome)"
    ext = extension(file.filename)

    if ext not in SUPPORTED_EXTENSIONS:
        return FileProcessResult(
            filename=filename,
            status="ignored",
            numbers=[],
            detail="extensao nao suportada",
        )

    try:
        file_bytes = await file.read()
    except Exception:
        return FileProcessResult(
            filename=filename,
            status="failed",
            numbers=[],
            detail="falha na leitura do upload",
        )

    if not file_bytes:
        return FileProcessResult(
            filename=filename,
            status="failed",
            numbers=[],
            detail="arquivo vazio",
        )

    try:
        if ext == ".docx":
            content = extract_docx_text(file_bytes)
        else:
            content = extract_excel_text(file_bytes)
        numbers = list(extract_cnjs_from_text(content))
        return FileProcessResult(filename=filename, status="processed", numbers=numbers)
    except Exception:
        return FileProcessResult(
            filename=filename,
            status="failed",
            numbers=[],
            detail="falha ao interpretar arquivo",
        )


def cache_report(report_id: str, content: str, filename: str) -> None:
    REPORT_CACHE[report_id] = {"content": content, "filename": filename}
    REPORT_ORDER.append(report_id)

    while len(REPORT_ORDER) > MAX_CACHED_REPORTS:
        old_id = REPORT_ORDER.popleft()
        REPORT_CACHE.pop(old_id, None)

@app.get("/", response_class=HTMLResponse)
async def index():
    if INDEX_FILE.exists():
        return FileResponse(INDEX_FILE)

    return HTMLResponse(
        content=(
            "<h2>Frontend nao encontrado.</h2>"
            "<p>Verifique se a pasta 'frontend' foi copiada.</p>"
        ),
        status_code=500,
    )


@app.post("/api/extrair")
async def extract_api(
    files: list[UploadFile] = File(...),
    include_duplicates: bool = Form(False),
):
    all_numbers: list[str] = []
    processed_files: list[dict[str, int | str]] = []
    failed_files: list[str] = []
    ignored_files: list[str] = []

    for file in files:
        try:
            result = await process_uploaded_file(file)
        except Exception:
            result = FileProcessResult(
                filename=file.filename or "(sem_nome)",
                status="failed",
                numbers=[],
                detail="erro inesperado na rotina do arquivo",
            )

        if result.status == "processed":
            unique_file_numbers = set(result.numbers)
            duplicate_file_count = len(result.numbers) - len(unique_file_numbers)
            all_numbers.extend(result.numbers)
            processed_files.append(
                {
                    "filename": result.filename,
                    "count": len(unique_file_numbers),
                    "duplicates": duplicate_file_count,
                }
            )
            continue

        if result.status == "ignored":
            ignored_files.append(result.filename)
            continue

        failed_label = result.filename
        if result.detail:
            failed_label = f"{failed_label} ({result.detail})"
        failed_files.append(failed_label)

    if not processed_files:
        return JSONResponse(
            status_code=400,
            content={
                "message": "Nenhum arquivo valido foi processado.",
                "summary": {
                    "processed_files": 0,
                    "failed_files": len(failed_files),
                    "ignored_files": len(ignored_files),
                    "unique_processes": 0,
                    "duplicate_processes": 0,
                    "extracted_occurrences": 0,
                    "output_processes": 0,
                    "include_duplicates_in_output": include_duplicates,
                },
                "files": [],
                "failed_files": failed_files,
                "ignored_files": ignored_files,
            },
        )

    processed_files.sort(key=lambda item: str(item["filename"]).lower())

    unique_numbers = set(all_numbers)
    duplicate_count = len(all_numbers) - len(unique_numbers)
    output_numbers = sorted(all_numbers if include_duplicates else unique_numbers)
    txt_content = "\n".join(output_numbers)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_name = f"processos_extraidos_{timestamp}.txt"
    report_id = uuid4().hex
    cache_report(report_id=report_id, content=txt_content, filename=output_name)

    return JSONResponse(
        status_code=200,
        content={
            "report_id": report_id,
            "download_url": f"/download/{report_id}",
            "output_filename": output_name,
            "summary": {
                "processed_files": len(processed_files),
                "failed_files": len(failed_files),
                "ignored_files": len(ignored_files),
                "unique_processes": len(unique_numbers),
                "duplicate_processes": duplicate_count,
                "extracted_occurrences": len(all_numbers),
                "output_processes": len(output_numbers),
                "include_duplicates_in_output": include_duplicates,
            },
            "files": processed_files,
            "failed_files": failed_files,
            "ignored_files": ignored_files,
        },
    )


@app.post("/extrair")
async def extract_legacy(
    files: list[UploadFile] = File(...),
    include_duplicates: bool = Form(False),
):
    return await extract_api(files=files, include_duplicates=include_duplicates)


@app.get("/download/{report_id}")
async def download_report(report_id: str):
    report = REPORT_CACHE.get(report_id)
    if report is None:
        return HTMLResponse(
            content=(
                "<h2>Relatorio expirado ou inexistente.</h2>"
                "<p>Processe os arquivos novamente para gerar um novo download.</p>"
                "<p><a href='/'>Voltar</a></p>"
            ),
            status_code=404,
        )

    return PlainTextResponse(
        content=report["content"],
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{report["filename"]}"'},
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("web_app:app", host="127.0.0.1", port=8000, reload=False)
