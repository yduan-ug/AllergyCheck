"""Checks, rules, result states and wording validation.

Nothing in this package may call a model or import from ``llm``. The verdict
path is plain Python and SQL so that it can be tested without a network.
``tests/test_import_boundaries.py`` enforces this.
"""
