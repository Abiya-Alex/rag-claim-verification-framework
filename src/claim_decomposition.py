from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from groq import Groq
from pydantic import ValidationError

from schemas import DecompositionResult


class ClaimDecompositionError(RuntimeError):
    """Raised when integrated claim decomposition fails."""


def _build_cache_key(
    *,
    response_id: str,
    source_response: str,
    model_name: str,
    prompt_version: str,
) -> str:
    raw_key = (
        f"{response_id}|{model_name}|"
        f"{prompt_version}|{source_response}"
    )

    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _build_user_message(
    *,
    response_id: str,
    source_response: str,
    source_units: list[dict[str, Any]],
    original_question: str | None,
    dataset_name: str | None,
    example_id: str | None,
    prompt_version: str,
    model_name: str,
) -> str:
    payload = {
        "response_id": response_id,
        "original_question": original_question,
        "source_response": source_response,
        "dataset_name": dataset_name,
        "example_id": example_id,
        "prompt_version": prompt_version,
        "model_name": model_name,
        "source_units": source_units,
    }

    return json.dumps(payload, ensure_ascii=False, indent=2)


def _validate_source_unit_coverage(
    *,
    source_units: list[dict[str, Any]],
    parsed_output: dict[str, Any],
) -> None:
    returned_units = parsed_output.get("units", [])

    expected_ids = [
        unit["source_sentence_id"]
        for unit in source_units
    ]

    returned_ids = [
        unit.get("source_sentence_id")
        for unit in returned_units
    ]

    if returned_ids != expected_ids:
        raise ClaimDecompositionError(
            "Returned source-unit IDs do not exactly match "
            "the segmented input units."
        )

    if len(returned_units) != len(source_units):
        raise ClaimDecompositionError(
            "The number of returned source units does not "
            "match the input."
        )

    original_text_by_id = {
        unit["source_sentence_id"]: unit["source_text"]
        for unit in source_units
    }

    for returned_unit in returned_units:
        sentence_id = returned_unit["source_sentence_id"]
        expected_text = original_text_by_id[sentence_id]

        if returned_unit.get("source_text") != expected_text:
            returned_unit["source_text"] = expected_text


def _validate_claim_prefixes(
    *,
    response_id: str,
    parsed_output: dict[str, Any],
) -> None:
    expected_prefix = f"{response_id}_c"

    for unit in parsed_output.get("units", []):
        for claim in unit.get("claims", []):
            claim_id = claim.get("claim_id", "")

            if not claim_id.startswith(expected_prefix):
                raise ClaimDecompositionError(
                    f"Invalid claim_id prefix: {claim_id}"
                )


def _normalise_claim_sequences(
    *,
    parsed_output: dict[str, Any],
) -> None:
    """Assign unique continuous claim sequence numbers."""
    sequence = 1

    for unit in parsed_output.get("units", []):
        for claim in unit.get("claims", []):
            claim["claim_sequence"] = sequence
            sequence += 1


def _resolve_source_spans(
    *,
    source_response: str,
    parsed_output: dict[str, Any],
) -> None:
    for unit in parsed_output.get("units", []):
        for claim in unit.get("claims", []):
            span_text = claim.get("source_span_text", "")

            if not span_text:
                claim["source_char_start"] = None
                claim["source_char_end"] = None
                claim["span_status"] = "unresolved"
                continue

            first_index = source_response.find(span_text)

            if first_index == -1:
                claim["source_char_start"] = None
                claim["source_char_end"] = None
                claim["span_status"] = "unresolved"
                continue

            second_index = source_response.find(
                span_text,
                first_index + 1,
            )

            if second_index != -1:
                claim["source_char_start"] = None
                claim["source_char_end"] = None
                claim["span_status"] = "multiple_matches"
                continue

            claim["source_char_start"] = first_index
            claim["source_char_end"] = (
                first_index + len(span_text)
            )
            claim["span_status"] = "resolved"


