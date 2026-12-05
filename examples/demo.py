"""Run: python3 examples/demo.py   (all tools are mocks, all data is made up)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shah_os_framework.core import BudgetExceeded, Hub, PermissionDenied, Role  # noqa: E402

hub = Hub(budget_cents=50)
hub.add_role(Role("researcher", {"search_notes"}))
hub.add_role(Role("writer", {"draft_email"}))
hub.add_tool("search_notes", lambda query: f"3 notes found for '{query}' (mock)")
hub.add_tool("draft_email", lambda to, body: f"draft saved for {to} (mock, not sent)")

t = hub.create_task("researcher", "Summarize volunteer feedback", "research", "researcher")
print(hub.call_tool("researcher", t.id, "search_notes", cost_cents=5, query="feedback"))
hub.handoff("researcher", t.id, "writer", "notes ready, please draft a thank-you")
print(hub.call_tool("writer", t.id, "draft_email", cost_cents=5, to="volunteer@example.org", body="Thank you"))

hire = hub.create_task("writer", "Send job offer", "hiring", "writer")
try:
    hub.call_tool("writer", hire.id, "draft_email", to="candidate@example.org", body="Offer")
except PermissionDenied as e:
    print("blocked:", e)
hub.approve("shah", hire.id)
print(hub.call_tool("writer", hire.id, "draft_email", to="candidate@example.org", body="Offer"))

try:
    hub.call_tool("writer", hire.id, "draft_email", cost_cents=100, to="x@example.org", body="x")
except BudgetExceeded as e:
    print("blocked:", e)

print("audit entries:", len(hub.audit.entries), "| chain valid:", hub.audit.verify())
