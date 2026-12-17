# AegisOps AI

**Investigate with evidence, not guesswork.**

AegisOps is an experience-driven incident response assistant built for HackWithHyderabad 4.0. It uses Hindsight persistent memory and Groq to help infrastructure operators learn from previous successful and failed troubleshooting attempts, rather than treating every incident as a new problem.

> V7 access-controlled hackathon prototype · Synthetic telemetry · Human-reviewed recommendations · No infrastructure commands are executed.

## The problem

When recurring infrastructure failures occur, engineers often repeat investigations and unsuccessful fixes because operational knowledge is scattered across incident tickets and postmortems. AegisOps brings relevant historical evidence into the current investigation, while excluding unrelated memories and preserving the distinction between a hypothesis and a verified outcome.

## Features

- **Live telemetry simulator:** replay cache growth, database connectivity failures and a healthy control; detect predefined warning and critical thresholds.
- **AI investigation:** compare the same incident with and without historical evidence using Groq.
- **Hindsight memory:** retain operator-reviewed outcomes and recall similar symptoms, successful resolutions and failed attempts in three separate retrieval passes.
- **Relevance gate:** deduplicate candidates, exclude irrelevant evidence, and fail closed if validation fails.
- **Evidence graph:** inspect accepted and excluded statements and their outcome categories. This is a derived visualization, not Hindsight's native graph.
- **Risk intelligence:** flag repeat-failure risks and staging-to-production uncertainty from accepted evidence.
- **Learning center:** record resolved, failed or partially resolved outcomes following human review.
- **Incident history and benchmarks:** examine local investigation history and recorded synthetic benchmark comparisons.

## Architecture

```mermaid
flowchart TD
    A[Simulated telemetry or incident report] --> B[FastAPI]
    B --> C[Baseline: Groq diagnosis]
    B --> D[Hindsight: symptoms, successes, failures]
    D --> E[Deduplicate historical statements]
    E --> F[Groq relevance gate]
    F --> G[Groq evidence-informed diagnosis]
    C --> H[Side-by-side comparison]
    G --> H
    F --> I[Evidence graph and risk advisories]
    H --> J[Human review of actual or labeled synthetic outcome]
    J --> K[Hindsight retain]
    K -. Future investigations .-> D
```

The model is not fine-tuned. Adaptation happens through persistent retrieval of reviewed experience. A prior successful action is a hypothesis for the current incident, not authorization to execute it.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI, Uvicorn |
| Persistent memory | Hindsight Cloud / Python SDK |
| LLM | Groq, configurable model (default `openai/gpt-oss-120b`) |
| Testing | Python unittest, synthetic incident benchmarks |

## Run locally

Prerequisites: Python 3.11 or 3.12 recommended, Git, Hindsight and Groq API keys.

```powershell
git clone https://github.com/JayadhevGopalakrishnan/AegisOps-AI.git
cd AegisOps-AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Add your own credentials locally. Keep `.env` out of Git. Use a dedicated memory bank for testing.

```dotenv
HINDSIGHT_API_KEY=
HINDSIGHT_API_URL=https://api.hindsight.vectorize.io
HINDSIGHT_BANK_ID=aegisops-demo
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-120b
```

Obtain keys from [Hindsight Cloud](https://ui.hindsight.vectorize.io/) and [Groq Console](https://console.groq.com/keys).

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. On Linux/macOS, use `python3 -m venv .venv`, `.venv/bin/python` in place of the Windows executable, and `cp .env.example .env`.

## Reproduce the demonstration

1. Create a Hindsight memory bank once from the command center (skip if already configured).
2. In Investigate, load incident A (INC-101) and compare the baseline and memory-enabled diagnoses.
3. In Learning center, load synthetic success feedback, review the fields, confirm and retain it. The scenario describes successful cache eviction and bounded cache configuration in staging.
4. Load incident B (INC-202). Record labeled synthetic failed attempts separately: increasing the memory limit and restarting the container without resolving cache growth. Set outcome to `failed` for each.
5. Once indexing is available, load new incident C (INC-303) and compare. Inspect accepted historical outcomes, the evidence graph and risk advisories.
6. Load the unrelated billing database incident and verify that cache-related evidence is excluded.
7. In Live simulator, replay cache growth and investigate an alert. Test the healthy control as well.

Never use production secrets or private logs in the demo. Recommendations are not executed.

## Recorded benchmark evidence

These are preliminary results from synthetic cases run during development, not production statistics or an accuracy estimate.

| V4.1 test | Baseline | Memory-enabled | Retrieved statements | Unique | Accepted | Excluded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| INC-303, related cache incident | 6.34 s | 8.61 s | 60 | 14 | 11 | 3 |
| BENCH-004, unrelated PostgreSQL incident | 3.00 s | 21.23 s | 60 | 14 | 0 | 14 |

In the related case, the agent recalled the staging success from INC-101 and both failed actions from INC-202. For the unrelated case, all 14 unique candidate statements were excluded before diagnosis. Retrieval and latency vary between runs. Historical recall alone does not prove diagnostic accuracy.

In the V6 cache-growth replay, the warning occurred at simulated t+20 s and the critical threshold at t+35 s, giving 15 simulated seconds of lead time. This is a deterministic replay, not a measured prediction of real infrastructure failures.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_agent test_v4 test_security
```

