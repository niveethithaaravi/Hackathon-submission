# Architecture — Hero Mode Activated: AI Emergency Operating System

## 1. What we are trying to do

When someone faces a life-threatening emergency, three things determine survival:
**speed**, **correct triage**, and **the availability of anyone nearby who can act
before professional help arrives**. Existing tools solve pieces of this (a
helpline number, a first-aid PDF, a maps search) but nobody fuses them into one
system that a panicked bystander can talk to in plain language and immediately
get back a structured, life-saving response.

**Hero Mode Activated** is an AI Emergency Operating System: a single
conversational entry point that, given nothing but a free-text description of
an emergency (typed, spoken, or triggered by an IoT sensor), simultaneously:

- classifies the emergency across 15+ scenario types (medical, fire, gas leak,
  earthquake, flood, home intrusion, women's safety, mental health crisis, etc.),
- produces the exact first-60-seconds actions a bystander with zero training
  can execute,
- surfaces real, currently-live nearby hospitals, fire stations, police
  stations, and shelters via live web search,
- activates a **Community Hero Network** — a search for nearby CPR-trained
  civilians, off-duty doctors, nurses, and first-aid volunteers who can
  physically reach a cardiac-arrest or trauma victim in under a minute, long
  before an ambulance can,
- logs the incident to a persistent, ID-tagged record that first responders
  can reference on arrival,
- and compiles all of this into one calm, numbered, non-negotiable action plan.

## 2. Why this is an agentic system, not a single prompt

A single LLM call cannot do this well. Triage, medical protocol knowledge,
hazard protocol knowledge, disaster protocol knowledge, personal-safety
protocol knowledge, and mental-health de-escalation each require a different
tone, a different depth of domain knowledge, and different tools — cramming
all of it into one giant prompt causes the model to blend tone (e.g. barking
numbered directives at someone mid-panic-attack, which is actively harmful) and
dilutes the triage logic that must run first and gate everything downstream.

We instead built a **multi-agent network** using the
[neuro-san](https://github.com/cognizant-ai-lab/neuro-san) framework, where
each agent is a narrow domain specialist that only activates when relevant,
agents can call each other, and two of them are **coded tools** — real Python
functions, not LLM guesses — that ground the system in reality.

### 2.1 Agent hierarchy

```
hero_mode_activated  (front agent — the Emergency OS Commander)
 ├─ emergency_triage             [AAOSA]  universal classifier — always called first
 ├─ medical_response_agent       [AAOSA + NearbyServicesFinder]
 ├─ hazard_response_agent        [AAOSA + NearbyServicesFinder]   fire / gas / intrusion
 ├─ disaster_response_agent      [AAOSA + NearbyServicesFinder]   flood / earthquake / cyclone
 ├─ personal_safety_agent        [AAOSA + NearbyServicesFinder]   women / child / lone traveler
 ├─ mental_health_agent          [AAOSA]                           crisis / panic — no location tools
 ├─ community_hero_network       [AAOSA + NearbyServicesFinder]   ← the novel differentiator
 ├─ emergency_contacts_locator    [AAOSA + NearbyServicesFinder]
 ├─ immediate_action_guide       [AAOSA]  first-60-seconds protocol for all 15 scenarios
 ├─ NearbyServicesFinder         [CodedTool]  live web search (DuckDuckGo, no API key needed)
 └─ IncidentLogger               [CodedTool]  persistent record + shared session context
```

The network is defined **entirely declaratively** in
`registries/hero_mode_activated.hocon` — no Python is needed to add a new
scenario type, change routing logic, or rewrite an agent's tone. This is the
core neuro-san idea: agent behavior is data (HOCON config), not hardcoded
control flow, so a domain expert (a paramedic, a disaster-response officer)
could edit this file without touching code.

### 2.2 AAOSA: how agents decide who handles what

Every specialist agent follows the **AAOSA** protocol (defined once in
`registries/aaosa.hocon` and included by reference — `${aaosa_instructions}` —
into every agent's instructions, so the routing logic is written once and
reused everywhere):

1. On receiving an inquiry, an agent first asks: *am I even relevant?*
2. If it might be relevant, it calls its own down-chain agents rather than
   guessing what they can do.
3. It weighs the claims of its down-chain agents (`Determine` mode returns a
   structured JSON claim with a confidence `Strength` and whether the claim is
   `All` or `Partial`), and either asks a clarifying question (ambiguous case)
   or dispatches to whichever agent(s) has the strongest claim (`Fulfill` mode).
4. Once its down-chain agents respond, it compiles their answers into one
   coherent reply.

This lets `hero_mode_activated` dispatch to **multiple specialists in
parallel** for a multi-emergency (e.g. an earthquake that also traps a family
member — both `disaster_response_agent` and `medical_response_agent` fire),
instead of forcing a single rigid decision tree.

### 2.3 `sly_data`: the silent context channel

The system's most important piece of agentic plumbing is **`sly_data`** — a
protected key-value dictionary that travels with the session but is *never*
shown to any LLM and never appears in a prompt. Once `IncidentLogger` (a
coded tool, see below) writes to it, every other agent in the same session can
read it directly and act on it deterministically, without re-deriving the
same facts from the raw text and without re-litigating them through natural
language:

| Key | Written by | Read by |
|---|---|---|
| `incident_id` | IncidentLogger | front agent (for final report), first responders on arrival |
| `emergency_type`, `severity`, `scenario_subtype` | IncidentLogger | all downstream agents |
| `community_heroes_needed` | IncidentLogger (from triage) | `community_hero_network` — **gates whether it runs at all** |
| `victim_age_group`, `victim_consciousness` | IncidentLogger | medical/personal-safety agents |

`community_hero_network` is the clearest demonstration of advanced `sly_data`
usage in this project: instead of re-asking "should I deploy?" via another LLM
call, it reads `community_heroes_needed` directly out of `sly_data` and
self-gates — returning instantly with "not deployed for this emergency type"
for fire/gas/intrusion scenes (where sending civilians in would create more
victims) without spending a single extra LLM call or search. This is exactly
the pattern sly_data is meant for: fast, deterministic, silent control flow
that complements (rather than replaces) the natural-language reasoning layer.

### 2.4 Coded tools: where the system touches reality

Two coded tools (real Python, implementing neuro-san's `CodedTool` interface)
ground the otherwise-hallucination-prone LLM layer in fact:

- **`NearbyServicesFinder`** (`neuro_san_studio.coded_tools.ddgs_search.DdgsSearch`,
  shared library tool) — a live DuckDuckGo web search used by six different
  agents whenever a location is mentioned, so the system returns actual
  hospital names, fire stations, and volunteer contacts instead of invented
  ones.
- **`IncidentLogger`** (`coded_tools/hero_mode/incident_logger.py`, custom to
  this project) — generates a unique, human-readable incident ID
  (`HM-YYYYMMDD-HHMMSS-XXXXXXXX`), appends a structured NDJSON record to
  `logs/hero_mode_incidents.log` for audit/handover purposes, and writes the
  seven `sly_data` keys described above so the rest of the session can act on
  them without another round of LLM inference.

### 2.5 LLM configuration and resilience

`config/llm_config.hocon` defines a fallback chain: if the primary provider
(OpenAI by default, configurable to Anthropic) is unavailable, the network
automatically falls back to Mistral (`ministral-8b-2512` via
`langchain_mistralai`) so an emergency session doesn't die because of a
single provider outage — an intentional reliability choice given the domain.

### 2.6 Observability

`config/plugins.hocon` wires in optional Phoenix and Langfuse tracing plugins
(disabled by default, toggled via environment variables) plus an always-on log
bridge, so every agent call, tool invocation, and routing decision in a real
incident can be replayed and audited after the fact.

## 3. Why this design matters for the problem

- **Correctness under pressure**: narrow specialist agents with focused,
  scenario-specific protocols (CPR steps, FAST stroke protocol, gas-leak
  rules) are far less likely to blend or omit a critical step than one
  generalist prompt trying to hold 15 scenarios' worth of protocol at once.
- **Safety-aware gating**: the Community Hero Network's `sly_data`-driven
  self-gating actively *prevents* the system from deploying civilian
  volunteers into fire, gas, or intrusion scenes, where their presence would
  create additional victims rather than saving the original one.
- **Groundedness**: every location-dependent claim (nearest hospital, nearest
  CPR-trained volunteer) comes from a real-time search, not a hallucinated
  address.
- **Auditability**: every incident is durably logged with a unique ID before
  the conversation ends, so a paramedic arriving on scene can pull the full
  context.
- **Extensibility with no code changes**: adding a 16th scenario type, or
  changing a single agent's tone, is a HOCON edit — not a redeploy of Python
  logic.
