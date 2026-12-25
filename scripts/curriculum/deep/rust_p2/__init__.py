"""Deep Rust Part 2 curriculum package (Chapters 11-20)."""
from . import ch11_12, ch13_14, ch15_16, ch17_18, ch19_20


def lessons():
    return (
        ch11_12.lessons()
        + ch13_14.lessons()
        + ch15_16.lessons()
        + ch17_18.lessons()
        + ch19_20.lessons()
    )
