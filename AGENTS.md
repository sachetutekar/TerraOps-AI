# Working on TerraOps
This is a PyCharm-oriented Python 3.12 project. Keep the demo offline-capable and free of metered dependencies. Use synthetic records for all portfolio examples. Keep public WSDA data in the regional atlas and regional tools, never in fund calculations. Preserve the source data mismatch as a regression case. Keep portfolio SQL in warehouse.py and regional queries in regional.py, and reuse them in the MCP interface. Never allow model output to approve or send communications. Distinguish experimental results from targets. Keep the public demo independent of Colab sessions.

Run python -m unittest discover -s tests -v after changes. Rebuild TerraOps.html with python build.py. Check the fund selector, questions, source dialogs, assignment, export and responsive layout. For changes to MCP run python tests/check_mcp.py with optional dependencies installed.

The public release uses public_app.py (Flask/Gunicorn). Do not enable model calls, external writes, or persist questions in public mode. Test browser session isolation. Preserve local terra_semantic.py as the optional Ollama-enabled launcher. Do not add unrelated features.
