"""Roles, tasks, handoffs, approval gates and a cost cap.

Every tool here is a mock. Nothing touches a real account or service.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set

from .audit import AuditLog

# Work in these categories always stops for a person.
NEEDS_HUMAN: Set[str] = {"money", "legal", "hiring", "public_statement"}


class PermissionDenied(Exception):
    pass


class BudgetExceeded(Exception):
    pass


@dataclass
class Role:
    name: str
    tools: Set[str]  # tool names this role may call


@dataclass
class Task:
    id: int
    title: str
    category: str
    owner: str
    status: str = "open"  # open, waiting_approval, approved, done, blocked
    notes: List[str] = field(default_factory=list)


class Hub:
    def __init__(self, budget_cents: int) -> None:
        self.roles: Dict[str, Role] = {}
        self.tasks: Dict[int, Task] = {}
        self.tools: Dict[str, Callable[..., str]] = {}
        self.audit = AuditLog()
        self.budget_cents = budget_cents
        self.spent_cents = 0
        self._next_id = 1

    # setup
    def add_role(self, role: Role) -> None:
        self.roles[role.name] = role

    def add_tool(self, name: str, fn: Callable[..., str]) -> None:
        self.tools[name] = fn

    # work queue
    def create_task(self, actor: str, title: str, category: str, owner: str) -> Task:
        t = Task(self._next_id, title, category, owner)
        self._next_id += 1
        self.tasks[t.id] = t
        self.audit.record(actor, "create_task", {"task": t.id, "owner": owner, "category": category})
        return t

    def handoff(self, actor: str, task_id: int, to: str, note: str) -> None:
        t = self.tasks[task_id]
        if t.owner != actor:
            raise PermissionDenied(f"{actor} does not own task {task_id}")
        if to not in self.roles:
            raise KeyError(f"unknown role {to}")
        t.owner = to
        t.notes.append(f"{actor} -> {to}: {note}")
        self.audit.record(actor, "handoff", {"task": task_id, "to": to})

    def call_tool(self, actor: str, task_id: int, tool: str, cost_cents: int = 0, **kwargs) -> str:
        t = self.tasks[task_id]
        if t.owner != actor:
            raise PermissionDenied(f"{actor} does not own task {task_id}")
        if tool not in self.roles[actor].tools:
            self.audit.record(actor, "denied_tool", {"task": task_id, "tool": tool})
            raise PermissionDenied(f"{actor} may not use {tool}")
        if t.category in NEEDS_HUMAN and t.status != "approved":
            t.status = "waiting_approval"
            self.audit.record(actor, "held_for_approval", {"task": task_id, "category": t.category})
            raise PermissionDenied(f"task {task_id} ({t.category}) needs human approval first")
        if self.spent_cents + cost_cents > self.budget_cents:
            self.audit.record(actor, "budget_block", {"task": task_id, "cost": cost_cents})
            raise BudgetExceeded("daily budget would be exceeded")
        result = self.tools[tool](**kwargs)
        self.spent_cents += cost_cents
        self.audit.record(actor, "tool_call", {"task": task_id, "tool": tool, "cost": cost_cents})
        return result

    def approve(self, human: str, task_id: int) -> None:
        """Only a person calls this. Roles have no tool that reaches it."""
        t = self.tasks[task_id]
        if t.status != "waiting_approval":
            raise ValueError("task is not waiting for approval")
        t.status = "approved"
        self.audit.record(human, "approve", {"task": task_id})

    def complete(self, actor: str, task_id: int, summary: str) -> None:
        t = self.tasks[task_id]
        if t.owner != actor:
            raise PermissionDenied(f"{actor} does not own task {task_id}")
        t.status = "done"
        t.notes.append(summary)
        self.audit.record(actor, "complete", {"task": task_id})
