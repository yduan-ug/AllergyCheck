"""Enforces the import rules in CLAUDE.md.

- ``core`` and ``mcp_server`` never import ``llm`` or a model SDK.
- A provider SDK is imported nowhere except inside ``llm``.

First-party imports are restricted by an allow-list per package, so a
forbidden dependency cannot arrive indirectly through another package.
"""

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

FIRST_PARTY = frozenset({"core", "llm", "ingest", "app", "mcp_server", "evals"})

# Package -> first-party packages it may import.
ALLOWED_FIRST_PARTY: dict[str, frozenset[str]] = {
    "core": frozenset({"core"}),
    "mcp_server": frozenset({"core", "mcp_server"}),
    "llm": frozenset({"core", "llm"}),
    "ingest": frozenset({"core", "llm", "ingest"}),
    "evals": frozenset({"core", "llm", "evals"}),
    "app": frozenset({"core", "llm", "app"}),
}

# Top-level module names of model provider SDKs and model frameworks.
# "google" is broad on purpose: it also blocks non-model Google libraries
# outside llm/. Narrow it here, with a reason, if one is ever needed.
MODEL_SDKS = frozenset(
    {
        "anthropic",
        "openai",
        "google",
        "vertexai",
        "mistralai",
        "cohere",
        "groq",
        "together",
        "ollama",
        "litellm",
        "langchain",
        "langchain_core",
        "langchain_community",
        "langgraph",
        "llama_index",
        "transformers",
        "huggingface_hub",
    }
)


def imported_top_level_modules(source: str) -> set[str]:
    """Return the top-level names of every absolute import in ``source``."""
    modules: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def package_imports(package: str) -> dict[Path, set[str]]:
    files = sorted((REPO_ROOT / package).rglob("*.py"))
    return {path: imported_top_level_modules(path.read_text(encoding="utf-8")) for path in files}


def test_every_package_has_a_rule() -> None:
    assert set(ALLOWED_FIRST_PARTY) == FIRST_PARTY
    for package in FIRST_PARTY:
        assert (REPO_ROOT / package / "__init__.py").is_file(), f"{package}/ is missing"


@pytest.mark.parametrize("package", sorted(FIRST_PARTY))
def test_first_party_imports_stay_inside_the_allow_list(package: str) -> None:
    allowed = ALLOWED_FIRST_PARTY[package]
    for path, modules in package_imports(package).items():
        forbidden = (modules & FIRST_PARTY) - allowed
        assert not forbidden, f"{path.relative_to(REPO_ROOT)} imports {sorted(forbidden)}"


@pytest.mark.parametrize("package", sorted(FIRST_PARTY - {"llm"}))
def test_model_sdks_are_imported_only_in_llm(package: str) -> None:
    for path, modules in package_imports(package).items():
        forbidden = modules & MODEL_SDKS
        assert not forbidden, f"{path.relative_to(REPO_ROOT)} imports {sorted(forbidden)}"


def test_core_never_imports_llm() -> None:
    """Hard rule 1, stated on its own so a failure names the rule."""
    for path, modules in package_imports("core").items():
        assert "llm" not in modules, f"{path.relative_to(REPO_ROOT)} imports llm"


def test_the_scanner_sees_each_import_form() -> None:
    source = "import llm.gateway\nfrom llm import gateway\nfrom openai.types import X\nimport os\n"
    assert imported_top_level_modules(source) == {"llm", "openai", "os"}
