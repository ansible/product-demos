"""Exercise the validating backend insertion without a live model or cluster."""

import asyncio
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("manager", ROOT / "manage_overlay.py")
manager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manager)

FIXTURE = """
class GenericAgent:
    async def _execute_structured(self, state, response_schema):
        ctx, messages = None, ["schema", "prompt"]
        parsed_output, raw_message = {}, self.raw
        forced_tool_call = False
        if True:
            candidate = self.native
            if candidate is None and (parsed_output is not None or forced_tool_call):
                self._fail_toolless_structured_output(ctx, raw_message)
            parsed_output, strategy = candidate
        result_dict = {"content": parsed_output}
        result_dict["structured_output_metadata"] = {"fallback_strategy_used": strategy}
        return result_dict
"""


class PromptFallback(unittest.TestCase):
    def setUp(self):
        fragment = (ROOT / "prompt_fallback.py.txt").read_text()
        self.assertEqual(manager.sha(fragment), manager.FALLBACK_SHA256)
        ns = dict(
            record_llm_call=lambda recorder, call, **kw: call(),
            get_metrics_recorder=lambda: None,
            AgentOrchestratorError=RuntimeError,
        )
        exec(manager.build_overlay(FIXTURE, fragment, manager.VALIDATING_IMAGE), ns)
        agent = self.agent = ns["GenericAgent"]()
        agent.native = None
        agent.raw = SimpleNamespace(text="{}")
        agent.llm = SimpleNamespace(
            ainvoke=AsyncMock(return_value=SimpleNamespace(text="valid"))
        )
        agent._build_token_usage_entry = lambda message: 1
        agent._retry_billed_token_entries = []
        agent._resolve_extraction_candidate = lambda parsed, raw, text, schema: (
            ({"note": "ok"}, "text_parse") if text == "valid" else None
        )

        def reject(ctx, message):
            raise RuntimeError("invalid output")

        agent._fail_toolless_structured_output = reject

    def invoke(self, kind="object"):
        return asyncio.run(self.agent._execute_structured({}, {"type": kind}))

    def test_native_success_is_untouched(self):
        self.agent.native = ({"note": "native"}, "tool_call_args")
        self.assertEqual(self.invoke()["content"]["note"], "native")
        self.agent.llm.ainvoke.assert_not_called()

    def test_invalid_object_recovered(self):
        result = self.invoke()
        self.assertEqual(
            result["structured_output_metadata"]["fallback_strategy_used"],
            "workshop_prompt_json",
        )
        self.assertEqual(result["content"], {"note": "ok"})
        self.assertEqual(self.agent._retry_billed_token_entries, [1])

    def test_invalid_fallback_fails(self):
        self.agent.llm.ainvoke.return_value = self.agent.raw
        with self.assertRaises(RuntimeError):
            self.invoke()

    def test_non_object_keeps_native_failure(self):
        with self.assertRaises(RuntimeError):
            self.invoke("array")
        self.agent.llm.ainvoke.assert_not_called()
