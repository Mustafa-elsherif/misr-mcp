"""Find a governorate from what a person or an agent types, in Arabic or English."""

from __future__ import annotations

import re
import unicodedata

# Common English spellings and Arabic forms beyond Natural Earth's own names.
ALIASES = {
    "EG-C": ["cairo", "el qahira", "القاهره"], "EG-GZ": ["giza", "gizah", "el giza"],
    "EG-ALX": ["alexandria", "alex", "eskendereya", "اسكندريه"], "EG-KB": ["qalyubia", "kalyubia", "qaliubiya"],
    "EG-SHR": ["sharqia", "sharkia", "el sharqia"], "EG-DK": ["dakahlia", "dakahleya", "mansoura"],
    "EG-BH": ["beheira", "buhaira", "damanhour"], "EG-GH": ["gharbia", "gharbeya", "tanta"],
    "EG-MNF": ["menofia", "monufia", "menoufia", "shebin el kom"], "EG-KFS": ["kafr el sheikh", "kafr elsheikh"],
    "EG-DT": ["damietta", "domyat"], "EG-PTS": ["port said", "bur said"], "EG-IS": ["ismailia", "ismailiya"],
    "EG-SUZ": ["suez", "el suweis"], "EG-FYM": ["fayoum", "faiyum", "fayum"], "EG-BNS": ["beni suef", "bani suef"],
    "EG-MN": ["minya", "menia", "el minia"], "EG-AST": ["assiut", "asyut", "asiut", "assuit"], "EG-SHG": ["sohag", "suhag"],
    "EG-KN": ["qena", "kena"], "EG-LX": ["luxor", "el uqsur", "الاقصر"], "EG-ASN": ["aswan", "اسوان"],
    "EG-BA": ["red sea", "hurghada"], "EG-WAD": ["new valley", "el wadi el gedid", "kharga"],
    "EG-MT": ["matrouh", "marsa matruh", "matruh"], "EG-SIN": ["north sinai", "arish"],
    "EG-JS": ["south sinai", "sharm el sheikh", "el tor"],
}  # fmt: skip


def fold(text: str) -> str:
    """Lower case, no diacritics or tatweel, one alef, ta marbuta as ha, no 'governorate'."""
    s = unicodedata.normalize("NFKD", str(text)).lower()
    s = "".join(ch for ch in s if not unicodedata.combining(ch) and ch != "\u0640")
    s = re.sub("[إأآٱ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"\b(محافظه|governorate|gov|province)\b", " ", s)
    s = re.sub(r"[`'’ʼ\-_.]", "", s)
    s = re.sub(r"^(ال|al |el |as |ash |ad |an |at |ar )", "", s.strip())
    return re.sub(r"\s+", " ", s).strip()


def keys(row: dict) -> list[str]:
    out = [row["name"], row["name_ar"], row["iso"], *ALIASES.get(row["iso"], [])]
    return sorted({fold(k) for k in out})


def _distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def find(query: str, rows: list[dict]) -> tuple[dict | None, list[dict]]:
    """The matching governorate, or None and the closest few to suggest."""
    q = fold(query)[:80]
    if not q:
        return None, []
    scored = []
    for r in rows:
        ks = keys(r)
        if q in ks:
            return r, []
        d = min(_distance(q, k) for k in ks)
        scored.append((d, r["name"], r))
    scored.sort(key=lambda x: (x[0], x[1]))
    best = scored[0]
    if best[0] <= max(1, len(q) // 5) and (len(scored) < 2 or scored[1][0] > best[0]):
        return best[2], []
    return None, [r for _, _, r in scored[:3]]
