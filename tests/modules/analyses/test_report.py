from dataclasses import replace

import pytest
from app.modules.ai.domain import AiAssistanceResult
from app.modules.analyses.domain import (
    AnalysisResult,
    DetectedSection,
    ExtractedPage,
    ExtractedPdf,
    PageExtractionStatus,
    StructuralAnalysis,
    TextExtractionQuality,
)
from app.modules.analyses.report import AnalysisReportBuilder
from app.modules.rules.catalog import initial_rule_set
from app.modules.rules.domain import RuleEvaluation, RuleResult, RuleStatus


def analysis_result(*statuses: RuleStatus) -> AnalysisResult:
    rule_set = initial_rule_set()
    definitions = rule_set.definitions[: len(statuses)]
    results = tuple(
        RuleResult(
            rule_id=definition.rule_id,
            status=status,
            section_number=definition.section_number,
            pages=(1,),
            justification=f"Resultado {definition.rule_id}",
        )
        for definition, status in zip(definitions, statuses, strict=True)
    )
    section = DetectedSection(
        number=1,
        displayed_number="1",
        title="IDENTIFICAÇÃO",
        heading="1 - IDENTIFICAÇÃO",
        start_page=1,
        end_page=1,
        content="Conteúdo que não deve virar evidência",
    )
    return AnalysisResult(
        document=ExtractedPdf(
            size_bytes=1,
            pages=(
                ExtractedPage(
                    number=1,
                    text="Texto",
                    blocks=(),
                    status=PageExtractionStatus.EXTRACTED,
                ),
            ),
            text_extraction_quality=TextExtractionQuality.GOOD,
            warnings=(),
        ),
        structure=StructuralAnalysis(
            sections=(section,),
            missing_sections=tuple(range(2, 17)),
            duplicate_sections=(),
            sections_in_order=True,
        ),
        rules=RuleEvaluation(
            rule_set_version=rule_set.version,
            definitions=definitions,
            results=results,
        ),
        ai_assistance=AiAssistanceResult(attempted=0, assessments=(), rejections=()),
    )


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ((RuleStatus.COMPLIANT,) * 7, RuleStatus.COMPLIANT),
        ((RuleStatus.NOT_EVALUABLE,) * 7, RuleStatus.NOT_EVALUABLE),
        (
            (RuleStatus.COMPLIANT,) * 6 + (RuleStatus.ATTENTION,),
            RuleStatus.ATTENTION,
        ),
        (
            (RuleStatus.ATTENTION,) * 6 + (RuleStatus.HUMAN_REVIEW,),
            RuleStatus.HUMAN_REVIEW,
        ),
        (
            (RuleStatus.HUMAN_REVIEW,) * 6 + (RuleStatus.NON_COMPLIANT,),
            RuleStatus.NON_COMPLIANT,
        ),
        (
            (RuleStatus.COMPLIANT,) * 6 + (RuleStatus.NOT_EVALUABLE,),
            RuleStatus.ATTENTION,
        ),
    ],
)
def test_calculates_overall_status(statuses: tuple[RuleStatus, ...], expected: RuleStatus) -> None:
    report = AnalysisReportBuilder().build(analysis_result(*statuses))

    assert report.overall_status is expected
    assert report.summary.total == 7
    assert report.summary.conformity_percent == round(
        100 * statuses.count(RuleStatus.COMPLIANT) / 7, 1
    )


def test_builds_explainable_findings_ordered_by_severity() -> None:
    report = AnalysisReportBuilder().build(
        analysis_result(
            RuleStatus.COMPLIANT,
            RuleStatus.ATTENTION,
            RuleStatus.NON_COMPLIANT,
            RuleStatus.HUMAN_REVIEW,
            RuleStatus.NOT_EVALUABLE,
            RuleStatus.COMPLIANT,
            RuleStatus.COMPLIANT,
        )
    )

    assert [finding.status for finding in report.findings] == [
        RuleStatus.NON_COMPLIANT,
        RuleStatus.HUMAN_REVIEW,
        RuleStatus.ATTENTION,
        RuleStatus.NOT_EVALUABLE,
        RuleStatus.COMPLIANT,
        RuleStatus.COMPLIANT,
        RuleStatus.COMPLIANT,
    ]
    finding = report.findings[0]
    assert finding.requirement
    assert finding.normative_reference.startswith("ABNT NBR 14725:2023")
    assert finding.message == "Resultado FDS-EST-003"
    assert finding.evidence[0].text == "1 - IDENTIFICAÇÃO"
    assert finding.confidence == 1.0
    assert all(
        item.correction is None for item in report.findings if item.status is RuleStatus.COMPLIANT
    )
    not_evaluable = next(
        item for item in report.findings if item.status is RuleStatus.NOT_EVALUABLE
    )
    assert not_evaluable.confidence is None


def test_limits_and_deduplicates_heading_evidence() -> None:
    result = analysis_result(*(RuleStatus.COMPLIANT,) * 7)
    long_heading = "X" * 400
    duplicate = replace(result.structure.sections[0], heading=long_heading)
    result = replace(
        result,
        structure=replace(result.structure, sections=(duplicate, duplicate)),
    )

    report = AnalysisReportBuilder().build(result)

    assert report.findings[0].evidence[0].text == "X" * 300
    assert len(report.findings[0].evidence) == 1
