#!/usr/bin/python
"""Detach only conflicting Telemetry associations declared by the selected demo."""


def detach(module, notification):
    """Remove one subscription at a time without replacing the other alerts."""
    changed = False
    for kind in ("job_templates", "workflow_job_templates"):
        for event in ("started", "success", "error"):
            field = "notification_templates_" + event
            names = module.params[kind].get(field, [])
            if not names:
                continue
            # Match the organization and association on Controller first. A
            # repeated opt-out then makes no writes, even for a rotated URL.
            matches = module.get_all_endpoint(
                kind,
                data={
                    "organization": notification["organization"],
                    field: notification["id"],
                },
            )
            for template in matches["json"]["results"]:
                if template["name"] not in names:
                    continue
                result = module.post_endpoint(
                    f"{kind}/{template['id']}/{field}/",
                    data={"id": notification["id"], "disassociate": True},
                )
                if result["status_code"] != 204:
                    module.fail_json(
                        msg=f"Could not detach Telemetry from {template['name']}"
                    )
                changed = True
    return changed


def main():
    from ansible_collections.ansible.controller.plugins.module_utils.controller_api import (
        ControllerAPIModule,
    )

    module = ControllerAPIModule(
        argument_spec=dict(
            organization=dict(required=True),
            job_templates=dict(type="dict", required=True),
            workflow_job_templates=dict(type="dict", required=True),
        )
    )
    notification = module.get_one(
        "notification_templates",
        data={"name": "Telemetry", "organization__name": module.params["organization"]},
    )
    if not notification:
        module.exit_json(changed=False)

    module.exit_json(changed=detach(module, notification))


if __name__ == "__main__":
    main()
