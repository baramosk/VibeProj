"""열거형과 라벨 상수 (data-spec 2장)."""

from enum import Enum


class Category(str, Enum):
    korean = "korean"
    chinese = "chinese"
    japanese = "japanese"
    western = "western"
    snack = "snack"
    asian = "asian"


class Tag(str, Enum):
    rice = "rice"
    noodle = "noodle"
    soup = "soup"
    meat = "meat"
    seafood = "seafood"
    vegetable = "vegetable"
    fried = "fried"
    light = "light"
    hearty = "hearty"
    quick = "quick"


class ErrorCode(str, Enum):
    ROUTE_NOT_FOUND = "ROUTE_NOT_FOUND"
    FOOD_NOT_FOUND = "FOOD_NOT_FOUND"
    HISTORY_NOT_FOUND = "HISTORY_NOT_FOUND"
    NO_MATCHING_FOOD = "NO_MATCHING_FOOD"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# (값, 라벨, 이모지) - 정렬 순서대로
CATEGORY_LABELS: list[tuple[Category, str, str]] = [
    (Category.korean, "한식", "🍚"),
    (Category.chinese, "중식", "🥟"),
    (Category.japanese, "일식", "🍣"),
    (Category.western, "양식", "🍝"),
    (Category.snack, "분식", "🍢"),
    (Category.asian, "아시안", "🍜"),
]

SPICY_LABELS: list[tuple[int, str]] = [
    (0, "안 매워요"),
    (1, "살짝 매콤"),
    (2, "매콤"),
    (3, "아주 매워요"),
]

TAG_LABELS: list[tuple[Tag, str]] = [
    (Tag.rice, "밥"),
    (Tag.noodle, "면"),
    (Tag.soup, "국물"),
    (Tag.meat, "고기"),
    (Tag.seafood, "해산물"),
    (Tag.vegetable, "채소"),
    (Tag.fried, "튀김"),
    (Tag.light, "가볍게"),
    (Tag.hearty, "든든하게"),
    (Tag.quick, "빨리 먹기"),
]

BUDGET_PRESETS: list[int] = [8000, 10000, 15000, 20000]
PARTY_SIZE_MIN = 1
PARTY_SIZE_MAX = 10
PARTY_SIZE_DEFAULT = 1
RECENT_DAY_OPTIONS: list[int] = [1, 3, 7]
RECENT_DEFAULT_DAYS = 3
DEFAULT_MAX_SPICY_LEVEL = 3
