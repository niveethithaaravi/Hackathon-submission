# 🚨 Hero Mode Activated — AI Emergency Operating System

A multi-agent AI Emergency Operating System built on the
[neuro-san](https://github.com/cognizant-ai-lab/neuro-san) /
[neuro-san-studio](https://github.com/cognizant-ai-lab/neuro-san-studio)
framework. Describe an emergency in plain language and it triages the
situation, dispatches the right specialist agents, activates a Community Hero
Network for cardiac/trauma cases, searches for real nearby emergency
services, and logs the incident with a unique ID — all in one response.

See `architecture.md` for the full system design and `summary.md` for a
project overview.

## How this project is structured

This repo is a **registry project** for neuro-san — it does not contain the
neuro-san server/runtime itself, only:

```
config/                    LLM provider + plugin configuration
coded_tools/hero_mode/      custom Python tool: IncidentLogger
registries/                the agent network definition (hero_mode_activated.hocon) + manifest
logging.hocon               logging configuration
requirements.txt
```

The neuro-san server is pointed at this repo's `registries/manifest.hocon`
via the `AGENT_MANIFEST_FILE` environment variable, and at this repo's
`coded_tools/` folder via your working directory / `PYTHONPATH`, so it can
find both the agent network definition and the custom `IncidentLogger` tool.

## Prerequisites

- Python 3.10+
- An API key for at least one LLM provider: **OpenAI** (used by default),
  Anthropic, or Mistral

## Setup

1. **Clone or copy this repo**, then create and activate a virtual
   environment inside it:

   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   export PYTHONPATH=`pwd`         # Windows: set PYTHONPATH=%cd%
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your API key(s).** Copy the example env file and fill in your
   real key(s):

   ```bash
   cp .env.example .env
   ```

   Then edit `.env` and set at least one of:

   ```
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-ant-...
   MISTRAL_API_KEY=...
   ```

   `.env` is already git-ignored — never commit real API keys.

   > `config/llm_config.hocon` in this repo configures Mistral as an
   > automatic fallback provider if your primary LLM call fails. You only
   > need to set `MISTRAL_API_KEY` if you want that fallback to work; it is
   > optional.

4. **Point neuro-san at this repo's agent registry** (this is already set as
   the default in `.env.example` via `AGENT_MANIFEST_FILE`, but if you're
   running the neuro-san server from a different working directory, export
   it explicitly):

   ```bash
   export AGENT_MANIFEST_FILE=registries/manifest.hocon
   ```

## Running it

If you have `neuro-san-studio` installed (via `requirements.txt` above),
start the server and web client together from this directory:

```bash
python -m run
```

This launches the neuro-san agent server plus the `nsflow` web client
(default: http://127.0.0.1:4173). Select the **hero_mode_activated** agent
network and start describing an emergency, for example:

> "Dad collapsed and is not breathing! We are in Koramangala, Bangalore!"

Alternatively, if you already have a separate neuro-san-studio installation
running elsewhere, you can serve just this repo's agent network by exporting
`AGENT_MANIFEST_FILE` (step 4 above) to point at it before starting the
neuro-san server from that installation.

## Logs & data

- `logs/hero_mode_incidents.log` — an append-only NDJSON record of every
  logged incident (created at runtime; not included in this repo).
- `nss_local.db` — a local SQLite database created by the neuro-san runtime
  on first launch (not included in this repo).

Both are git-ignored and regenerate automatically; they don't need to be
part of a fresh checkout.

## Notes on the emergency numbers used

The agents reference India-localized emergency numbers (112, 108, 101, 100,
1906, etc.) and Indian mental-health helplines (iCall, Vandrevala
Foundation). Adapt `registries/hero_mode_activated.hocon` if you are
deploying this for another country.