Run the latest live benchmark in a second terminal while Uvicorn is running and the demo bank contains the synthetic feedback above:

```powershell
.\.venv\Scripts\python.exe benchmark_v41.py
```

The live benchmark requires credentials and consumes API credits. Review the generated `benchmark_results_v41.json` against the expected diagnostic behavior. Generated results are ignored by Git by default.

## Project layout

| File | Purpose |
| --- | --- |
| `app.py` | FastAPI endpoints and frontend serving |
| `agent.py` | Memory retrieval, filtering, diagnosis and retention |
| `index.html` | V6 dashboard and telemetry simulator |
| `requirements.txt` | Python dependencies |
| `.env.example` | Configuration template without credentials |
| `test_agent.py`, `test_v4.py` | Offline tests |
| `benchmark*.py` | Live comparison scripts |
| `V*_UPDATE.txt`, `UPDATE_README.txt` | Development upgrade notes |

## Access-controlled hosting (V7)

Use a dedicated synthetic demo memory bank. Set server environment variables `AEGISOPS_REQUIRE_AUTH=1`, `AEGISOPS_DEMO_USER=judge`, `AEGISOPS_DEMO_PASSWORD` (a unique random ASCII password of at least 24 characters) and `AEGISOPS_REQUESTS_PER_MINUTE=20`, in addition to the provider keys and bank configuration. Generate a password locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`; share it privately only with authorized demo users. Do not commit it. To test on localhost, add these variables to your private `.env` and restart Uvicorn. Your browser prompts for the demo username and password. For local benchmarks, use loopback-only mode with demo auth variables removed or empty and `AEGISOPS_REQUIRE_AUTH=0`.

For a managed HTTPS Python web service, install dependencies with `pip install -r requirements.txt` and start with `uvicorn app:app --host 0.0.0.0 --port $PORT`. Set the health check path to `/health`. Set secrets using the host's private environment settings, not Git. Hosting is not verified until deployed and tested. Use one worker for the in-process request limit. This login protects the dashboard and API, not individual identities or tenant access; it is not intended for anonymous public usage. Avoid real logs, passwords and confidential infrastructure data. A deployment's `/health` is only a liveness check, not proof of provider connectivity.

## Security and limitations

- V7 supports a single shared demo login using HTTP Basic over HTTPS, a per-process rolling request limit, and a public `/health` endpoint without sensitive data. Authentication is mandatory when `AEGISOPS_REQUIRE_AUTH=1` or `RENDER=true`. Missing or weak demo credentials fail closed. This is not multi-tenant production authentication; authorized users share the configured memory bank. Do not expose the demo without HTTPS and authentication.
- Telemetry is simulated; no infrastructure connection, automated command execution, or calibrated failure prediction is implemented.
- Historical statements and AI outputs may be incomplete or inaccurate. The relevance gate is probabilistic, and repeated evidence is not independent confirmation.
- Operator-reviewed synthetic feedback demonstrates the learning workflow; production use would require stronger provenance, access control, redaction, auditing and evaluation.
- Incident history in the dashboard is browser-local. Persistent reviewed outcomes reside in the configured Hindsight bank.

## Hackathon submission

Built for the AI Agents That Learn Using Hindsight challenge, HackWithHyderabad 4.0. Hindsight is central to the agent's value proposition. The separately required Band AI Desktop usage and team content deliverables must be completed and documented by participants; this repository does not establish their completion.

## References

- [Hindsight documentation](https://hindsight.vectorize.io/)
- [Hindsight source code](https://github.com/vectorize-io/hindsight)
- [Groq documentation](https://console.groq.com/docs/)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
