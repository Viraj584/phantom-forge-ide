"""Deep Master CS Professor & Principal Engineer curriculum: Python Chapters 1-10."""


def build_chapter(
    *,
    number: int,
    slug: str,
    title: str,
    summary: str,
    body_md: str,
    builtins: list[dict],
    starter: str,
    drill_prompt: str,
    drill_broken: str,
    drill_expected: str,
    questions: list[dict],
) -> dict:
    """Build a verified Phantom Forge Python chapter dictionary matching curriculum_contract.json."""
    key = f"py-{number:02}-{slug}"
    phase = 0 if number <= 4 else 1
    phase_title = (
        "Phase 0 · Complete Syntax Bootcamp"
        if phase == 0
        else "Phase 1 · Data Model & Core Built-ins"
    )
    day = 1 if number <= 7 else 2

    quiz = []
    for idx, q in enumerate(questions, 1):
        item = {
            "id": f"{key}-q{idx}",
            "kind": q["kind"],
            "question": q["question"],
            "options": list(q["options"]),
            "answer": q["answer"],
            "explanation": q["explanation"],
        }
        if "code" in q and q["code"]:
            item["code"] = q["code"]
        quiz.append(item)

    return {
        "id": key,
        "order": number,
        "module": number,
        "language": "python",
        "phase": phase,
        "phase_title": phase_title,
        "day": day,
        "sprint_minutes": 30,
        "title": title,
        "summary": summary,
        "body_md": body_md.strip(),
        "builtins": builtins,
        "starter": starter.strip() + "\n",
        "syntax_drill": {
            "prompt": drill_prompt.strip(),
            "broken_code": drill_broken.strip() + "\n",
            "expected_stdout": drill_expected.strip() + "\n",
        },
        "quiz": quiz,
    }


def lessons() -> list[dict]:
    """Return all 10 deep Python Phase 0 + Phase 1 chapters in curriculum order."""
    from .ch01_02 import lessons as l01_02
    from .ch03_04 import lessons as l03_04
    from .ch05_06 import lessons as l05_06
    from .ch07_08 import lessons as l07_08
    from .ch09_10 import lessons as l09_10

    return l01_02() + l03_04() + l05_06() + l07_08() + l09_10()
