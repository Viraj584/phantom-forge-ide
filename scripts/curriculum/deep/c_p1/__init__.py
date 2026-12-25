"""Deep C17 Phase 0 & Phase 1 curriculum (Chapters 1–10)."""

from . import ch01_02, ch03_04, ch05_06, ch07_08, ch09_10


def lessons():
    return (
        ch01_02.lessons()
        + ch03_04.lessons()
        + ch05_06.lessons()
        + ch07_08.lessons()
        + ch09_10.lessons()
    )
