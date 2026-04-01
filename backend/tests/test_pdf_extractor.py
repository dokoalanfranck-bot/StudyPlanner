"""Tests for the PDF extractor service."""
from app.services.pdf_extractor import parse_time, detect_day


def test_parse_time():
    assert parse_time("08h00") == "08:00"
    assert parse_time("8H30") == "08:30"
    assert parse_time("14:00") == "14:00"
    assert parse_time("9.15") == "09:15"
    assert parse_time("no time here") is None


def test_detect_day():
    assert detect_day("Lundi") == 0
    assert detect_day("MARDI matin") == 1
    assert detect_day("Wednesday") == 2
    assert detect_day("random text") is None
