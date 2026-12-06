import pytest

from app.rag.chunker import chunk_text


def test_empty_text():
    assert chunk_text("") == []


def test_single_chunk():
    result = chunk_text("one two three", chunk_size=5, overlap=0)
    assert result == ["one two three"]


def test_multiple_chunks():
    result = chunk_text(
        "one two three four five six seven",
        chunk_size=3,
        overlap=0,
    )

    assert result == [
        "one two three",
        "four five six",
        "seven",
    ]


def test_overlapping_chunks():
    result = chunk_text(
        "one two three four five six",
        chunk_size=3,
        overlap=1,
    )

    assert result == [
        "one two three",
        "three four five",
        "five six",
    ]


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=0)


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=5, overlap=5)


def test_negative_overlap():
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=5, overlap=-1)
