from pathlib import Path


def test_domain_and_application_do_not_depend_on_framework_adapters():
    roots = [Path("src/dj_library/domain"), Path("src/dj_library/application")]
    forbidden = ("fastapi", "sqlalchemy", "dj_library.adapters")
    violations = []
    for root in roots:
        for path in root.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                if token in text:
                    violations.append(f"{path}: {token}")
    assert violations == []
