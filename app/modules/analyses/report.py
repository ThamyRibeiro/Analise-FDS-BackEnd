from collections import Counter

from app.modules.analyses.domain import (
    AnalysisFieldResult,
    AnalysisFinding,
    AnalysisReport,
    AnalysisResult,
    AnalysisSummary,
    DetectedSection,
    FindingEvidence,
)
from app.modules.analyses.guidance import field_correction, finding_correction
from app.modules.rules.domain import RuleDefinition, RuleResult, RuleStatus

_STATUS_SEVERITY = {
    RuleStatus.NON_COMPLIANT: 0,
    RuleStatus.HUMAN_REVIEW: 1,
    RuleStatus.ATTENTION: 2,
    RuleStatus.NOT_EVALUABLE: 3,
    RuleStatus.COMPLIANT: 4,
}
_MAX_EVIDENCE_TEXT_LENGTH = 300


class AnalysisReportBuilder:
    def build(self, result: AnalysisResult) -> AnalysisReport:
        definitions = {definition.rule_id: definition for definition in result.rules.definitions}
        findings = tuple(
            sorted(
                (
                    self._build_finding(rule, definitions[rule.rule_id], result.structure.sections)
                    for rule in result.rules.results
                ),
                key=self._finding_order,
            )
        )
        summary = self._build_summary(result.rules.results)
        return AnalysisReport(
            overall_status=self._overall_status(result.rules.results),
            summary=summary,
            findings=findings,
        )

    @staticmethod
    def _build_summary(results: tuple[RuleResult, ...]) -> AnalysisSummary:
        counts = Counter(result.status for result in results)
        return AnalysisSummary(
            compliant=counts[RuleStatus.COMPLIANT],
            non_compliant=counts[RuleStatus.NON_COMPLIANT],
            attention=counts[RuleStatus.ATTENTION],
            human_review=counts[RuleStatus.HUMAN_REVIEW],
            not_evaluable=counts[RuleStatus.NOT_EVALUABLE],
        )

    @staticmethod
    def _overall_status(results: tuple[RuleResult, ...]) -> RuleStatus:
        statuses = {result.status for result in results}
        for status in (
            RuleStatus.NON_COMPLIANT,
            RuleStatus.HUMAN_REVIEW,
            RuleStatus.ATTENTION,
        ):
            if status in statuses:
                return status
        if statuses == {RuleStatus.NOT_EVALUABLE}:
            return RuleStatus.NOT_EVALUABLE
        if statuses == {RuleStatus.COMPLIANT}:
            return RuleStatus.COMPLIANT
        return RuleStatus.ATTENTION

    @staticmethod
    def _build_finding(
        result: RuleResult,
        definition: RuleDefinition,
        sections: tuple[DetectedSection, ...],
    ) -> AnalysisFinding:
        evidence = AnalysisReportBuilder._build_evidence(result, sections)
        confidence = None if result.status is RuleStatus.NOT_EVALUABLE else 1.0
        return AnalysisFinding(
            rule_id=result.rule_id,
            status=result.status,
            section_number=result.section_number,
            requirement=definition.description,
            normative_reference=definition.normative_reference,
            message=result.justification,
            correction=finding_correction(result),
            evidence=evidence,
            fields=tuple(
                AnalysisFieldResult(
                    field_id=field.field_id,
                    label=field.label,
                    status=field.status,
                    page=field.page,
                    evidence=field.evidence,
                    correction=field_correction(field),
                    bounding_box=field.bounding_box,
                )
                for field in result.fields
            ),
            confidence=confidence,
        )

    @staticmethod
    def _build_evidence(
        result: RuleResult,
        sections: tuple[DetectedSection, ...],
    ) -> tuple[FindingEvidence, ...]:
        if result.evidence:
            return tuple(
                FindingEvidence(
                    page=evidence.page,
                    text=evidence.text[:_MAX_EVIDENCE_TEXT_LENGTH],
                    source_text=(evidence.source_text or evidence.text)[:_MAX_EVIDENCE_TEXT_LENGTH],
                    found=(evidence.found or evidence.source_text or evidence.text)[
                        :_MAX_EVIDENCE_TEXT_LENGTH
                    ],
                    expected=(
                        evidence.expected[:_MAX_EVIDENCE_TEXT_LENGTH] if evidence.expected else None
                    ),
                    correction=evidence.correction,
                    bounding_box=evidence.bounding_box,
                )
                for evidence in result.evidence
            )
        pages = set(result.pages)
        seen: set[tuple[int, str]] = set()
        evidence: list[FindingEvidence] = []
        for section in sections:
            key = (section.start_page, section.heading)
            if section.start_page not in pages or key in seen:
                continue
            seen.add(key)
            evidence.append(
                FindingEvidence(
                    page=section.start_page,
                    text=section.heading[:_MAX_EVIDENCE_TEXT_LENGTH],
                    source_text=section.heading[:_MAX_EVIDENCE_TEXT_LENGTH],
                    found=section.heading[:_MAX_EVIDENCE_TEXT_LENGTH],
                    expected=None,
                    correction=None,
                    bounding_box=None,
                )
            )
        return tuple(evidence)

    @staticmethod
    def _finding_order(finding: AnalysisFinding) -> tuple[int, int, str]:
        section = finding.section_number if finding.section_number is not None else 0
        return section, _STATUS_SEVERITY[finding.status], finding.rule_id
