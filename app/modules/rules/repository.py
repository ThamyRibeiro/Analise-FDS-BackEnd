from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rules.domain import (
    RuleConfigurationError,
    RuleDefinition,
    RuleSet,
    RuleStatus,
    ValidationType,
)
from app.modules.rules.models import RuleDefinitionModel, RuleSetModel


class RuleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_active(self) -> RuleSet:
        active_versions = list(
            (
                await self._session.execute(
                    select(RuleSetModel.version).where(RuleSetModel.active.is_(True))
                )
            ).scalars()
        )
        if len(active_versions) != 1:
            raise RuleConfigurationError("Deve existir exatamente um conjunto de regras ativo.")
        version = active_versions[0]
        models = list(
            (
                await self._session.execute(
                    select(RuleDefinitionModel)
                    .where(RuleDefinitionModel.rule_set_version == version)
                    .order_by(RuleDefinitionModel.position, RuleDefinitionModel.rule_id)
                )
            ).scalars()
        )
        try:
            definitions = tuple(self._to_domain(model) for model in models)
        except ValueError as exc:
            raise RuleConfigurationError("A configuração das regras é inválida.") from exc
        return RuleSet(version=version, definitions=definitions)

    @staticmethod
    def _to_domain(model: RuleDefinitionModel) -> RuleDefinition:
        return RuleDefinition(
            rule_id=model.rule_id,
            rule_set_version=model.rule_set_version,
            normative_reference=model.normative_reference,
            section_number=model.section_number,
            description=model.description,
            validation_type=ValidationType(model.validation_type),
            objective_criterion=model.objective_criterion,
            possible_statuses=tuple(RuleStatus(status) for status in model.possible_statuses),
            expected_justification=model.expected_justification,
            required_evidence=model.required_evidence,
            requires_human_review=model.requires_human_review,
            position=model.position,
        )
