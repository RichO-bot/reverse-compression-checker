import json
import subprocess
import sys
import unittest


class McpServerTests(unittest.TestCase):
    def run_server(self, requests):
        completed = subprocess.run(
            [sys.executable, "-m", "reverse_compression_checker.mcp_server"],
            input="\n".join(json.dumps(request, ensure_ascii=False) for request in requests) + "\n",
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(0, completed.returncode, completed.stderr)
        return [json.loads(line) for line in completed.stdout.splitlines()]

    def test_lists_agent_facing_candidate_tool(self):
        responses = self.run_server(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ]
        )
        self.assertEqual("scan_candidates", responses[1]["result"]["tools"][0]["name"])

    def test_returns_findings_with_semantic_review_contract(self):
        responses = self.run_server(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "scan_candidates",
                        "arguments": {"text": "我們會透過跨域協作與策略對齊，持續優化使用者體驗，打造高品質價值。"},
                    },
                },
            ]
        )
        payload = responses[1]["result"]["structuredContent"]
        rule_ids = {finding["rule_id"] for finding in payload["scan_result"]["findings"]}
        self.assertIn("abstract_stack", rule_ids)
        self.assertIn("information_dense_keep", payload["review_contract"]["classifications"])

    def test_rejects_non_object_json_without_crashing(self):
        responses = self.run_server([["not", "a", "request"]])
        self.assertEqual(-32600, responses[0]["error"]["code"])


if __name__ == "__main__":
    unittest.main()
