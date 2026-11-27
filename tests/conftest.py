import asyncio
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.main import create_app
from app.modules.rules.catalog import INITIAL_RULE_DEFINITIONS, RULE_SET_VERSION
from app.modules.rules.models import RuleDefinitionModel, RuleSetModel
from app.shared.config import Settings
from app.shared.database import Base
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_path = tmp_path / "private.pem"
    public_path = tmp_path / "public.pem"
    private_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    return Settings(
        _env_file=None,
        environment="test",
        app_version="test-version",
        database_url=SecretStr(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"),
        jwt_private_key_path=private_path,
        jwt_public_key_path=public_path,
        auth_rate_limit_requests=100,
        analysis_rate_limit_requests=100,
        analysis_concurrency_limit=8,
    )


async def create_schema(client_app: FastAPI) -> None:
    engine = client_app.state.engine
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = client_app.state.session_factory
    async with session_factory() as session:
        session.add(
            RuleSetModel(
                version=RULE_SET_VERSION,
                description="Conjunto inicial de teste",
                active=True,
            )
        )
        session.add_all(
            RuleDefinitionModel(
                rule_set_version=RULE_SET_VERSION,
                rule_id=definition.rule_id,
                normative_reference=definition.normative_reference,
                section_number=definition.section_number,
                description=definition.description,
                validation_type=definition.validation_type.value,
                objective_criterion=definition.objective_criterion,
                possible_statuses=[status.value for status in definition.possible_statuses],
                expected_justification=definition.expected_justification,
                required_evidence=definition.required_evidence,
                requires_human_review=definition.requires_human_review,
                position=position,
            )
            for position, definition in enumerate(INITIAL_RULE_DEFINITIONS, start=1)
        )
        await session.commit()


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    asyncio.run(create_schema(app))
    with TestClient(app) as test_client:
        yield test_client
