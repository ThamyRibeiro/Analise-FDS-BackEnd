import asyncio
from collections.abc import AsyncIterator
from io import BytesIO

import pytest
from app.modules.analyses.domain import InvalidMultipartError, PdfTooLargeError
from app.modules.analyses.multipart import InMemoryMultipartReader, InMemoryPdfUpload
from python_multipart.exceptions import MultipartParseError
from starlette.datastructures import Headers


class FakeStreamingRequest:
    def __init__(self, *, headers: dict[str, str], chunks: list[bytes]) -> None:
        self._headers = Headers(headers)
        self._chunks = chunks

    @property
    def headers(self) -> Headers:
        return self._headers

    async def stream(self) -> AsyncIterator[bytes]:
        for chunk in self._chunks:
            yield chunk


class CancelledStreamingRequest(FakeStreamingRequest):
    async def stream(self) -> AsyncIterator[bytes]:
        yield self._chunks[0]
        raise asyncio.CancelledError


def multipart_body(content: bytes, *, boundary: str = "test") -> bytes:
    return (
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="sample.pdf"\r\n'
            "Content-Type: application/pdf\r\n"
            "\r\n"
        ).encode()
        + content
        + f"\r\n--{boundary}--\r\n".encode()
    )


def test_reads_chunked_request_without_content_length() -> None:
    body = multipart_body(b"%PDF-content")
    request = FakeStreamingRequest(
        headers={"Content-Type": "multipart/form-data; boundary=test"},
        chunks=[body[:20], body[20:]],
    )
    reader = InMemoryMultipartReader(max_file_size=100, max_overhead_size=1024)

    upload = asyncio.run(reader.read(request))

    assert upload.stream.read() == b"%PDF-content"
    upload.close()
    upload.close()


def test_interrupts_stream_when_total_body_exceeds_limit() -> None:
    request = FakeStreamingRequest(
        headers={"Content-Type": "multipart/form-data; boundary=test"},
        chunks=[b"x" * 1030],
    )
    reader = InMemoryMultipartReader(max_file_size=5, max_overhead_size=1024)

    with pytest.raises(PdfTooLargeError):
        asyncio.run(reader.read(request))


def test_translates_multipart_parser_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BrokenMultipartParser:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        def write(self, _chunk: bytes) -> int:
            raise MultipartParseError("invalid multipart")

        def finalize(self) -> None:
            pass

    monkeypatch.setattr(
        "app.modules.analyses.multipart.MultipartParser",
        BrokenMultipartParser,
    )
    request = FakeStreamingRequest(
        headers={"Content-Type": "multipart/form-data; boundary=test"},
        chunks=[b"invalid"],
    )
    reader = InMemoryMultipartReader(max_file_size=100, max_overhead_size=1024)

    with pytest.raises(InvalidMultipartError):
        asyncio.run(reader.read(request))


def test_upload_close_clears_buffer() -> None:
    upload = InMemoryPdfUpload(BytesIO(b"sensitive"))

    upload.close()

    assert upload.stream.closed is True


def test_cancellation_closes_in_memory_buffer(monkeypatch: pytest.MonkeyPatch) -> None:
    created_streams: list[BytesIO] = []

    def tracked_bytes_io(initial_bytes: bytes = b"") -> BytesIO:
        stream = BytesIO(initial_bytes)
        created_streams.append(stream)
        return stream

    monkeypatch.setattr("app.modules.analyses.multipart.BytesIO", tracked_bytes_io)
    request = CancelledStreamingRequest(
        headers={"Content-Type": "multipart/form-data; boundary=test"},
        chunks=[multipart_body(b"%PDF-content")[:100]],
    )
    reader = InMemoryMultipartReader(max_file_size=100, max_overhead_size=1024)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(reader.read(request))

    assert created_streams
    assert all(stream.closed for stream in created_streams)
