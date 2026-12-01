from __future__ import annotations

import json
from enum import Enum
from typing import Any

from groq import Groq
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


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


class UnitClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_sentence_id: int = Field(ge=0)
    unit_type: UnitType
    verification_required: bool

    @model_validator(mode="after")
    def validate_verification_flag(
        self,
    ) -> "UnitClassification":
        if self.unit_type == UnitType.FACTUAL:
            if not self.verification_required:
                raise ValueError(
                    "Factual units must require verification."
                )
        elif self.verification_required:
            raise ValueError(
                "Non-factual units cannot require verification."
            )

        return self


class ClassificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    classifications: list[UnitClassification]


class ClassificationError(RuntimeError):
    """Raised when source-unit classification fails."""


def _build_user_message(
    response_text: str,
    units: list[dict[str, Any]],
) -> str:
    units_json = json.dumps(
        units,
        ensure_ascii=False,
        indent=2,
    )

    return (
        "Complete response:\n"
        f"{response_text}\n\n"
        "Source units to classify:\n"
        f"{units_json}"
    )


def _validate_input_units(
    units: list[dict[str, Any]],
) -> None:
    if not isinstance(units, list) or not units:
        raise ValueError(
            "units must be a non-empty list."
        )

    unit_ids = []

    for unit in units:
        if "source_sentence_id" not in unit:
            raise ValueError(
                "Each unit requires source_sentence_id."
            )

        if "source_text" not in unit:
            raise ValueError(
                "Each unit requires source_text."
            )

        if not str(unit["source_text"]).strip():
            raise ValueError(
                "source_text cannot be empty."
            )

        unit_ids.append(unit["source_sentence_id"])

    expected_ids = list(range(len(units)))

    if unit_ids != expected_ids:
        raise ValueError(
            "Source-unit IDs must begin at zero "
            "and be continuous."
        )


def _validate_output_coverage(
    units: list[dict[str, Any]],
    result: ClassificationResult,
) -> None:
    expected_ids = [
        unit["source_sentence_id"]
        for unit in units
    ]

    returned_ids = [
        item.source_sentence_id
        for item in result.classifications
    ]

    if returned_ids != expected_ids:
        raise ClassificationError(
            "Returned classifications do not cover "
            "all source units in the correct order."
        )

    if len(result.classifications) != len(units):
        raise ClassificationError(
            "The number of classifications does not "
            "match the number of source units."
        )


def classify_source_units(
    *,
    client: Groq,
    response_text: str,
    units: list[dict[str, Any]],
    model_name: str,
    system_prompt: str,
    temperature: float = 0,
) -> list[dict[str, Any]]:
    """
    Classify source units as factual or non-factual.

    This function does not resolve references or
    decompose factual claims.
    """
    if not isinstance(response_text, str):
        raise TypeError(
            "response_text must be a string."
        )

    if not response_text.strip():
        raise ValueError(
            "response_text cannot be empty."
        )

    _validate_input_units(units)

    user_message = _build_user_message(
        response_text=response_text,
        units=units,
    )

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ],
        temperature=temperature,
        response_format={"type": "json_object"},
    )

    raw_output = response.choices[0].message.content

    if not raw_output or not raw_output.strip():
        raise ClassificationError(
            "The model returned an empty response."
        )

    try:
        parsed_output = json.loads(raw_output)
    except json.JSONDecodeError as error:
        raise ClassificationError(
            "The model output was not valid JSON."
        ) from error

    result = ClassificationResult.model_validate(
        parsed_output
    )

    _validate_output_coverage(
        units=units,
        result=result,
    )

    return [
        classification.model_dump(mode="json")
        for classification in result.classifications
    ]
