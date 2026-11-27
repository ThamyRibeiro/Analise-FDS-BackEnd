import argparse
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from uuid import uuid4


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(round((len(ordered) - 1) * fraction), len(ordered) - 1)
    return ordered[index]


def login(base_url: str, email: str, password: str, timeout: float) -> str:
    cookies = CookieJar()
    opener = build_opener(HTTPCookieProcessor(cookies))
    request = Request(
        f"{base_url}/api/v1/auth/login",
        data=json.dumps({"email": email, "password": password}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with opener.open(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Login falhou com HTTP {response.status}.")
    return "; ".join(f"{cookie.name}={cookie.value}" for cookie in cookies)


def multipart_body(filename: str, pdf_bytes: bytes) -> tuple[bytes, str]:
    boundary = f"fds-load-{uuid4().hex}"
    prefix = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; '
        f'filename="{filename}"\r\n'
        "Content-Type: application/pdf\r\n\r\n"
    ).encode()
    return prefix + pdf_bytes + f"\r\n--{boundary}--\r\n".encode(), boundary


def submit(
    base_url: str,
    cookie: str,
    body: bytes,
    boundary: str,
    timeout: float,
) -> tuple[int, float]:
    request = Request(
        f"{base_url}/api/v1/analyses",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Cookie": cookie,
        },
        method="POST",
    )
    started_at = perf_counter()
    try:
        with urlopen(request, timeout=timeout) as response:
            status = response.status
    except HTTPError as exc:
        status = exc.code
    return status, (perf_counter() - started_at) * 1000


def execute(args: argparse.Namespace) -> int:
    email = os.environ.get("FDS_LOAD_TEST_EMAIL")
    password = os.environ.get("FDS_LOAD_TEST_PASSWORD")
    if not email or not password:
        raise SystemExit("Defina FDS_LOAD_TEST_EMAIL e FDS_LOAD_TEST_PASSWORD.")

    pdf_path = Path(args.pdf)
    pdf_bytes = pdf_path.read_bytes()
    cookie = login(args.base_url, email, password, args.timeout)
    body, boundary = multipart_body(pdf_path.name, pdf_bytes)

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        results = list(
            executor.map(
                lambda _index: submit(args.base_url, cookie, body, boundary, args.timeout),
                range(args.requests),
            )
        )

    status_counts = Counter(status for status, _duration in results)
    durations = [duration for _status, duration in results]
    report = {
        "requests": args.requests,
        "concurrency": args.concurrency,
        "pdf_size_bytes": len(pdf_bytes),
        "status_counts": dict(sorted(status_counts.items())),
        "latency_ms": {
            "min": round(min(durations), 2),
            "p50": round(percentile(durations, 0.50), 2),
            "p95": round(percentile(durations, 0.95), 2),
            "max": round(max(durations), 2),
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(status in {200, 429, 503} for status in status_counts) else 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Teste de carga autenticado e sem persistência.")
    parser.add_argument("pdf", help="Caminho de uma FDS de teste autorizada.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=5)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=90)
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1:
        parser.error("requests e concurrency devem ser positivos")
    return args


if __name__ == "__main__":
    raise SystemExit(execute(parse_args()))
