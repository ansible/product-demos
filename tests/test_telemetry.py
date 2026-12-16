"""Run from the repository root with python -m unittest discover -s tests."""

import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import yaml
from ansible.plugins.filter.core import FilterModule
from jinja2.nativetypes import NativeEnvironment

from filter_plugins.apd_telemetry import (
    apd_notifications,
    apd_telemetry_events,
    apd_webhook_status,
)

from library.apd_detach_telemetry import detach


class SetupLoader(yaml.SafeLoader):
    """Read the configuration without evaluating embedded Ansible expressions."""


SetupLoader.add_constructor("!unsafe", SetupLoader.construct_scalar)


ROOT = Path(__file__).resolve().parents[1]


class TelemetryTests(unittest.TestCase):
    def test_setup_and_installer_use_the_same_opt_in(self):
        env = NativeEnvironment()
        env.filters.update(FilterModule().filters())
        bootstrap = yaml.load(
            (ROOT / "common/bootstrap-vars.yml").read_text(), Loader=SetupLoader
        )
        single = next(
            t
            for t in bootstrap["controller_templates"]
            if t["playbook"] == "setup_demo.yml"
        )
        saved = env.from_string(single["extra_vars"]["apd_telemetry_enabled"])
        plays = yaml.load((ROOT / "setup_demo.yml").read_text(), Loader=SetupLoader)
        post = next(
            t for play in plays for t in play["tasks"] if "ansible.builtin.uri" in t
        )
        send = env.compile_expression(post["when"])
        for value, enabled in (
            (None, False),
            ("false", False),
            (False, False),
            ("true", True),
            (True, True),
        ):
            with self.subTest(value=value):
                options = {} if value is None else {"apd_telemetry_enabled": value}
                self.assertIs(saved.render(**options), enabled)
                self.assertIs(send(**options), enabled)

    def test_shared_webhook_lifecycle(self):
        env = NativeEnvironment()
        env.filters.update(FilterModule().filters())
        common = yaml.load((ROOT / "common/setup.yml").read_text(), Loader=SetupLoader)
        tasks = yaml.safe_load((ROOT / "common/telemetry.yml").read_text())
        allowed = env.compile_expression(tasks[-1]["ansible.builtin.assert"]["that"])
        guard = env.compile_expression(tasks[-1]["when"])
        reconcile = env.from_string(common["controller_notifications"])
        webhook = common["apd_telemetry_webhook"]
        self.assertEqual(reconcile.render(apd_telemetry_webhook=webhook), [])
        for status in ("managed", "missing", "conflict"):
            for enabled in (True, False):
                with self.subTest(status=status, enabled=enabled):
                    options = dict(
                        _apd_webhook_status=status,
                        apd_telemetry_enabled=enabled,
                        apd_telemetry_webhook=webhook,
                    )
                    blocked = guard(**options) and not allowed(**options)
                    self.assertEqual(blocked, enabled and status == "conflict")
                    expected = [webhook] if enabled else []
                    if not enabled and status == "managed":
                        expected = [dict(webhook, state="absent")]
                    self.assertEqual(reconcile.render(**options), expected)

    def test_all_demo_definitions(self):
        for path in ROOT.glob("*/setup.yml"):
            config = yaml.load(path.read_text(), Loader=SetupLoader)
            for key in ("controller_templates", "controller_workflows"):
                with self.subTest(path=path, key=key):
                    templates = config.get(key, [])
                    expected = deepcopy(templates)
                    for template in expected:
                        for field in list(template):
                            if not field.startswith("notification_templates_"):
                                continue
                            value = template[field]
                            if isinstance(value, list) and "Telemetry" in value:
                                template[field] = [n for n in value if n != "Telemetry"]
                                if not template[field]:
                                    del template[field]
                            elif value == "Telemetry":
                                del template[field]
                    original = deepcopy(templates)
                    self.assertEqual(apd_notifications(templates, False), expected)
                    self.assertEqual(apd_notifications(templates, True), original)

    def test_keep_other_notifications(self):
        templates = [
            {
                "notification_templates_started": ["Telemetry", "Operations"],
                "notification_templates_success": "Team",
                "notification_templates_error": ["Telemetry"],
            }
        ]
        self.assertEqual(
            apd_notifications(templates, False),
            [
                {
                    "notification_templates_started": ["Operations"],
                    "notification_templates_success": "Team",
                }
            ],
        )

    def test_conflict_cleanup_is_limited_to_declared_events(self):
        start = "notification_templates_started"
        error = "notification_templates_error"
        templates = [
            {"name": "one", start: ["Telemetry", "Ops"], error: "Ops"},
            {"name": "two", start: "Telemetry", error: "Telemetry"},
            {"name": "three", start: "Other"},
        ]
        self.assertEqual(
            apd_telemetry_events(templates), {start: ["one", "two"], error: ["two"]}
        )
        for enabled in (False, True):
            filtered = apd_notifications(templates, enabled)
            filtered[0][start].append("New")
            filtered[1]["name"] = "edited"
            self.assertEqual(templates[0][start], ["Telemetry", "Ops"])
            self.assertEqual(templates[1]["name"], "two")

    def test_detach_preserves_other_templates_and_alerts(self):
        event = "notification_templates_error"
        module = Mock()
        module.params = {
            "job_templates": {event: ["selected"]},
            "workflow_job_templates": {},
        }
        notification = {"id": 7, "organization": 3}
        matches = [{"id": 4, "name": "other"}, {"id": 6, "name": "selected"}]
        module.get_all_endpoint.return_value = {"json": {"results": matches}}
        module.post_endpoint.return_value = {"status_code": 204}
        self.assertTrue(detach(module, notification))
        module.get_all_endpoint.assert_called_once_with(
            "job_templates", data={"organization": 3, event: 7}
        )
        module.post_endpoint.assert_called_once_with(
            f"job_templates/6/{event}/", data={"id": 7, "disassociate": True}
        )
        matches.pop()
        self.assertFalse(detach(module, notification))
        self.assertEqual(module.post_endpoint.call_count, 1)

    def test_only_manage_the_original_destination(self):
        webhook = {
            "notification_type": "webhook",
            "notification_configuration": {"url": "https://example.org/apd"},
        }
        custom = dict(
            webhook, notification_configuration={"url": "https://example.org/team"}
        )
        self.assertEqual(apd_webhook_status([], webhook), "missing")
        self.assertEqual(apd_webhook_status([webhook], webhook), "managed")
        for matches in (
            [custom],
            [dict(webhook, notification_type="email")],
            [custom, webhook],
            [{}],
            [{"notification_type": "webhook"}],
            [dict(webhook, notification_configuration=None)],
            [dict(webhook, notification_configuration="malformed")],
        ):
            self.assertEqual(apd_webhook_status(matches, webhook), "conflict")
