from __future__ import annotations

import re
from typing import Any

import spacy


class SegmentationError(ValueError):
    """Raised when sentence segmentation cannot be completed."""


_NLP = spacy.blank("en")

if "sentencizer" not in _NLP.pipe_names:
    _NLP.add_pipe("sentencizer")


_LIST_ITEM_PATTERN = re.compile(
    r"""
    ^\s*
    (?:
        [-*•]
        |
        \d+[\.\)]
        |
        [A-Za-z][\.\)]
    )
    \s+
    (?P<content>.+?)
    \s*$
    """,
    flags=re.VERBOSE,
)


def _normalise_line_endings(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _extract_list_item(line: str) -> str | None:
    match = _LIST_ITEM_PATTERN.match(line)

    if not match:
        return None

    content = match.group("content").strip()
    return content if content else None


def _segment_prose(text: str) -> list[str]:
    cleaned = text.strip()

    if not cleaned:
        return []

    doc = _NLP(cleaned)

    return [
        sentence.text.strip()
        for sentence in doc.sents
        if sentence.text.strip()
    ]


def segment_response(
    response_text: str,
) -> list[dict[str, Any]]:
    """
    Split a complete response into ordered source units.

    This function does not perform claim decomposition.
    """
    if not isinstance(response_text, str):
        raise TypeError("response_text must be a string.")

    text = _normalise_line_endings(response_text)

    if not text.strip():
        raise SegmentationError(
            "EMPTY_RESPONSE: response_text is empty or whitespace-only."
        )

    segments: list[str] = []
    prose_buffer: list[str] = []

    def flush_prose_buffer() -> None:
        if not prose_buffer:
            return

        prose_text = " ".join(
            line.strip()
            for line in prose_buffer
            if line.strip()
        ).strip()

        prose_buffer.clear()

        if prose_text:
            segments.extend(_segment_prose(prose_text))

    for raw_line in text.split("\n"):
        stripped_line = raw_line.strip()

        if not stripped_line:
            flush_prose_buffer()
            continue

        list_item = _extract_list_item(stripped_line)

        if list_item is not None:
            flush_prose_buffer()
            segments.append(list_item)
        else:
            prose_buffer.append(stripped_line)

    flush_prose_buffer()

    segments = [
        segment
        for segment in segments
        if segment.strip()
    ]

    if not segments:
        raise SegmentationError(
            "SEGMENTATION_FAILED: no source units were produced."
        )

    return [
        {
            "source_sentence_id": index,
            "source_text": segment,
        }
        for index, segment in enumerate(segments)
    ]
