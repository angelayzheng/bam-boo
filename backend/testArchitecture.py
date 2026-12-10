import ast
from pathlib import Path

from django.test import SimpleTestCase

FEATURES = ("challenges", "play", "tone", "users")
BACKEND_ROOT = Path(__file__).resolve().parent


def imported_modules(path, source=None):
    package = path.relative_to(BACKEND_ROOT).with_suffix("").parts[:-1]
    text = path.read_text(encoding="utf-8") if source is None else source
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = max(0, len(package) - node.level + 1)
                modules = [node.module] if node.module else []
                modules.extend(alias.name for alias in node.names)
                for module in modules:
                    yield ".".join((*package[:keep], module))
            elif node.module:
                yield node.module
                for alias in node.names:
                    yield f"{node.module}.{alias.name}"


def _forbidden(module, *, domain):
    parts = module.split(".")
    if parts[0] in {"config", "django"}:
        return True
    if "adapters" in parts or "models" in parts:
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

    def test_absolute_orm_and_adapter_imports_are_forbidden(self):
        modules = list(
            imported_modules(
                BACKEND_ROOT / "users/useCases/demo/Interactor.py",
                "from users.models import UserProfile\nfrom users import adapters\n",
            )
        )

        self.assertIn("users.models", modules)
        self.assertIn("users.adapters", modules)
        self.assertTrue(_forbidden("users.models", domain=False))
        self.assertTrue(_forbidden("users.adapters", domain=False))

    def test_relative_orm_and_adapter_imports_are_forbidden(self):
        modules = list(
            imported_modules(
                BACKEND_ROOT / "users/useCases/demo/Interactor.py",
                "from ...models import UserProfile\nfrom ... import adapters\n",
            )
        )

        self.assertIn("users.models", modules)
        self.assertIn("users.adapters", modules)
        self.assertTrue(_forbidden("users.models", domain=False))
        self.assertTrue(_forbidden("users.adapters", domain=False))

    def test_domain_relative_use_cases_and_models_are_forbidden(self):
        modules = list(
            imported_modules(
                BACKEND_ROOT / "challenges/domain/demo/Thing.py",
                "from ... import useCases\nfrom ...models import Model\n",
            )
        )

        self.assertIn("challenges.useCases", modules)
        self.assertIn("challenges.models", modules)
        self.assertTrue(_forbidden("challenges.useCases", domain=True))
        self.assertTrue(_forbidden("challenges.models", domain=True))

    def test_composition_root_imports_are_forbidden(self):
        modules = list(
            imported_modules(
                BACKEND_ROOT / "users/useCases/demo/Interactor.py",
                "from config import container\n",
            )
        )

        self.assertIn("config", modules)
        self.assertIn("config.container", modules)
        self.assertTrue(_forbidden("config.container", domain=False))
        self.assertTrue(_forbidden("config.container", domain=True))
