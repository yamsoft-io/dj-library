import json
from pathlib import Path

from dj_library.adapters.inbound.http.app import create_app
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings


def main() -> None:
    output = Path("openapi/dj-library-api-v1.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    container = build_container(
        Settings(database_url="sqlite:///:memory:", auto_create_schema=True)
    )
    output.write_text(
        json.dumps(create_app(container).openapi(), indent=2) + "\n",
        encoding="utf-8",
    )
    print(output)


if __name__ == "__main__":
    main()
