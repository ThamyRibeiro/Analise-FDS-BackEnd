from __future__ import annotations

from collections.abc import AsyncIterator
from io import BytesIO
from pathlib import PurePath
from typing import Protocol

from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header
from starlette.datastructures import Headers

from app.modules.analyses.domain import (
    InvalidMultipartError,
    MultipleFilesError,
    PdfTooLargeError,
    UnsupportedMediaTypeError,
)


class StreamingRequest(Protocol):
    @property
    def headers(self) -> Headers: ...

    def stream(self) -> AsyncIterator[bytes]: ...


class InMemoryPdfUpload:
    def __init__(self, stream: BytesIO) -> None:
        self.stream = stream

    @property
    def size_bytes(self) -> int:
        return self.stream.getbuffer().nbytes

    def close(self) -> None:
        if self.stream.closed:
            return
        self.stream.seek(0)
        self.stream.truncate(0)
        self.stream.close()


class _MultipartState:
    def __init__(self, max_file_size: int) -> None:
        self._max_file_size = max_file_size
        self._stream = BytesIO()
        self._header_field = bytearray()
        self._header_value = bytearray()
        self._headers: dict[bytes, bytes] = {}
        self._file_count = 0
        self._current_part_is_file = False
        self._file_complete = False
        self._message_complete = False

    def on_part_begin(self) -> None:
        self._header_field.clear()
        self._header_value.clear()
        self._headers.clear()
        self._current_part_is_file = False

    def on_header_field(self, data: bytes, start: int, end: int) -> None:
        self._header_field.extend(data[start:end])

    def on_header_value(self, data: bytes, start: int, end: int) -> None:
        self._header_value.extend(data[start:end])

    def on_header_end(self) -> None:
        name = bytes(self._header_field).lower()
        if not name or name in self._headers:
            raise InvalidMultipartError
        self._headers[name] = bytes(self._header_value)
        self._header_field.clear()
        self._header_value.clear()

    def on_headers_finished(self) -> None:
        disposition, options = parse_options_header(self._headers.get(b"content-disposition"))
        filename = options.get(b"filename")
        if filename is not None:
            self._file_count += 1
            if self._file_count > 1:
                raise MultipleFilesError

        if disposition != b"form-data" or options.get(b"name") != b"file" or filename is None:
            raise InvalidMultipartError

        decoded_filename = filename.decode("utf-8", errors="replace")
        media_type, _ = parse_options_header(self._headers.get(b"content-type"))
        if (
            PurePath(decoded_filename).suffix.casefold() != ".pdf"
            or media_type.lower() != b"application/pdf"
        ):
            raise UnsupportedMediaTypeError
        self._current_part_is_file = True

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        chunk = data[start:end]
        if self._stream.tell() + len(chunk) > self._max_file_size:
            raise PdfTooLargeError(self._max_file_size)
        self._stream.write(chunk)

    def on_part_end(self) -> None:
        self._file_complete = True

    def on_end(self) -> None:
        self._message_complete = True

    def finish(self) -> InMemoryPdfUpload:
        if (
            not self._message_complete
            or self._file_count != 1
            or not self._file_complete
            or self._stream.tell() == 0
        ):
            raise InvalidMultipartError
        self._stream.seek(0)
        upload = InMemoryPdfUpload(self._stream)
        self._stream = BytesIO()
        return upload

    def close(self) -> None:
        self._stream.seek(0)
        self._stream.truncate(0)
        self._stream.close()


class InMemoryMultipartReader:
    def __init__(self, *, max_file_size: int, max_overhead_size: int) -> None:
        self._max_file_size = max_file_size
        self._max_body_size = max_file_size + max_overhead_size

    async def read(self, request: StreamingRequest) -> InMemoryPdfUpload:
        content_type, options = parse_options_header(request.headers.get("content-type"))
        boundary = options.get(b"boundary")
        if content_type != b"multipart/form-data" or boundary is None:
            raise InvalidMultipartError

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError as exc:
                raise InvalidMultipartError from exc
            if declared_size < 0:
                raise InvalidMultipartError
            if declared_size > self._max_body_size:
                raise PdfTooLargeError(self._max_file_size)

        state = _MultipartState(self._max_file_size)
        parser = MultipartParser(
            boundary,
            callbacks={
                "on_part_begin": state.on_part_begin,
                "on_part_data": state.on_part_data,
                "on_part_end": state.on_part_end,
                "on_header_field": state.on_header_field,
                "on_header_value": state.on_header_value,
                "on_header_end": state.on_header_end,
                "on_headers_finished": state.on_headers_finished,
                "on_end": state.on_end,
            },
            max_size=self._max_body_size,
        )
        received_size = 0
        try:
            async for chunk in request.stream():
                received_size += len(chunk)
                if received_size > self._max_body_size:
                    raise PdfTooLargeError(self._max_file_size)
                parser.write(chunk)
            parser.finalize()
            return state.finish()
        except MultipartParseError as exc:
            state.close()
            raise InvalidMultipartError from exc
        except BaseException:
            state.close()
            raise
