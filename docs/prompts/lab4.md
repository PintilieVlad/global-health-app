# Prompts – Lab 4

This file lists, in order, every prompt I sent to an AI assistant for Lab 4. The assistant
was Claude in the Claude desktop app, and it worked agentically:

- It read the lab handout and the reference repository linked in its annex.
- It wrote the code in its own workspace and tested it there, against a PostgreSQL
  database loaded from a copy of my raw data files.
- It prepared the commits and a helper script, which is not committed. I ran the script in
  the VS Code terminal on my Mac.

I did not write any Lab 4 code without the assistant. As the handout asks, every commit
contains the prompts that produced it, so this file grows with the commits.

## Prompt 1 – Lab 4 from the handout

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-01
- Prompt: `a venit lab 4` ("lab 4 has arrived"), with the handout attached
  (`Lab_4___CSP_in_Global_Health_Client_side_rendering_REST_API.pdf`)
- Result: the code of the commits below, adapted to my project: my indicators, and my
  years, 2000–2024.
  - **"Lab 4: REST API for the lookup lists (backend)".** The package
    `app/controllers/api/`: `__init__.py` with `API_DOCS_URL`, `schemas.py` with the first
    DTOs, and `reference_data_api.py`. `ObservationService` gained `list_countries(region)`,
    `list_indicators()` and `list_regions()`, and `ObservationRepository.list_countries`
    can filter by region. `app/main.py` publishes the OpenAPI description under `/api`,
    and the HTML routers are left out of it. Tests: `tests/test_reference_data_api.py`, and
    one new test each for the repository and the service.
- Your changes: none, the code is used as generated.
