"""Model gateway, prompts, extraction, intake, explanation and translation.

The only package that may call a model. All access goes through
``llm/gateway.py``; no other module imports a provider SDK.
"""
