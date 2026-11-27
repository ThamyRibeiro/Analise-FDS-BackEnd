import asyncio
import time
from io import BytesIO
from pathlib import Path
from typing import cast

import pytest
from app.modules.ai.domain import (
    AiAssessment,
    AiAssistanceResult,
    AiEvidence,
    AiRejection,
    AiRejectionCode,
)
from app.modules.ai.service import AiAssistanceService
from app.modules.analyses.domain import (
    ExtractedPage,
    ExtractedPdf,
    PageExtractionStatus,
    PdfTooLargeError,
    TextExtractionQuality,
)
from app.modules.analyses.multipart import InMemoryPdfUpload
from app.modules.analyses.processing.pdf import PdfProcessor
from app.modules.analyses.service import AnalysisService
from app.modules.rules.domain import RuleEvaluation, RuleStatus
from app.modules.rules.models import RuleSetModel
from app.shared.config import Settings
from app.shared.database import SessionFactory
from app.shared.rate_limit import ConcurrencyLimiter, InMemoryRateLimiter
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from sqlalchemy import update


class StaticAiService(AiAssistanceService):
    def __init__(self) -> None:
        pass

    async def assist(
        self,
        evaluation: RuleEvaluation,
        extraction_quality: TextExtractionQuality,
    ) -> AiAssistanceResult:
        assert evaluation.results
        assert extraction_quality is TextExtractionQuality.GOOD
        return AiAssistanceResult(
            attempted=2,
            assessments=(
                AiAssessment(
                    rule_id="FDS-CRZ-010",
                    suggested_status=RuleStatus.HUMAN_REVIEW,
                    justification="Evidência insuficiente para conclusão automática.",
                    evidence=(AiEvidence(page=1, text="1 - IDENTIFICAÇÃO"),),
                    confidence=0.92,
                    provider="provedor-teste",
                    model="modelo-teste",
                    duration_ms=15,
                    input_tokens=100,
                    output_tokens=20,
                    estimated_cost_usd=0.0002,
                ),
            ),
            rejections=(
                AiRejection(
                    rule_id="FDS-CRZ-007",
                    code=AiRejectionCode.LOW_CONFIDENCE,
                    duration_ms=12,
                ),
            ),
        )


def create_pdf(*, pages: int = 1, password: str | None = None) -> bytes:
    output = BytesIO()
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=100, height=100)
    if password is not None:
        writer.encrypt(password)
    writer.write(output)
    return output.getvalue()


def authenticate(client: TestClient) -> None:
    payload = {"email": "analysis@example.com", "password": "abc123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/login", json=payload).status_code == 200


def update_settings(client: TestClient, **changes: object) -> None:
    app = cast(FastAPI, client.app)
    settings: Settings = app.state.settings
    app.state.settings = settings.model_copy(update=changes)


def test_rate_limits_analyses_per_authenticated_user(client: TestClient) -> None:
    authenticate(client)
    app = cast(FastAPI, client.app)
    app.state.analysis_rate_limiter = InMemoryRateLimiter(requests=1, window_seconds=60)
    payload = {"file": ("sample.pdf", create_pdf(), "application/pdf")}

    first = client.post("/api/v1/analyses", files=payload)
    second = client.post("/api/v1/analyses", files=payload)

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_rejects_analysis_when_capacity_is_occupied(client: TestClient) -> None:
    authenticate(client)
    app = cast(FastAPI, client.app)
    limiter = ConcurrencyLimiter(limit=1)
    app.state.analysis_concurrency_limiter = limiter
    assert limiter.acquire() is True

    try:
        response = client.post(
            "/api/v1/analyses",
            files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
        )
    finally:
        limiter.release()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ANALYSIS_CAPACITY_EXCEEDED"


