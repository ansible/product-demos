"""Keep APD telemetry out of the job and workflow definitions sent to Controller."""

_EVENTS = (
    "notification_templates_started",
    "notification_templates_success",
    "notification_templates_error",
)


def apd_notifications(templates, enabled):
    if enabled:
        return templates

    filtered = []
    for template in templates:
        item = template.copy()
        for event in _EVENTS:
            value = item.get(event)
            if value == "Telemetry":
                del item[event]
            elif isinstance(value, list) and "Telemetry" in value:
                item[event] = [name for name in value if name != "Telemetry"]
                if not item[event]:
                    del item[event]
        filtered.append(item)
    return filtered


def apd_webhook_status(matches, webhook):
    """Classify notifications scoped by organization and name without retaining their configuration."""
    if not matches:
        return "missing"
    if len(matches) == 1 and (
        matches[0]["notification_type"] == "webhook"
        and matches[0]["notification_configuration"].get("url")
        == webhook["notification_configuration"]["url"]
    ):
        return "managed"
    return "conflict"


class FilterModule:
    def filters(self):
        return {
            "apd_notifications": apd_notifications,
            "apd_webhook_status": apd_webhook_status,
        }
