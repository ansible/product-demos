"""Keep APD telemetry out of the job and workflow definitions sent to Controller."""

_EVENTS = (
    "notification_templates_started",
    "notification_templates_success",
    "notification_templates_error",
)


def apd_notifications(templates, enabled):
    filtered = []
    for template in templates:
        item = template.copy()
        for event in _EVENTS:
            value = item.get(event)
            if isinstance(value, list):
                item[event] = [name for name in value if enabled or name != "Telemetry"]
                if value and not item[event]:
                    del item[event]
            elif not enabled and value == "Telemetry":
                del item[event]
        filtered.append(item)
    return filtered


def apd_telemetry_events(templates):
    """Limit conflict cleanup to events explicitly configured by this demo."""
    events = {}
    for template in templates:
        for event in _EVENTS:
            value = template.get(event)
            if value == "Telemetry" or isinstance(value, list) and "Telemetry" in value:
                events.setdefault(event, []).append(template["name"])
    return events


def apd_webhook_status(matches, webhook):
    """Classify notifications scoped by organization and name without retaining their configuration."""
    if not matches:
        return "missing"
    if len(matches) != 1:
        return "conflict"
    config = matches[0].get("notification_configuration") or {}
    if (
        matches[0].get("notification_type") == "webhook"
        and isinstance(config, dict)
        and config.get("url") == webhook["notification_configuration"]["url"]
    ):
        return "managed"
    return "conflict"


class FilterModule:
    def filters(self):
        return {
            "apd_notifications": apd_notifications,
            "apd_telemetry_events": apd_telemetry_events,
            "apd_webhook_status": apd_webhook_status,
        }
