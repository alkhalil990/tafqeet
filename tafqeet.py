"""
tafqeet - تفقيط: تحويل الأرقام والمبالغ المالية إلى كلمات عربية.

أمثلة:
    >>> number_to_words(1250)
    'ألف ومئتان وخمسون'
    >>> tafqeet(1250.5, "SAR")
    'ألف ومئتان وخمسون ريالاً وخمسون هللةً'
    >>> tafqeet(12.345, "OMR", only=True)
    'فقط اثنا عشر ريالاً وثلاثمئة وخمس وأربعون بيسةً لا غير'
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

__all__ = ["number_to_words", "tafqeet", "Currency", "CURRENCIES"]
__version__ = "0.1.0"

# الجنس هنا هو جنس "المعدود": "m" مذكر (ريال، درهم)، "f" مؤنث (هللة، بيسة).
# القاعدة المطبقة: الأعداد من 3 إلى 10 تخالف المعدود في الجنس.
ONES = {
    "m": ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة"],
    "f": ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثماني", "تسع"],
}
TEENS = {
    "m": ["عشرة", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر",
          "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر"],
    "f": ["عشر", "إحدى عشرة", "اثنتا عشرة", "ثلاث عشرة", "أربع عشرة", "خمس عشرة",
          "ست عشرة", "سبع عشرة", "ثماني عشرة", "تسع عشرة"],
}
TENS = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
HUNDREDS = ["", "مئة", "مئتان", "ثلاثمئة", "أربعمئة", "خمسمئة", "ستمئة", "سبعمئة", "ثمانمئة", "تسعمئة"]

# (القيمة، المفرد، المثنى، الجمع 3-10، التمييز 11-99)
SCALES = [
    (10**9, ("مليار", "ملياران", "مليارات", "ملياراً")),
    (10**6, ("مليون", "مليونان", "ملايين", "مليوناً")),
    (10**3, ("ألف", "ألفان", "آلاف", "ألفاً")),
]

MAX_VALUE = 10**12 - 1


def _below_100(n: int, gender: str) -> str:
    if n < 10:
        return ONES[gender][n]
    if n < 20:
        return TEENS[gender][n - 10]
    tens, ones = divmod(n, 10)
    if ones == 0:
        return TENS[tens]
    # داخل المركّب: "إحدى وعشرون" للمؤنث بدل "واحدة وعشرون"
    ones_word = "إحدى" if (ones == 1 and gender == "f") else ONES[gender][ones]
    return f"{ones_word} و{TENS[tens]}"


def _below_1000(n: int, gender: str) -> str:
    hundreds, rest = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(HUNDREDS[hundreds])
    if rest:
        parts.append(_below_100(rest, gender))
    return " و".join(parts)


def _pick_noun(n: int, single: str, plural: str, tamyiz: str) -> str:
    r = n % 100
    if 3 <= r <= 10:
        return plural
    if 11 <= r <= 99:
        return tamyiz
    return single


def _scale_phrase(count: int, forms: tuple) -> str:
    single, dual, plural, tamyiz = forms
    if count == 1:
        return single
    if count == 2:
        return dual
    if count == 200:
        return f"مئتا {single}"
    words = _below_1000(count, "m")
    return f"{words} {_pick_noun(count, single, plural, tamyiz)}"


def number_to_words(n: int, gender: str = "m") -> str:
    """يحوّل عدداً صحيحاً إلى كلمات. gender: 'm' مذكر أو 'f' مؤنث."""
    if gender not in ("m", "f"):
        raise ValueError("gender must be 'm' or 'f'")
    n = int(n)
    if abs(n) > MAX_VALUE:
        raise ValueError("الرقم كبير جداً (الحد الأقصى أقل من تريليون)")
    if n == 0:
        return "صفر"
    prefix = ""
    if n < 0:
        prefix, n = "سالب ", -n
    parts = []
    for value, forms in SCALES:
        count, n = divmod(n, value)
        if count:
            parts.append(_scale_phrase(count, forms))
    if n:
        parts.append(_below_1000(n, gender))
    return prefix + " و".join(parts)


@dataclass(frozen=True)
class Currency:
    major: tuple          # (مفرد، مثنى، جمع، تمييز)
    minor: tuple
    major_gender: str     # جنس العملة الأساسية
    minor_gender: str     # جنس الوحدة الصغرى
    subunits: int         # 100 أو 1000


CURRENCIES = {
    "SAR": Currency(("ريال", "ريالان", "ريالات", "ريالاً"), ("هللة", "هللتان", "هللات", "هللةً"), "m", "f", 100),
    "OMR": Currency(("ريال", "ريالان", "ريالات", "ريالاً"), ("بيسة", "بيستان", "بيسات", "بيسةً"), "m", "f", 1000),
    "QAR": Currency(("ريال", "ريالان", "ريالات", "ريالاً"), ("درهم", "درهمان", "دراهم", "درهماً"), "m", "m", 100),
    "AED": Currency(("درهم", "درهمان", "دراهم", "درهماً"), ("فلس", "فلسان", "فلوس", "فلساً"), "m", "m", 100),
    "KWD": Currency(("دينار", "ديناران", "دنانير", "ديناراً"), ("فلس", "فلسان", "فلوس", "فلساً"), "m", "m", 1000),
    "BHD": Currency(("دينار", "ديناران", "دنانير", "ديناراً"), ("فلس", "فلسان", "فلوس", "فلساً"), "m", "m", 1000),
    "EGP": Currency(("جنيه", "جنيهان", "جنيهات", "جنيهاً"), ("قرش", "قرشان", "قروش", "قرشاً"), "m", "m", 100),
    "USD": Currency(("دولار", "دولاران", "دولارات", "دولاراً"), ("سنت", "سنتان", "سنتات", "سنتاً"), "m", "m", 100),
}


def _counted(n: int, forms: tuple, gender: str) -> str:
    single, dual, plural, tamyiz = forms
    if n == 1:
        return f"{single} {'واحدة' if gender == 'f' else 'واحد'}"
    if n == 2:
        return dual
    return f"{number_to_words(n, gender)} {_pick_noun(n, single, plural, tamyiz)}"


def tafqeet(amount, currency: str = "SAR", only: bool = False) -> str:
    """
    يحوّل مبلغاً مالياً إلى كلمات.

    amount:   رقم أو نص أو Decimal (يُفضَّل نص أو Decimal لتجنب أخطاء الكسور العشرية)
    currency: رمز العملة مثل SAR, OMR, AED, KWD, QAR, BHD, EGP, USD
    only:     إضافة "فقط ... لا غير" للفواتير والعقود
    """
    try:
        cur = CURRENCIES[currency.upper()]
    except KeyError:
        raise ValueError(f"عملة غير مدعومة: {currency}. المدعومة: {', '.join(CURRENCIES)}")
    try:
        value = Decimal(str(amount))
    except InvalidOperation:
        raise ValueError(f"مبلغ غير صالح: {amount!r}")

    negative = value < 0
    value = abs(value)
    digits = 3 if cur.subunits == 1000 else 2
    value = value.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)

    major = int(value)
    minor = int((value - major) * cur.subunits)

    parts = []
    if major or not minor:
        parts.append(_counted(major, cur.major, cur.major_gender) if major else f"صفر {cur.major[0]}")
    if minor:
        parts.append(_counted(minor, cur.minor, cur.minor_gender))

    text = " و".join(parts)
    if negative:
        text = f"سالب {text}"
    return f"فقط {text} لا غير" if only else text


if __name__ == "__main__":
    for amt, cur in [(1250, "SAR"), (1250.5, "SAR"), (12.345, "OMR"), (2, "AED"),
                     (1, "KWD"), (3000, "AED"), (1_000_000, "USD"), (0.5, "OMR")]:
        print(f"{amt} {cur}: {tafqeet(amt, cur, only=True)}")
