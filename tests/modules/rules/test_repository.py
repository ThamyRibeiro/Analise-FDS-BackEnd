import asyncio
from typing import cast

import pytest
from app.modules.rules.domain import RuleConfigurationError, ValidationType
from app.modules.rules.models import RuleDefinitionModel, RuleSetModel
from app.modules.rules.repository import RuleRepository
from app.shared.database import SessionFactory
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update


def test_loads_complete_active_rule_set(client: TestClient) -> None:
    async def load() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            rule_set = await RuleRepository(session).get_active()

        assert rule_set.version == "abnt-nbr-14725-2023-mvp.7"
        assert len(rule_set.definitions) == 39
        assert rule_set.definitions[0].rule_id == "FDS-EST-001"
        assert rule_set.definitions[3].requires_human_review is True
        assert rule_set.definitions[6].validation_type is ValidationType.TECHNICAL
        assert rule_set.definitions[23].rule_id == "FDS-DET-001"
        assert rule_set.definitions[28].rule_id == "FDS-CRZ-001"
        assert rule_set.definitions[-1].rule_id == "FDS-CRZ-011"
        assert rule_set.definitions[31].normative_reference.endswith("Anexo A, 2.2")

    asyncio.run(load())


def test_rejects_when_there_is_no_active_rule_set(client: TestClient) -> None:
    async def load() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            await session.execute(update(RuleSetModel).values(active=False))
            await session.commit()
            with pytest.raises(RuleConfigurationError):
                await RuleRepository(session).get_active()

    asyncio.run(load())


def test_rejects_when_more_than_one_rule_set_is_active(client: TestClient) -> None:
    async def load() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            session.add(RuleSetModel(version="other", description="Outro", active=True))
            await session.commit()
            with pytest.raises(RuleConfigurationError):
                await RuleRepository(session).get_active()

    asyncio.run(load())


def test_rejects_invalid_persisted_enum(client: TestClient) -> None:
    async def load() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            await session.execute(
                update(RuleDefinitionModel)
                .where(RuleDefinitionModel.rule_id == "FDS-EST-001")
                .values(validation_type="invalid")
            )
            await session.commit()
            with pytest.raises(RuleConfigurationError):
                await RuleRepository(session).get_active()

    asyncio.run(load())
