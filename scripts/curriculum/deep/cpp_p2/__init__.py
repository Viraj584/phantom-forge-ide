"""Deep C++20 Part 2 curriculum (Chapters 11-20: OOP/vtables through LRU Capstone)."""


def make_lesson(
    *,
    num: int,
    slug: str,
    phase: int,
    phase_title: str,
    day: int,
    title: str,
    summary: str,
    body_md: str,
    builtins: list[dict],
    starter: str,
    syntax_drill: dict,
    quiz: list[dict],
) -> dict:
    """Build a contract-compliant C++20 lesson dictionary for modules 11..20."""
    return {
        "id": f"cpp-{num:02d}-{slug}",
        "order": 60 + num,
        "language": "cpp",
        "module": num,
        "phase": phase,
        "phase_title": phase_title,
        "day": day,
        "sprint_minutes": 45,
        "title": title,
        "summary": summary,
        "body_md": body_md.strip() + "\n",
        "builtins": builtins,
        "starter": starter.strip() + "\n",
        "syntax_drill": syntax_drill,
        "quiz": quiz,
    }


def lessons() -> list[dict]:
    """Return C++20 Chapters 11-20 in strict curriculum order."""
    from . import ch11_12, ch13_14, ch15_16, ch17_18, ch19_20

    return [
        *ch11_12.lessons(),
        *ch13_14.lessons(),
        *ch15_16.lessons(),
        *ch17_18.lessons(),
        *ch19_20.lessons(),
    ]
