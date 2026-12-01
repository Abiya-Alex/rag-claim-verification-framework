from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProcessingStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"


class UnitType(str, Enum):
    FACTUAL = "factual"
    OPINION = "opinion"
    RECOMMENDATION = "recommendation"
    INSTRUCTION = "instruction"
    QUESTION = "question"
    SUBJECTIVE = "subjective"
    CONVERSATIONAL = "conversational"
    GREETING = "greeting"
    OTHER_NON_VERIFIABLE = "other_non_verifiable"


class DecompositionStatus(str, Enum):
    DECOMPOSED = "decomposed"
    ALREADY_ATOMIC = "already_atomic"
    NOT_FACTUAL = "not_factual"
    AMBIGUOUS = "ambiguous"
    UNABLE_TO_DECOMPOSE = "unable_to_decompose"


class SpanStatus(str, Enum):
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"
    MULTIPLE_MATCHES = "multiple_matches"


class ClaimForm(str, Enum):
    ENTITY_ATTRIBUTE = "entity_attribute"
    RELATION = "relation"
    EVENT = "event"
    COMPARATIVE = "comparative"
    CAUSAL = "causal"
    DEFINITION = "definition"
    EXISTENCE = "existence"
    DERIVED_CONCLUSION = "derived_conclusion"
    OTHER = "other"


class ContextDependency(str, Enum):
    INDEPENDENT = "independent"
    QUESTION_DEPENDENT = "question_dependent"
    RESPONSE_CONTEXT_DEPENDENT = "response_context_dependent"


class ErrorType(str, Enum):
    API_ERROR = "api_error"
    RATE_LIMIT_ERROR = "rate_limit_error"
    INVALID_JSON = "invalid_json"
    SCHEMA_VALIDATION_ERROR = "schema_validation_error"
    EMPTY_RESPONSE = "empty_response"
    SPAN_RESOLUTION_ERROR = "span_resolution_error"
    UNEXPECTED_ERROR = "unexpected_error"


class ErrorInformation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error_type: ErrorType
    error_message: str = Field(min_length=1)
    attempt_count: int = Field(ge=1)


class AtomicClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str = Field(min_length=1)
    claim_sequence: int = Field(ge=1)
    claim_text: str = Field(min_length=1)
    source_sentence_id: int = Field(ge=0)
    source_span_text: str = Field(min_length=1)
    source_char_start: int | None = Field(default=None, ge=0)
    source_char_end: int | None = Field(default=None, ge=1)
    span_status: SpanStatus
    claim_form: ClaimForm
    requires_numeric_reasoning: bool
    requires_temporal_reasoning: bool
    estimated_evidence_hops: Literal[1, 2, 3, "unknown"]
    context_dependency: ContextDependency
    verification_required: bool = True

    @model_validator(mode="after")
    def validate_span_offsets(self) -> "AtomicClaim":
        start = self.source_char_start
        end = self.source_char_end

        if (start is None) != (end is None):
            raise ValueError(
                "source_char_start and source_char_end must both "
                "be present or both be null."
            )

        if start is not None and end is not None and end <= start:
            raise ValueError(
                "source_char_end must be greater than source_char_start."
            )

        if self.span_status == SpanStatus.RESOLVED:
            if start is None or end is None:
                raise ValueError(
                    "Resolved spans require both character offsets."
                )

        if not self.verification_required:
            raise ValueError(
                "A valid extracted factual claim should require verification."
            )

        return self


class SourceUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_sentence_id: int = Field(ge=0)
    source_text: str = Field(min_length=1)
    unit_type: UnitType
    decomposition_status: DecompositionStatus
    verification_required: bool
    claims: list[AtomicClaim] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unit_logic(self) -> "SourceUnit":
        non_factual_types = {
            UnitType.OPINION,
            UnitType.RECOMMENDATION,
            UnitType.INSTRUCTION,
            UnitType.QUESTION,
            UnitType.SUBJECTIVE,
            UnitType.CONVERSATIONAL,
            UnitType.GREETING,
            UnitType.OTHER_NON_VERIFIABLE,
        }

        if self.unit_type in non_factual_types:
            if self.verification_required:
                raise ValueError(
                    "Non-factual units cannot require verification."
                )

            if self.claims:
                raise ValueError(
                    "Non-factual units must have an empty claims list."
                )

            if self.decomposition_status != DecompositionStatus.NOT_FACTUAL:
                raise ValueError(
                    "Non-factual units must use decomposition_status "
                    "'not_factual'."
                )

        if self.unit_type == UnitType.FACTUAL:
            if not self.verification_required:
                if self.decomposition_status not in {
                    DecompositionStatus.AMBIGUOUS,
                    DecompositionStatus.UNABLE_TO_DECOMPOSE,
                }:
                    raise ValueError(
                        "Factual units should normally require verification."
                    )

            if (
                not self.claims
                and self.decomposition_status
                not in {
                    DecompositionStatus.AMBIGUOUS,
                    DecompositionStatus.UNABLE_TO_DECOMPOSE,
                }
            ):
                raise ValueError(
                    "A factual unit must contain at least one claim unless "
                    "it is ambiguous or unable to decompose."
                )

        for claim in self.claims:
            if claim.source_sentence_id != self.source_sentence_id:
                raise ValueError(
                    "Every claim source_sentence_id must match its "
                    "parent source unit."
                )

        return self


class DecompositionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    response_id: str = Field(min_length=1)
    original_question: str | None = None
    source_response: str = Field(min_length=1)
    dataset_name: str | None = None
    example_id: str | None = None
    prompt_version: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    processing_status: ProcessingStatus
    error_information: ErrorInformation | None = None
    units: list[SourceUnit] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_complete_result(self) -> "DecompositionResult":
        sentence_ids = [
            unit.source_sentence_id
            for unit in self.units
        ]

        if len(sentence_ids) != len(set(sentence_ids)):
            raise ValueError(
                "source_sentence_id values must be unique."
            )

        claim_ids = [
            claim.claim_id
            for unit in self.units
            for claim in unit.claims
        ]

        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError(
                "claim_id values must be unique."
            )

        claim_sequences = [
            claim.claim_sequence
            for unit in self.units
            for claim in unit.claims
        ]

        if len(claim_sequences) != len(set(claim_sequences)):
            raise ValueError(
                "claim_sequence values must be unique."
            )

        if claim_sequences:
            expected_sequences = list(
                range(1, len(claim_sequences) + 1)
            )

            if sorted(claim_sequences) != expected_sequences:
                raise ValueError(
                    "claim_sequence values must begin at 1 and be "
                    "continuous."
                )

        if self.processing_status == ProcessingStatus.FAILED:
            if self.error_information is None:
                raise ValueError(
                    "Failed results require error_information."
                )

        if self.processing_status == ProcessingStatus.SUCCESS:
            if self.error_information is not None:
                raise ValueError(
                    "Successful results must not contain error_information."
                )

            if not self.units:
                raise ValueError(
                    "Successful results must contain at least one unit."
                )

        return self
