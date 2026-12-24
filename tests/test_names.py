import json
from importlib import resources

import pytest

from misr.names import find, fold

ROWS = json.loads(resources.files("misr").joinpath("data/governorates.json").read_text())


@pytest.mark.parametrize(("query", "iso"), [
    ("Aswan", "EG-ASN"), ("أسوان", "EG-ASN"), ("اسوان", "EG-ASN"), ("محافظة الإسكندرية", "EG-ALX"),
    ("alexandria", "EG-ALX"), ("Asiut", "EG-AST"), ("Assuit", "EG-AST"), ("EG-C", "EG-C"), ("cairo", "EG-C"),
    ("القاهرة", "EG-C"), ("Kafr El-Sheikh", "EG-KFS"), ("sharm el sheikh", "EG-JS"), ("Luxur", "EG-LX"),
    ("بورسعيد", "EG-PTS"), ("البحر الاحمر", "EG-BA"), ("new valley", "EG-WAD"), ("Minia", "EG-MN"),
    ("الدقهليه", "EG-DK"), ("Giza governorate", "EG-GZ"),
])  # fmt: skip
def test_people_spell_governorates_many_ways(query, iso):
    row, _ = find(query, ROWS)
    assert row is not None and row["iso"] == iso


def test_unknown_names_get_suggestions_not_a_guess():
    row, suggestions = find("Atlantis", ROWS)
    assert row is None and len(suggestions) == 3
    assert find("", ROWS) == (None, [])


def test_fold_normalises_arabic_letter_forms():
    assert fold("الإسكندريّة") == fold("الاسكندريه")
    assert fold("محافظة  المنيــا") == fold("المنيا")
