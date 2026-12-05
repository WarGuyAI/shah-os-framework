import unittest

from shah_os_framework.audit import AuditLog
from shah_os_framework.core import BudgetExceeded, Hub, PermissionDenied, Role


def make_hub(budget=50):
    h = Hub(budget_cents=budget)
    h.add_role(Role("researcher", {"search"}))
    h.add_role(Role("writer", {"draft"}))
    h.add_tool("search", lambda q: "found " + q)
    h.add_tool("draft", lambda body: "drafted " + body)
    return h


class HubTests(unittest.TestCase):
    def test_role_cannot_use_other_roles_tool(self):
        h = make_hub()
        t = h.create_task("researcher", "x", "research", "researcher")
        with self.assertRaises(PermissionDenied):
            h.call_tool("researcher", t.id, "draft", body="hi")

    def test_non_owner_cannot_act(self):
        h = make_hub()
        t = h.create_task("researcher", "x", "research", "researcher")
        with self.assertRaises(PermissionDenied):
            h.call_tool("writer", t.id, "draft", body="hi")

    def test_handoff_changes_owner(self):
        h = make_hub()
        t = h.create_task("researcher", "x", "research", "researcher")
        h.handoff("researcher", t.id, "writer", "go")
        self.assertEqual(h.tasks[t.id].owner, "writer")
        self.assertEqual(h.call_tool("writer", t.id, "draft", body="hi"), "drafted hi")

    def test_sensitive_category_waits_for_human(self):
        h = make_hub()
        t = h.create_task("writer", "offer", "hiring", "writer")
        with self.assertRaises(PermissionDenied):
            h.call_tool("writer", t.id, "draft", body="offer")
        self.assertEqual(h.tasks[t.id].status, "waiting_approval")
        h.approve("shah", t.id)
        self.assertEqual(h.call_tool("writer", t.id, "draft", body="offer"), "drafted offer")

    def test_cannot_approve_task_not_waiting(self):
        h = make_hub()
        t = h.create_task("writer", "x", "research", "writer")
        with self.assertRaises(ValueError):
            h.approve("shah", t.id)

    def test_budget_cap(self):
        h = make_hub(budget=10)
        t = h.create_task("researcher", "x", "research", "researcher")
        h.call_tool("researcher", t.id, "search", cost_cents=6, q="a")
        with self.assertRaises(BudgetExceeded):
            h.call_tool("researcher", t.id, "search", cost_cents=6, q="b")
        self.assertEqual(h.spent_cents, 6)

    def test_denied_and_held_actions_are_logged(self):
        h = make_hub()
        t = h.create_task("writer", "offer", "money", "writer")
        with self.assertRaises(PermissionDenied):
            h.call_tool("writer", t.id, "search", q="x")
        actions = [e["action"] for e in h.audit.entries]
        self.assertIn("denied_tool", actions)


class AuditTests(unittest.TestCase):
    def test_chain_valid_then_tamper_detected(self):
        log = AuditLog()
        log.record("a", "one", {"k": 1})
        log.record("b", "two", {"k": 2})
        self.assertTrue(log.verify())
        log.entries[0]["detail"]["k"] = 99
        self.assertFalse(log.verify())

    def test_removed_entry_detected(self):
        log = AuditLog()
        for i in range(3):
            log.record("a", "x", {"i": i})
        del log.entries[1]
        self.assertFalse(log.verify())


if __name__ == "__main__":
    unittest.main()
