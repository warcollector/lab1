"""Зіставлення запитів і відповідей з OpenAPI (docs/openapi-lab02.yaml): код статусу задокументований, тіло відповідає схемі."""
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

SPEC_PATH = Path(__file__).resolve().parent.parent / "docs" / "openapi-lab02.yaml"


class Contract:
    def __init__(self, path: Path = SPEC_PATH):
        self.spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.paths = [(re.compile("^" + re.sub(r"\{[^}]+\}", "[^/]+", p) + "$"), p, item)
                      for p, item in self.spec["paths"].items()]

    def _operation(self, method: str, path: str):
        for rx, template, item in self.paths:
            if rx.match(path):
                return template, item.get(method.lower())
        return None, None

    def _resolve(self, node):
        while isinstance(node, dict) and "$ref" in node and node["$ref"].startswith("#/components/responses/"):
            node = self.spec["components"]["responses"][node["$ref"].rsplit("/", 1)[1]]
        return node

    def check(self, method: str, path: str, status: int, body, content_type: str = "") -> list[str]:
        """Порожній список = відповідь узгоджена з контрактом."""
        template, op = self._operation(method, path)
        if op is None:
            return [f"операції {method} {path} немає в OpenAPI"]
        resp = op["responses"].get(str(status))
        if resp is None:
            return [f"{method} {template}: статус {status} не задокументований (є: {', '.join(op['responses'])})"]
        resp = self._resolve(resp)
        content = resp.get("content", {})
        if not content:
            return [] if body in ("", None) else [f"{method} {template} {status}: тіла не очікується"]
        media = content.get(content_type.split(";")[0].strip())
        if media is None:
            return [f"{method} {template} {status}: тип {content_type!r} не описаний ({', '.join(content)})"]
        schema = {**media["schema"], "components": self.spec["components"]}
        return [f"{method} {template} {status}: {'/'.join(map(str, e.path)) or '(корінь)'}: {e.message}"
                for e in Draft202012Validator(schema).iter_errors(body)]
