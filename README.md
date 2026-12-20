# J.A.R.V.I.S. Engineering Agent System — v0.2 Alpha

## Start offline
Python 3.10+. No external dependencies in mock mode.

```sh
python -m unittest -v
python app.py
```
Open http://127.0.0.1:8765. Example task: «Створи план розробки калькулятора на Python». The web dashboard is MOCK ONLY: template outputs, no network requests to models, no GitHub access. Mock tasks run concurrently within each stage. Subsequent stages receive previous outputs. The JARVIS coordinator is deterministic Python logic, not an LLM. Seven roles are advisory; no code execution, shell, GitHub or browsing tools are enabled.

CLI offline: `python cli.py "Test a Python calculator"`.

## Live API (optional; requires owner approval)
Create a virtual environment: `python -m venv .venv`. Activate it (PowerShell: `.\.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`). Install the official SDK: `python -m pip install openai`. Set OPENAI_API_KEY privately in your environment; do not paste the key into chat, the dashboard, Git or shell history. Choose a supported model from your API account. API billing is separate from ChatGPT subscription.

```sh
python cli.py "Design a toy calculator" --live --accept-api-cost --model YOUR_MODEL
```

Live CLI sends the task and truncated prior role outputs to OpenAI, with store=False (not a guarantee of zero retention), no tools, no retries, 45-second client timeout, sequential calls, up to seven calls and 600 output tokens per call by default. `--max-output-tokens` changes the per-call cap within 16–2000. Input tokens also cost money. This is not a hard monetary cap; use provider-side budget/usage controls as appropriate and check actual usage. Failed calls may still incur costs. No API credentials were used during development; SDK integration is verified with a fake client only. Actual model access, package version and billing must be checked on the owner's system. Do not send confidential/service-related material or secrets. No real code execution or repository mutation.

## Local security and limitations
Web server listens only on loopback port 8765. Host/origin and JSON content-type checks; no authentication, TLS, durable storage, or production hardening. Do not expose it on a network. A local program can still access the server. Up to 100 jobs in memory, one active; restart to clear. The dashboard is polled; fast jobs may finish between polls. Web UI has no live provider switch. CLI prints outputs to stdout; avoid redirecting sensitive data into shared files. `.gitignore` excludes common local secret and environment files; this is not a secret scanner.

## Tomorrow's acceptance checklist
1. Extract archive; verify Python version, run unit and HTTP tests.
2. Start local server and inspect dashboard in browser, issue benign mock task, check 16 events and all seven role results; try invalid input and repeated jobs.
3. Decide model/provider, API budget, account permissions; enable live CLI only after explicit approval. Start with a harmless task and low token cap; check usage and output quality.
4. Decide repository name and visibility. Initialize Git locally after inspecting files; only publish with owner approval. Future GitHub connector starts read-only; external writes and command execution require separate approval and sandboxing.

## References checked 2026-12-06
- https://openai.github.io/openai-agents-python/quickstart/
- https://openai.github.io/openai-agents-python/ref/run/
- https://developers.openai.com/api/reference/python/resources/responses/methods/create
- https://developers.openai.com/api/docs/libraries?language=python

Design choice: deterministic staged Python orchestration with a provider interface; evaluate Agents SDK later when real tool use/handoffs are required. Not yet a production autonomous agent platform.
