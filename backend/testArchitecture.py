import ast
from pathlib import Path

from django.test import SimpleTestCase

FEATURES = ("challenges", "play", "tone", "users")
BACKEND_ROOT = Path(__file__).resolve().parent


def imported_modules(path):
    package = path.relative_to(BACKEND_ROOT).with_suffix("").parts[:-1]
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = max(0, len(package) - node.level + 1)
                base = package[:keep]
                if node.module:
                    yield ".".join((*base, node.module))
                else:
                    for alias in node.names:
                        yield ".".join((*base, alias.name))
            elif node.module:
                yield node.module


def _forbidden(module, *, domain):
    parts = module.split(".")
    if parts[0] == "django":
        return True
    if "adapters" in parts:
        return True
    return domain and "useCases" in parts


class CleanArchitectureImportTests(SimpleTestCase):
    def test_use_cases_do_not_import_django_or_adapters(self):
        violations = []
        for feature in FEATURES:
            for path in (BACKEND_ROOT / feature / "useCases").rglob("*.py"):
                for module in imported_modules(path):
                    if _forbidden(module, domain=False):
                        violations.append(f"{path.relative_to(BACKEND_ROOT)}: {module}")

        self.assertEqual(violations, [])

    def test_domain_does_not_import_django_use_cases_or_adapters(self):
        violations = []
        for feature in FEATURES:
            for path in (BACKEND_ROOT / feature / "domain").rglob("*.py"):
                for module in imported_modules(path):
                    if _forbidden(module, domain=True):
                        violations.append(f"{path.relative_to(BACKEND_ROOT)}: {module}")

        self.assertEqual(violations, [])
