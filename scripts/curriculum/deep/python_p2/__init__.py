"""Deep Master CS Professor & Principal Engineer curriculum for Python Chapters 11-20."""
from typing import Any

PHASE_TITLES = {
    2: "Phase 2 · Functions, OOP & Stdlib",
    3: "Phase 3 · Typing, Generators & Async",
    4: "Phase 4 · Internals, Metaprogramming & GenAI",
}


def build_lesson(
    *,
    id: str,
    module: int,
    phase: int,
    day: int,
    title: str,
    summary: str,
    body_md: str,
    builtins: list[tuple[str, str]],
    starter: str,
    drill: tuple[str, str, str],
    questions: list[tuple],
) -> dict[str, Any]:
    """Construct a contract-compliant Phantom Forge lesson dictionary."""
    prompt, broken, expected = drill
    starter_clean = starter.strip()
    broken_clean = broken.strip()
    expected_clean = expected.strip()

    full_body = (
        body_md.strip()
        .replace("__STARTER_CODE__", starter_clean)
        .replace("__DRILL_PROMPT__", prompt)
        .replace("__DRILL_BROKEN__", broken_clean)
        .replace("__DRILL_EXPECTED__", expected_clean)
    )

    builtin_objs = [
        {
            "name": sig.split("(")[0].split("[")[0],
            "signature": sig,
            "summary": desc,
        }
        for sig, desc in builtins
    ]

    quiz = []
    for idx, q in enumerate(questions, 1):
        kind, question, options, answer, explanation, *rest = q
        item: dict[str, Any] = {
            "id": f"{id}-q{idx}",
            "kind": kind,
            "question": question,
            "options": list(options),
            "answer": answer,
            "explanation": explanation,
        }
        if rest:
            item["code"] = rest[0]
        quiz.append(item)

    return {
        "id": id,
        "order": module,
        "module": module,
        "language": "python",
        "phase": phase,
        "phase_title": PHASE_TITLES[phase],
        "day": day,
        "sprint_minutes": 30,
        "title": title,
        "summary": summary,
        "body_md": full_body,
        "builtins": builtin_objs,
        "starter": starter_clean + "\n",
        "quiz": quiz,
        "syntax_drill": {
            "prompt": prompt,
            "broken_code": broken_clean + "\n",
            "expected_stdout": expected_clean + "\n",
        },
    }


def lessons() -> list[dict[str, Any]]:
    from .ch11_12 import ch11, ch12
    from .ch13_14 import ch13, ch14
    from .ch15_16 import ch15, ch16
    from .ch17_18 import ch17, ch18
    from .ch19_20 import ch19, ch20

    return [
        ch11(), ch12(),
        ch13(), ch14(),
        ch15(), ch16(),
        ch17(), ch18(),
        ch19(), ch20(),
    ]
