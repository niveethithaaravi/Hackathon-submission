# Project Summary — Hero Mode Activated: AI Emergency Operating System

## Problem

When an emergency happens — a cardiac arrest, a fire, a gas leak, an
earthquake, a woman being followed at night, a panic attack — the person
involved has to simultaneously figure out *what kind* of emergency it is,
*what to do in the next 60 seconds*, *who to call and what to say*, and
*where the nearest help physically is*, all while under extreme stress and
usually with no training. Existing tools address one slice of this at a
time (a first-aid app, a maps search, a helpline number) but nothing fuses
triage, protocol, real-time location grounding, and community mobilization
into a single conversational interface.

## What we built

**Hero Mode Activated** is an AI Emergency Operating System built as a
multi-agent network on the [neuro-san](https://github.com/cognizant-ai-lab/neuro-san)
framework. A person (or an IoT sensor, or a voice trigger) describes an
emergency in plain language, and the system responds with one unified,
numbered, life-saving action plan covering:

- the correct emergency classification out of 15+ scenario types (medical,
  fire, gas leak, flood, earthquake, home intrusion, women's safety, lone
  traveler, mental health crisis, and more),
- the exact first-60-seconds actions, ordered by life-criticality, executable
  by someone with zero training,
- the right emergency numbers with word-for-word scripts to say on the call,
- real, live-searched nearby hospitals, fire stations, police stations, or
  shelters when a location is mentioned,
- and — the project's core differentiator — a **Community Hero Network**
  search for nearby CPR-trained bystanders, off-duty doctors, nurses, and
  first-aid volunteers, on the premise that a trained civilian 100 meters away
  can start compressions in under a minute, well before a government
  ambulance (typically an 8–12 minute response time) arrives.

Every incident is logged with a unique, timestamped ID to a persistent record
so first responders can pull full context on arrival.

## How it works (the agentic system)

The system is not one large prompt; it is a hierarchy of narrow specialist
agents, each with its own protocol knowledge and tone, orchestrated by a
front agent (`hero_mode_activated`) that acts as the Emergency OS Commander.
The hierarchy is entirely defined in a declarative HOCON configuration file —
adding a new scenario or changing an agent's behavior requires no code
changes.

Routing between agents uses the **AAOSA protocol**: every specialist first
asks whether it's relevant to the inquiry, consults its own down-chain agents
rather than assuming their capabilities, and — if multiple agents make a
plausible claim — either asks a clarifying question or dispatches to several
specialists in parallel (e.g. an earthquake that also traps a family member
triggers both the disaster and medical agents simultaneously).

The system uses two real Python **coded tools** to stay grounded in reality
rather than relying purely on LLM guesses: a live web-search tool
(`NearbyServicesFinder`, DuckDuckGo-backed, no API key required) that six of
the agents use whenever a location is mentioned, and a custom
`IncidentLogger` tool that generates a unique incident ID, appends a
structured record to a persistent log file, and — critically — writes seven
pieces of structured metadata (emergency type, severity, scenario subtype,
victim state, and whether community heroes are needed) into **`sly_data`**, a
protected, LLM-invisible context channel that neuro-san provides for
cross-agent state sharing within a session.

The Community Hero Network agent is the clearest demonstration of advanced
`sly_data` usage in the project: rather than re-deciding via another LLM call
whether it should activate, it reads the `community_heroes_needed` flag
directly out of `sly_data` (set upstream by triage) and self-gates instantly —
refusing to deploy civilian volunteers into fire, gas-leak, explosion, or
intrusion scenes, where sending bystanders in would create additional
victims rather than save the original one. This safety-aware gating is a
deliberate design choice: the system is built to help, but never at the cost
of creating a second casualty.

A separate mental-health agent deliberately abandons the numbered-directive
tone used everywhere else in the system, instead applying grounding
techniques and warm, human language — because directive urgency is the right
tone for a cardiac arrest and the wrong tone for a panic attack or suicidal
crisis.

## Why this matters

The design choices in this project are not incidental — they map directly
onto what actually saves lives in an emergency: the right information in the
right order, in the shortest possible time, grounded in real, current, local
facts rather than generic advice, with an explicit mechanism (the sly-data
gate on the Community Hero Network) to prevent the system from doing harm in
its effort to help. The agentic architecture — narrow specialists,
declarative routing, shared silent context, and tool-grounded reality checks
— is what makes it possible to cover 15+ very different emergency types with
consistent quality, instead of one generalist model doing a mediocre job of
all of them at once.
