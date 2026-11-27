import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from app.modules.ai.evaluation import load_evaluation_cases, run_benchmark
from app.modules.ai.factory import create_ai_assistance_service
from app.shared.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Avalia a assistência de IA contra casos rotulados por profissional."
    )
    parser.add_argument("dataset", type=Path, help="Arquivo JSON com casos revisados.")
    args = parser.parse_args()
    service = create_ai_assistance_service(get_settings())
    if service is None:
        parser.error("FDS_AI_ENABLED deve estar ativo com todos os gates de segurança.")
    cases = load_evaluation_cases(args.dataset)
    metrics = asyncio.run(run_benchmark(cases, service))
    print(json.dumps(asdict(metrics), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
