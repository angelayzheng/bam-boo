import ast
from pathlib import Path

from django.test import SimpleTestCase

FEATURES = ("challenges", "play", "tone", "users")
BACKEND_ROOT = Path(__file__).resolve().parent


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


class CleanArchitectureImportTests(SimpleTestCase):
    def test_use_cases_do_not_import_django_or_adapters(self):
        violations = []
        for feature in FEATURES:
            for path in (BACKEND_ROOT / feature / "useCases").rglob("*.py"):
                for module in imported_modules(path):
                    forbidden = module == "django" or module.startswith("django.")
                    forbidden = forbidden or any(
                        module.startswith(f"{owner}.adapters") for owner in FEATURES
                    )
                    if forbidden:
                        violations.append(f"{path.relative_to(BACKEND_ROOT)}: {module}")

        self.assertEqual(violations, [])

    def test_domain_does_not_import_django_use_cases_or_adapters(self):
        violations = []
        for feature in FEATURES:
            for path in (BACKEND_ROOT / feature / "domain").rglob("*.py"):
                for module in imported_modules(path):
                    forbidden = module == "django" or module.startswith("django.")
                    forbidden = forbidden or any(
                        module.startswith(f"{owner}.useCases")
                        or module.startswith(f"{owner}.adapters")
                        for owner in FEATURES
                    )
                    if forbidden:
                        violations.append(f"{path.relative_to(BACKEND_ROOT)}: {module}")

        self.assertEqual(violations, [])
