from app.application.section_validator import collect_numbers, validate_section


def test_allows_numbers_from_facts_with_commas():
    allowed = collect_numbers({'area': {'median_income': 98000}})
    assert validate_section('Median income is $98,000.', allowed) == []


def test_flags_invented_numbers():
    allowed = collect_numbers({'area': {'median_income': 98000}})
    assert validate_section('Income is 120000.', allowed) == ['120000']


def test_allows_small_list_numbers():
    assert validate_section('1. Pasta 2. Pizza 3. Tiramisu', set()) == []


def test_floats_and_dates():
    allowed = collect_numbers({'score': 0.8, 'as_of': '2026-12-01'})
    assert validate_section('Foot traffic 0.8 as of 2026-12-01.', allowed) == []