def _log_failure(
    *,
    failure_log_path: Path | None,
    response_id: str,
    model_name: str,
    prompt_version: str,
    attempt_number: int,
    error: Exception,
    raw_output: str | None = None,
) -> None:
    """Append one failed decomposition attempt to a JSONL log."""
    if failure_log_path is None:
        return

    failure_log_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    record = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "response_id": response_id,
        "model_name": model_name,
        "prompt_version": prompt_version,
        "attempt_number": attempt_number,
        "error_type": type(error).__name__,
        "error_message": str(error),
        "raw_output": raw_output,
    }

    with failure_log_path.open(
        "a",
        encoding="utf-8",
    ) as file:
        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
            )
            + "\n"
        )


def decompose_response(
    *,
    client: Groq,
    response_text: str,
    response_id: str,
    source_units: list[dict[str, Any]],
    model_name: str,
    prompt_version: str,
    system_prompt: str,
    original_question: str | None = None,
    dataset_name: str | None = None,
    example_id: str | None = None,
    temperature: float = 0,
    cache_dir: Path | None = None,
    failure_log_path: Path | None = None,
    max_retries: int = 3,
) -> DecompositionResult:
    if not isinstance(response_text, str):
        raise TypeError("response_text must be a string.")

    if not response_text.strip():
        raise ValueError("response_text cannot be empty.")

    if not isinstance(response_id, str) or not response_id.strip():
        raise ValueError("response_id cannot be empty.")

    if not isinstance(source_units, list) or not source_units:
        raise ValueError("source_units cannot be empty.")

    if max_retries < 1:
        raise ValueError("max_retries must be at least 1.")

    cache_path: Path | None = None

    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)

        cache_key = _build_cache_key(
            response_id=response_id,
            source_response=response_text,
            model_name=model_name,
            prompt_version=prompt_version,
        )

        cache_path = cache_dir / f"{cache_key}.json"

        if cache_path.exists():
            cached_data = json.loads(
                cache_path.read_text(encoding="utf-8")
            )

            return DecompositionResult.model_validate(cached_data)

    user_message = _build_user_message(
        response_id=response_id,
        source_response=response_text,
        source_units=source_units,
        original_question=original_question,
        dataset_name=dataset_name,
        example_id=example_id,
        prompt_version=prompt_version,
        model_name=model_name,
    )

    last_error: Exception | None = None
    parsed_output: dict[str, Any] | None = None

    for attempt_number in range(1, max_retries + 1):
        raw_output: str | None = None

        try:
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
                response_format={
                    "type": "json_object",
                },
            )

            raw_output = response.choices[0].message.content

            if not raw_output or not raw_output.strip():
                raise ClaimDecompositionError(
                    "The model returned an empty response."
                )

            parsed_output = json.loads(raw_output)
            break

        except Exception as error:
            last_error = error

            _log_failure(
                failure_log_path=failure_log_path,
                response_id=response_id,
                model_name=model_name,
                prompt_version=prompt_version,
                attempt_number=attempt_number,
                error=error,
                raw_output=raw_output,
            )

            if attempt_number >= max_retries:
                raise ClaimDecompositionError(
                    "Decomposition failed after "
                    f"{max_retries} attempts: {error}"
                ) from error

            wait_seconds = min(
                2 ** (attempt_number - 1),
                8,
            )
            time.sleep(wait_seconds)

    if parsed_output is None:
        raise ClaimDecompositionError(
            f"No valid output was produced: {last_error}"
        )

    parsed_output["response_id"] = response_id
    parsed_output["original_question"] = original_question
    parsed_output["source_response"] = response_text
    parsed_output["dataset_name"] = dataset_name
    parsed_output["example_id"] = example_id
    parsed_output["prompt_version"] = prompt_version
    parsed_output["model_name"] = model_name

    _validate_source_unit_coverage(
        source_units=source_units,
        parsed_output=parsed_output,
    )

    _validate_claim_prefixes(
        response_id=response_id,
        parsed_output=parsed_output,
    )

    _normalise_claim_sequences(
        parsed_output=parsed_output,
    )

    _resolve_source_spans(
        source_response=response_text,
        parsed_output=parsed_output,
    )

    try:
        validated_result = DecompositionResult.model_validate(
            parsed_output
        )
    except ValidationError as error:
        raise ClaimDecompositionError(
            f"Pydantic validation failed: {error}"
        ) from error

    if cache_path is not None:
        cache_path.write_text(
            validated_result.model_dump_json(indent=2),
            encoding="utf-8",
        )

    return validated_result