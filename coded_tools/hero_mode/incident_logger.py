"""
Incident Logger — Hero Mode Activated
Coded tool that logs emergency incidents to a persistent file and writes
structured metadata into sly_data for all downstream agents to reference.

sly_data keys written:
    incident_id             - unique ID e.g. "HM-20260710-143021-A3F9B1C2"
    emergency_type          - MEDICAL | HAZARD | DISASTER | PERSONAL_SAFETY | MENTAL_HEALTH
    severity                - CRITICAL | URGENT | MODERATE
    scenario_subtype        - CARDIAC_ARREST | FIRE | WOMEN_SAFETY | EARTHQUAKE | etc.
    community_heroes_needed - True if community_hero_network should activate
    victim_age_group        - ADULT | CHILD | ELDERLY | UNKNOWN
    victim_consciousness    - CONSCIOUS | UNCONSCIOUS | UNKNOWN
"""

import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Dict, Union

from neuro_san.interfaces.coded_tool import CodedTool


class IncidentLogger(CodedTool):
    """
    Logs an emergency incident to logs/hero_mode_incidents.log and writes
    rich incident metadata into sly_data so all agents in the session share
    the same incident context.

    The incident_id (e.g. HM-20260710-143021-A3F9B1C2) is provided to the
    caller so first responders can retrieve the full record on arrival.
    """

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Union[Dict[str, Any], str]:
        """
        Log the emergency incident and populate sly_data.

        :param args: LLM-provided parameters:
            emergency_type          (str, required) - e.g. "MEDICAL", "HAZARD", "DISASTER"
            severity                (str, required) - "CRITICAL", "URGENT", or "MODERATE"
            description             (str, required) - brief description of the situation
            scenario_subtype        (str, optional) - e.g. "CARDIAC_ARREST", "FIRE"
            actions_recommended     (str, optional) - summary of guidance given
            community_heroes_needed (bool, optional) - whether community heroes were deployed
            victim_age_group        (str, optional) - "ADULT", "CHILD", "ELDERLY", "UNKNOWN"
            victim_consciousness    (str, optional) - "CONSCIOUS", "UNCONSCIOUS", "UNKNOWN"
        :param sly_data: Silent data dict; writes 7 keys for downstream agents.
        :return: Dict with incident_id, status, and a human-readable confirmation message.
        """
        logger = logging.getLogger(self.__class__.__name__)

        # Extract and normalize arguments
        emergency_type = args.get("emergency_type", "UNKNOWN").upper()
        severity = args.get("severity", "UNKNOWN").upper()
        scenario_subtype = args.get("scenario_subtype", "UNKNOWN").upper()
        description = args.get("description", "No description provided")
        actions_recommended = args.get("actions_recommended", "")
        community_heroes_needed = bool(args.get("community_heroes_needed", False))
        victim_age_group = args.get("victim_age_group", "UNKNOWN").upper()
        victim_consciousness = args.get("victim_consciousness", "UNKNOWN").upper()

        # Generate a unique, human-readable incident ID
        timestamp_part = datetime.now().strftime("%Y%m%d-%H%M%S")
        uid_part = str(uuid.uuid4())[:8].upper()
        incident_id = f"HM-{timestamp_part}-{uid_part}"

        # Write to sly_data — available to all agents in this session
        sly_data["incident_id"] = incident_id
        sly_data["emergency_type"] = emergency_type
        sly_data["severity"] = severity
        sly_data["scenario_subtype"] = scenario_subtype
        sly_data["community_heroes_needed"] = community_heroes_needed
        sly_data["victim_age_group"] = victim_age_group
        sly_data["victim_consciousness"] = victim_consciousness

        # Build the full incident record for disk persistence
        incident_record = {
            "incident_id": incident_id,
            "timestamp": datetime.now().isoformat(),
            "emergency_type": emergency_type,
            "severity": severity,
            "scenario_subtype": scenario_subtype,
            "description": description,
            "actions_recommended": actions_recommended,
            "community_heroes_needed": community_heroes_needed,
            "victim_age_group": victim_age_group,
            "victim_consciousness": victim_consciousness,
            "session_id": sly_data.get("session_id", "unknown"),
        }

        # Append to log file — one JSON object per line (NDJSON format)
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "hero_mode_incidents.log")

        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(incident_record, ensure_ascii=False) + "\n")
            logger.info(
                "Incident logged: %s | %s | %s | %s",
                incident_id, emergency_type, scenario_subtype, severity
            )
        except OSError as exc:
            logger.error("Could not write incident log: %s", exc)

        return {
            "incident_id": incident_id,
            "status": "logged",
            "message": (
                f"Incident {incident_id} logged at {datetime.now().strftime('%H:%M:%S')}. "
                f"Type: {emergency_type} ({scenario_subtype}) | Severity: {severity}. "
                f"Community heroes: {'DEPLOYED' if community_heroes_needed else 'not needed'}. "
                f"This record is available to emergency responders on arrival."
            ),
        }
