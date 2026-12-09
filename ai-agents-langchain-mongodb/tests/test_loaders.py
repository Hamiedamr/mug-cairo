"""Tests for the dataset loader."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mug_cairo_agent.data.loaders import load_documents
from tests.conftest import OfflineSettings


def test_bundled_sample_movies_json_loads_cleanly() -> None:
    settings = OfflineSettings()
    documents = load_documents(settings.resolve_dataset_path())
    assert len(documents) >= 10
    assert documents[0].id == "mov-001"
    assert documents[0].metadata["record_id"] == "mov-001"
    assert documents[0].metadata["title"] == "Interstellar"
    assert "Interstellar" in documents[0].page_content


def test_jsonl_loader_with_custom_field_mapping(tmp_path: Path) -> None:
    jsonl_file = tmp_path / "catalog.jsonl"
    rows = [
        {"sku": "A1", "name": "Atlas Guide", "summary": "Vector search guide", "level": "intro"},
        {"sku": "A2", "name": "Memory Patterns", "summary": "Saver and Store", "level": "adv"},
    ]
    jsonl_file.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    documents = load_documents(
        jsonl_file, id_field="sku", title_field="name", content_field="summary"
    )

    assert len(documents) == 2
    assert documents[0].id == "A1"
    assert documents[0].page_content == "Atlas Guide\n\nVector search guide"
    assert documents[0].metadata == {"level": "intro", "record_id": "A1", "title": "Atlas Guide"}


def test_csv_loader_handles_utf8_bom_and_custom_fields(tmp_path: Path) -> None:
    csv_file = tmp_path / "articles.csv"
    csv_file.write_text(
        "code,heading,body,author\n"
        "DOC-1,LangChain Agents,Tool calling with create_agent,MUG Cairo\n"
        "DOC-2,MongoDB Memory,Checkpoints and long-term store,MUG Cairo\n",
        encoding="utf-8-sig",
    )

    documents = load_documents(
        csv_file, id_field="code", title_field="heading", content_field="body"
    )
    assert len(documents) == 2
    assert documents[1].id == "DOC-2"
    assert documents[1].metadata["author"] == "MUG Cairo"


def test_loader_rejects_unsupported_extension_and_missing_content(tmp_path: Path) -> None:
    unsupported = tmp_path / "notes.xml"
    unsupported.write_text("<root/>", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported dataset extension"):
        load_documents(unsupported)

    empty = tmp_path / "empty.json"
    empty.write_text('[{"id": "1", "title": "t"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="missing required content"):
        load_documents(empty)

    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path / "missing.json")