def test_validates_pdf_without_using_temporary_file_or_persisting_data(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    authenticate(client)
    pdf = create_pdf(pages=2)
    files_before = {
        path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file()
    }

    def reject_spooled_file(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("O upload não pode usar arquivo temporário")

    monkeypatch.setattr("starlette.formparsers.SpooledTemporaryFile", reject_spooled_file)
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sensitive-name.PDF", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["api_version"] == "v1"
    assert payload["rule_set_version"] == "abnt-nbr-14725-2023-mvp.7"
    assert payload["overall_status"] == "nao_avaliavel"
    assert payload["summary"] == {
        "total": 39,
        "conformity_percent": 0.0,
        "conforme": 0,
        "nao_conforme": 0,
        "atencao": 0,
        "revisao_humana": 0,
        "nao_avaliavel": 39,
    }
    assert payload["document"] == {
        "size_bytes": len(pdf),
        "page_count": 2,
        "text_extraction_quality": "insuficiente",
        "text_page_count": 0,
        "empty_page_count": 2,
        "failed_page_count": 0,
        "ocr_attempted_page_count": 2,
        "ocr_page_count": 0,
        "low_confidence_ocr_page_count": 0,
        "ocr_average_confidence": None,
    }
    assert payload["sections"] == []
    assert payload["ai_assistance"] == {
        "enabled": False,
        "attempted": 0,
        "accepted": 0,
        "estimated_cost_usd": None,
        "assessments": [],
        "rejections": [],
    }
    assert len(payload["findings"]) == 39
    assert {finding["status"] for finding in payload["findings"]} == {"nao_avaliavel"}
    assert all(finding["evidence"] == [] for finding in payload["findings"])
    assert payload["warnings"] == [
        {
            "code": "PAGES_WITHOUT_TEXT",
            "message": "Há páginas sem camada de texto extraível.",
            "pages": [1, 2],
        },
        {
            "code": "OCR_PAGE_FAILED",
            "message": "Não foi possível reconhecer o texto de algumas páginas por OCR.",
            "pages": [1, 2],
        },
        {
            "code": "TEXT_EXTRACTION_INSUFFICIENT",
            "message": "O texto extraído é insuficiente para uma análise confiável.",
            "pages": [1, 2],
        },
    ]
    assert "sensitive-name" not in response.text
    files_after = {
        path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file()
    }
    assert files_after == files_before


def test_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_AUTHENTICATION"


def test_generates_review_pdf_without_persisting_the_uploaded_document(
    client: TestClient,
) -> None:
    authenticate(client)
    update_settings(client, ocr_enabled=False)

    response = client.post(
        "/api/v1/analyses/review-pdf",
        files={"file": ("source.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'attachment; filename="fds-revisada.pdf"'
    assert response.headers["cache-control"] == "no-store"
    assert response.content.startswith(b"%PDF")
    assert len(PdfReader(BytesIO(response.content)).pages) >= 2


def test_review_pdf_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/analyses/review-pdf",
        files={"file": ("source.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_AUTHENTICATION"


def test_review_pdf_maps_expected_analysis_errors(client: TestClient) -> None:
    class FailingReviewService:
        async def build_review_pdf(self, *_args: object) -> bytes:
            raise PdfTooLargeError(123)

    authenticate(client)
    app = cast(FastAPI, client.app)
    app.state.analysis_service = FailingReviewService()

    response = client.post(
        "/api/v1/analyses/review-pdf",
        files={"file": ("source.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["error"] == {
        "code": "PDF_TOO_LARGE",
        "message": "O PDF excede o limite permitido.",
        "details": {"max_size_bytes": 123},
    }


@pytest.mark.parametrize(
    ("filename", "content", "media_type"),
    [
        ("sample.txt", create_pdf(), "application/pdf"),
        ("sample.pdf", create_pdf(), "text/plain"),
        ("sample.pdf", b"not-a-pdf", "application/pdf"),
    ],
)
def test_rejects_unsupported_file(
    client: TestClient,
    filename: str,
    content: bytes,
    media_type: str,
) -> None:
    authenticate(client)

    response = client.post(
        "/api/v1/analyses",
        files={"file": (filename, content, media_type)},
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_rejects_corrupted_pdf(client: TestClient) -> None:
    authenticate(client)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("broken.pdf", b"%PDF-corrupted", "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_PDF"


def test_rejects_encrypted_pdf(client: TestClient) -> None:
    authenticate(client)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("encrypted.pdf", create_pdf(password="secret"), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "ENCRYPTED_PDF"


def test_rejects_pdf_above_page_limit(client: TestClient) -> None:
    authenticate(client)
    update_settings(client, pdf_max_pages=1)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("two-pages.pdf", create_pdf(pages=2), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "PAGE_LIMIT_EXCEEDED",
        "message": "O PDF excede o limite de páginas.",
        "details": {"max_pages": 1},
    }


def test_interrupts_file_above_size_limit(client: TestClient) -> None:
    authenticate(client)
    update_settings(client, pdf_max_size_bytes=10)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("large.pdf", b"%PDF-" + b"x" * 20, "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PDF_TOO_LARGE"
    assert response.json()["error"]["details"] == {"max_size_bytes": 10}


def test_rejects_declared_body_above_limit(client: TestClient) -> None:
    authenticate(client)
    update_settings(client, pdf_max_size_bytes=10, multipart_max_overhead_bytes=1)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", b"%PDF-x", "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PDF_TOO_LARGE"


def test_rejects_multiple_files(client: TestClient) -> None:
    authenticate(client)
    pdf = create_pdf()

    response = client.post(
        "/api/v1/analyses",
        files=[
            ("file", ("first.pdf", pdf, "application/pdf")),
            ("file", ("second.pdf", pdf, "application/pdf")),
        ],
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "MULTIPLE_FILES_NOT_ALLOWED"


@pytest.mark.parametrize(
    ("headers", "content"),
    [
        ({"Content-Type": "application/json"}, b"{}"),
        ({"Content-Type": "multipart/form-data"}, b"invalid"),
        ({"Content-Type": "multipart/form-data; boundary=test", "Content-Length": "invalid"}, b""),
        ({"Content-Type": "multipart/form-data; boundary=test", "Content-Length": "-1"}, b""),
    ],
)
def test_rejects_invalid_multipart(
    client: TestClient, headers: dict[str, str], content: bytes
) -> None:
    authenticate(client)

    response = client.post("/api/v1/analyses", headers=headers, content=content)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_MULTIPART"


def test_rejects_missing_empty_or_extra_parts(client: TestClient) -> None:
    authenticate(client)

    missing = client.post("/api/v1/analyses", data={"other": "value"})
    empty = client.post(
        "/api/v1/analyses",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    extra = client.post(
        "/api/v1/analyses",
        data={"other": "value"},
        files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
    )

    assert missing.status_code == empty.status_code == extra.status_code == 400
    assert missing.json()["error"]["code"] == "INVALID_MULTIPART"
    assert empty.json()["error"]["code"] == "INVALID_MULTIPART"
    assert extra.json()["error"]["code"] == "INVALID_MULTIPART"


def test_rejects_duplicate_multipart_header(client: TestClient) -> None:
    authenticate(client)
    body = (
        b"--test\r\n"
        b'Content-Disposition: form-data; name="file"; filename="sample.pdf"\r\n'
        b"Content-Type: application/pdf\r\n"
        b"Content-Type: application/pdf\r\n"
        b"\r\n%PDF-content\r\n"
        b"--test--\r\n"
    )

    response = client.post(
        "/api/v1/analyses",
        headers={"Content-Type": "multipart/form-data; boundary=test"},
        content=body,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_MULTIPART"


class SlowPdfProcessor(PdfProcessor):
    def process(
        self,
        upload: InMemoryPdfUpload,
        *,
        max_pages: int,
        ocr_enabled: bool = True,
        ocr_dpi: int = 300,
        ocr_language: str = "por",
        ocr_page_timeout_seconds: float = 20,
        ocr_min_confidence: float = 0.75,
    ) -> ExtractedPdf:
        time.sleep(0.05)
        return super().process(
            upload,
            max_pages=max_pages,
            ocr_enabled=ocr_enabled,
            ocr_dpi=ocr_dpi,
            ocr_language=ocr_language,
            ocr_page_timeout_seconds=ocr_page_timeout_seconds,
            ocr_min_confidence=ocr_min_confidence,
        )


def test_discards_upload_on_timeout(client: TestClient) -> None:
    authenticate(client)
    update_settings(client, analysis_timeout_seconds=0.001)
    app = cast(FastAPI, client.app)
    app.state.analysis_service = AnalysisService(SlowPdfProcessor())

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 504
    assert response.json()["error"]["code"] == "ANALYSIS_TIMEOUT"


def test_discards_review_pdf_upload_on_timeout(client: TestClient) -> None:
    authenticate(client)
    update_settings(client, analysis_timeout_seconds=0.001)
    app = cast(FastAPI, client.app)
    app.state.analysis_service = AnalysisService(SlowPdfProcessor())

    response = client.post(
        "/api/v1/analyses/review-pdf",
        files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 504
    assert response.json()["error"]["code"] == "ANALYSIS_TIMEOUT"


def test_rejects_pdf_without_pages(client: TestClient) -> None:
    authenticate(client)

    response = client.post(
        "/api/v1/analyses",
        files={"file": ("empty-pages.pdf", create_pdf(pages=0), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_PDF"


def test_translates_pdf_reader_initialization_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    authenticate(client)

    def reject_pdf(*_args: object, **_kwargs: object) -> None:
        raise PdfReadError("invalid")

    monkeypatch.setattr("app.modules.analyses.processing.pdf.PdfReader", reject_pdf)
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", b"%PDF-content", "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_PDF"


def test_translates_pdf_page_enumeration_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    authenticate(client)

    class BrokenPagesReader:
        is_encrypted = False

        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        @property
        def pages(self) -> object:
            raise PdfReadError("invalid page tree")

        def close(self) -> None:
            pass

    monkeypatch.setattr(
        "app.modules.analyses.processing.pdf.PdfReader",
        BrokenPagesReader,
    )
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", b"%PDF-content", "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_PDF"


def test_reports_fatal_text_extraction_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    authenticate(client)

    class BrokenPage:
        def extract_text(self, **_kwargs: object) -> str:
            raise PdfReadError("invalid content stream")

    class BrokenExtractionReader:
        is_encrypted = False
        pages = [BrokenPage()]

        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        def close(self) -> None:
            pass

    monkeypatch.setattr(
        "app.modules.analyses.processing.pdf.PdfReader",
        BrokenExtractionReader,
    )
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", b"%PDF-content", "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "TEXT_EXTRACTION_FAILED"


def test_reports_unavailable_rule_configuration(client: TestClient) -> None:
    authenticate(client)

    async def deactivate_rule_set() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            await session.execute(update(RuleSetModel).values(active=False))
            await session.commit()

    asyncio.run(deactivate_rule_set())
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", create_pdf(), "application/pdf")},
    )

    assert response.status_code == 503
    assert response.json()["error"] == {
        "code": "RULES_NOT_CONFIGURED",
        "message": "O conjunto de regras não está disponível.",
        "details": {},
    }


def test_extracts_complete_real_corpus_without_returning_its_text(client: TestClient) -> None:
    authenticate(client)
    expected_pages = {
        "Aradur 2965_260910_084439.PDF": 29,
        "DESENGORDURANTE NOB LUX (Português-BR)_260910_084321.PDF": 16,
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": 15,
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": 10,
        "FDS-002-ACIDO-SULFURICO-TECNICO-98__260910_084347.PDF": 9,
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": 11,
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": 10,
        "FISPQ PRETINHO - Nob Lux - PDF_260910_084255.PDF": 9,
        "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF": 4,
        "Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF": 11,
        "XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF": 10,
    }
    expected_attention = {
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": {"FDS-EST-004"},
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": {"FDS-EST-004"},
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": {"FDS-EST-004"},
        "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF": {"FDS-EST-004"},
    }
    expected_title_pages = {
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": (
            1,
            2,
            3,
            4,
            5,
            5,
            6,
            7,
            8,
            9,
            12,
            12,
            13,
        ),
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": (1,),
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": (1, 10),
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": (1,),
        "FISPQ PRETINHO - Nob Lux - PDF_260910_084255.PDF": (3, 6, 8),
        "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF": (1, 2, 3, 3),
    }
    expected_content_compliant = {
        "Aradur 2965_260910_084439.PDF": {4, 7, 12},
        "DESENGORDURANTE NOB LUX (Português-BR)_260910_084321.PDF": {
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            11,
            12,
            14,
            15,
            16,
        },
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": {13},
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": {5, 13},
        "FDS-002-ACIDO-SULFURICO-TECNICO-98__260910_084347.PDF": {7, 13},
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": {3, 4, 7, 10, 13},
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": {4, 5, 7},
        "FISPQ PRETINHO - Nob Lux - PDF_260910_084255.PDF": {8},
        "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF": set(),
        "Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF": {
            7,
            8,
            13,
        },
        "XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF": {
            7,
            13,
        },
    }
    expected_detail_compliant = {
        "Aradur 2965_260910_084439.PDF": {1},
        "DESENGORDURANTE NOB LUX (Português-BR)_260910_084321.PDF": {2, 4, 5},
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": set(),
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": {2, 4},
        "FDS-002-ACIDO-SULFURICO-TECNICO-98__260910_084347.PDF": set(),
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": {2, 4},
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": {2, 4},
        "FISPQ PRETINHO - Nob Lux - PDF_260910_084255.PDF": {2},
        "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF": set(),
        "Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF": {2, 5},
        "XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF": {2},
    }
    expected_cross_attention = {
        "Aradur 2965_260910_084439.PDF": {6, 9, 11},
        "DESENGORDURANTE NOB LUX (Português-BR)_260910_084321.PDF": {6},
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": {5, 6, 9},
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": {5, 6, 11},
        "FDS-002-ACIDO-SULFURICO-TECNICO-98__260910_084347.PDF": {6, 11},
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": {5, 6, 11},
        "FDS_Procyfloc 500 rev01 2025_260910_084238.PDF": {6, 11},
        "XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF": {
            5,
            6,
            11,
        },
        "Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF": {
            5,
            6,
        },
    }
    expected_cross_review = {
        "Aradur 2965_260910_084439.PDF": {10},
        "FDS - MIDA SAN 328 EC_rev0226_260910_084400.PDF": {10},
        "FDS Procytrat FA10  rev 01-2025_260910_084226.PDF": {10},
        "FDS_Procyclean 520 rev 001-25_260910_084212.PDF": {7},
        "Segue em anexo a FSD do esmalte cremoso Na Ponta d_260910_084413.PDF": {10},
        "XILENO - 58030012_58030013 - ONU3295 - RGCP-BRA-20_260910_084426.PDF": {10},
    }

    cross_mismatches: list[tuple[str, int, str, str]] = []
    for filename, page_count in expected_pages.items():
        path = Path("arquivos fds") / filename
        response = client.post(
            "/api/v1/analyses",
            files={"file": ("corpus.pdf", path.read_bytes(), "application/pdf")},
        )

        assert response.status_code == 200
        assert response.json()["document"] == {
            "size_bytes": path.stat().st_size,
            "page_count": page_count,
            "text_extraction_quality": "boa",
            "text_page_count": page_count,
            "empty_page_count": 0,
            "failed_page_count": 0,
            "ocr_attempted_page_count": 0,
            "ocr_page_count": 0,
            "low_confidence_ocr_page_count": 0,
            "ocr_average_confidence": None,
        }
        assert response.json()["warnings"] == []
        sections = response.json()["sections"]
        assert len(sections) == 16
        assert response.json()["rule_set_version"] == "abnt-nbr-14725-2023-mvp.7"
        finding_ids = {finding["rule_id"] for finding in response.json()["findings"]}
        assert {f"FDS-EST-{number:03}" for number in range(1, 8)} <= finding_ids
        assert {f"FDS-CON-{number:03}" for number in range(1, 17)} <= finding_ids
        assert {f"FDS-DET-{number:03}" for number in range(1, 6)} <= finding_ids
        assert {f"FDS-CRZ-{number:03}" for number in range(1, 12)} <= finding_ids
        rule_statuses = {
            finding["rule_id"]: finding["status"] for finding in response.json()["findings"]
        }
        assert all(
            finding["correction"] is None
            for finding in response.json()["findings"]
            if finding["status"] == "conforme"
        )
        attention = expected_attention.get(filename, set())
        for rule_id in attention:
            assert rule_statuses[rule_id] == "atencao"
        title_non_compliant = filename in expected_title_pages
        title_finding = next(
            finding
            for finding in response.json()["findings"]
            if finding["rule_id"] == "FDS-EST-005"
        )
        if title_non_compliant:
            assert title_finding["status"] == "nao_conforme"
            assert (
                tuple(item["page"] for item in title_finding["evidence"])
                == (expected_title_pages[filename])
            )
            assert all(item["found"] and item["expected"] for item in title_finding["evidence"])
            assert all(item["correction"] for item in title_finding["evidence"])
            assert all(
                not item["found"].startswith(("-", "–", "—", "−"))
                for item in title_finding["evidence"]
            )
        else:
            assert title_finding["status"] == "conforme"
            assert all(item["expected"] is None for item in title_finding["evidence"])
        if filename == "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF":
            assert rule_statuses["FDS-EST-003"] == "nao_conforme"
        assert {
            rule_id
            for rule_id, rule_status in rule_statuses.items()
            if rule_id.startswith("FDS-EST-") and rule_status != "conforme"
        } == attention | ({"FDS-EST-005"} if title_non_compliant else set()) | (
            {"FDS-EST-003"} if filename == "FISPQ ÁCIDO CLORÍDRICO_260910_084308.PDF" else set()
        )
        content_compliant = {
            int(rule_id.rsplit("-", maxsplit=1)[1])
            for rule_id, rule_status in rule_statuses.items()
            if rule_id.startswith("FDS-CON-") and rule_status == "conforme"
        }
        assert content_compliant == expected_content_compliant[filename]
        detail_compliant = {
            int(rule_id.rsplit("-", maxsplit=1)[1])
            for rule_id, rule_status in rule_statuses.items()
            if rule_id.startswith("FDS-DET-") and rule_status == "conforme"
        }
        assert detail_compliant == expected_detail_compliant[filename]
        assert all(rule_statuses[f"FDS-CRZ-{number:03}"] == "conforme" for number in range(2, 5))
        for number in range(5, 12):
            expected_status = (
                "atencao"
                if number in expected_cross_attention.get(filename, set())
                else (
                    "revisao_humana"
                    if number in expected_cross_review.get(filename, set())
                    else "conforme"
                )
            )
            actual_status = rule_statuses[f"FDS-CRZ-{number:03}"]
            if actual_status != expected_status:
                cross_mismatches.append((filename, number, expected_status, actual_status))
        if title_non_compliant:
            assert response.json()["overall_status"] == "nao_conforme"
        elif expected_cross_review.get(filename):
            assert response.json()["overall_status"] == "revisao_humana"
        else:
            assert response.json()["overall_status"] == "atencao"
        summary = response.json()["summary"]
        assert summary["total"] == 39
        assert summary["conformity_percent"] == round(100 * summary["conforme"] / 39, 1)
        assert (
            sum(
                summary[status]
                for status in (
                    "conforme",
                    "nao_conforme",
                    "atencao",
                    "revisao_humana",
                    "nao_avaliavel",
                )
            )
            == 39
        )
        assert filename not in response.text
    assert cross_mismatches == []


def test_does_not_leak_document_data_to_response_or_logs(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    authenticate(client)
    filename_marker = "confidential-filename-marker"
    content_marker = "confidential-content-marker"

    response = client.post(
        "/api/v1/analyses",
        files={
            "file": (
                f"{filename_marker}.pdf",
                content_marker.encode(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 415
    assert filename_marker not in response.text
    assert content_marker not in response.text
    assert filename_marker not in caplog.text
    assert content_marker not in caplog.text


def test_returns_heading_evidence_without_exposing_section_content(
    client: TestClient,
) -> None:
    authenticate(client)
    content_marker = "confidential-section-content-marker"

    class StaticPdfProcessor(PdfProcessor):
        def process(
            self,
            upload: InMemoryPdfUpload,
            *,
            max_pages: int,
            ocr_enabled: bool = True,
            ocr_dpi: int = 300,
            ocr_language: str = "por",
            ocr_page_timeout_seconds: float = 20,
            ocr_min_confidence: float = 0.75,
        ) -> ExtractedPdf:
            return ExtractedPdf(
                size_bytes=upload.size_bytes,
                pages=(
                    ExtractedPage(
                        number=1,
                        text=f"1 - IDENTIFICAÇÃO\n{content_marker}",
                        blocks=(),
                        status=PageExtractionStatus.EXTRACTED,
                    ),
                ),
                text_extraction_quality=TextExtractionQuality.GOOD,
                warnings=(),
            )

    app = cast(FastAPI, client.app)
    update_settings(client, ai_enabled=True)
    app.state.analysis_service = AnalysisService(
        StaticPdfProcessor(),
        ai_service=StaticAiService(),
    )
    response = client.post(
        "/api/v1/analyses",
        files={"file": ("sample.pdf", b"%PDF-fake", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["sections"][0]["title"] == "IDENTIFICAÇÃO"
    first_finding = response.json()["findings"][0]
    assert first_finding["evidence"] == [
        {
            "page": 1,
            "text": "1 - IDENTIFICAÇÃO",
            "source_text": "1 - IDENTIFICAÇÃO",
            "found": "1 - IDENTIFICAÇÃO",
            "expected": None,
            "correction": None,
            "bounding_box": None,
        }
    ]
    assert content_marker not in response.text
    assert response.json()["ai_assistance"] == {
        "enabled": True,
        "attempted": 2,
        "accepted": 1,
        "estimated_cost_usd": 0.0002,
        "assessments": [
            {
                "rule_id": "FDS-CRZ-010",
                "suggested_status": "revisao_humana",
                "justification": "Evidência insuficiente para conclusão automática.",
                "evidence": [
                    {
                        "page": 1,
                        "text": "1 - IDENTIFICAÇÃO",
                        "source_text": "1 - IDENTIFICAÇÃO",
                        "found": "1 - IDENTIFICAÇÃO",
                        "expected": None,
                        "correction": None,
                        "bounding_box": None,
                    }
                ],
                "confidence": 0.92,
                "provider": "provedor-teste",
                "model": "modelo-teste",
                "duration_ms": 15,
                "input_tokens": 100,
                "output_tokens": 20,
                "estimated_cost_usd": 0.0002,
            }
        ],
        "rejections": [
            {
                "rule_id": "FDS-CRZ-007",
                "code": "low_confidence",
                "duration_ms": 12,
            }
        ],
    }


def test_openapi_documents_binary_upload(client: TestClient) -> None:
    openapi = client.get("/openapi.json").json()
    operation = openapi["paths"]["/api/v1/analyses"]["post"]
    request_body = operation["requestBody"]
    schema = request_body["content"]["multipart/form-data"]["schema"]
    components = openapi["components"]["schemas"]
    response_schema = components["AnalysisResponse"]
    document_schema = components["ValidatedDocumentResponse"]
    summary_schema = components["AnalysisSummaryResponse"]
    finding_schema = components["AnalysisFindingResponse"]
    evidence_schema = components["FindingEvidenceResponse"]
    field_schema = components["AnalysisFieldResponse"]

    assert request_body["required"] is True
    assert schema["required"] == ["file"]
    assert schema["properties"]["file"] == {"type": "string", "format": "binary"}
    assert response_schema["properties"]["warnings"]["type"] == "array"
    assert set(document_schema["properties"]) == {
        "size_bytes",
        "page_count",
        "text_extraction_quality",
        "text_page_count",
        "empty_page_count",
        "failed_page_count",
        "ocr_attempted_page_count",
        "ocr_page_count",
        "low_confidence_ocr_page_count",
        "ocr_average_confidence",
    }
    assert components["TextExtractionQuality"]["enum"] == [
        "boa",
        "parcial",
        "insuficiente",
    ]
    assert components["RuleFieldStatus"]["enum"] == [
        "presente",
        "vazio",
        "nao_aplicavel",
        "nao_disponivel",
        "ausente",
        "nao_identificado",
    ]
    assert set(summary_schema["properties"]) == {
        "total",
        "conformity_percent",
        "conforme",
        "nao_conforme",
        "atencao",
        "revisao_humana",
        "nao_avaliavel",
    }
    assert set(finding_schema["properties"]) == {
        "rule_id",
        "status",
        "section_number",
        "requirement",
        "normative_reference",
        "message",
        "correction",
        "evidence",
        "fields",
        "confidence",
    }
    assert set(evidence_schema["properties"]) == {
        "page",
        "text",
        "source_text",
        "found",
        "expected",
        "correction",
        "bounding_box",
    }
    assert set(field_schema["properties"]) == {
        "field_id",
        "label",
        "status",
        "page",
        "evidence",
        "correction",
        "bounding_box",
    }
    assert set(response_schema["required"]) == {
        "rule_set_version",
        "overall_status",
        "summary",
        "document",
        "sections",
        "findings",
        "warnings",
        "ai_assistance",
    }
    ai_schema = components["AiAssistanceResponse"]
    assert set(ai_schema["properties"]) == {
        "enabled",
        "attempted",
        "accepted",
        "estimated_cost_usd",
        "assessments",
        "rejections",
    }
    review_operation = openapi["paths"]["/api/v1/analyses/review-pdf"]["post"]
    review_body = review_operation["requestBody"]
    assert review_body["content"]["multipart/form-data"]["schema"] == schema
    assert "application/pdf" in review_operation["responses"]["200"]["content"]
