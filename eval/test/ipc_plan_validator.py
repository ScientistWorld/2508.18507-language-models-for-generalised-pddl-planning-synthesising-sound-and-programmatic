"""Strict, self-contained PDDL plan validator (STRIPS + typing + negative preconditions).

Standard library only, and it imports nothing from the workspace, so whatever a
method does to ``data/`` or ``method/`` cannot change how a plan is judged.

A plan is a list of ground actions written ``(name arg1 ... argn)`` (the outer
parentheses are optional). It is *valid* iff every action names a domain action
with the right arity, every argument is an object or constant of the declared
parameter type, every precondition holds in the state it is applied to, and
the goal holds after the last action. Effects use PDDL semantics: delete
effects are removed before add effects are added.

Any PDDL construct outside this fragment raises ``UnsupportedPDDL`` so that a
domain the validator cannot judge is never silently accepted.
"""
from __future__ import annotations

import re
from pathlib import Path


class UnsupportedPDDL(Exception):
    pass


_ALLOWED_REQUIREMENTS = {":strips", ":typing", ":negative-preconditions"}
_FORBIDDEN_HEADS = {"=", "forall", "exists", "when", "or", "imply", "increase", "decrease", "assign",
                    "scale-up", "scale-down", "either", "<", ">", "<=", ">="}


def _tokens(text: str) -> list[str]:
    text = re.sub(r";[^\n]*", "", text)
    return re.findall(r"\(|\)|[^\s()]+", text.lower())


def _sexp(text: str):
    toks = _tokens(text)
    pos = 0

    def one():
        nonlocal pos
        if pos >= len(toks):
            raise UnsupportedPDDL("unexpected end of file")
        tok = toks[pos]
        pos += 1
        if tok == ")":
            raise UnsupportedPDDL("unbalanced parenthesis")
        if tok != "(":
            return tok
        out = []
        while True:
            if pos >= len(toks):
                raise UnsupportedPDDL("unexpected end of file")
            if toks[pos] == ")":
                pos += 1
                return out
            out.append(one())

    root = one()
    if pos != len(toks):
        raise UnsupportedPDDL("trailing content after the top-level form")
    return root


def _typed(items: list) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    pending: list[str] = []
    i = 0
    while i < len(items):
        tok = items[i]
        if isinstance(tok, list):
            raise UnsupportedPDDL(f"unexpected list in typed list: {tok}")
        if tok == "-":
            if i + 1 >= len(items) or isinstance(items[i + 1], list):
                raise UnsupportedPDDL("unsupported type expression")
            out.extend((x, items[i + 1]) for x in pending)
            pending = []
            i += 2
        else:
            pending.append(tok)
            i += 1
    out.extend((x, "object") for x in pending)
    return out


def _literal(expr) -> tuple[bool, tuple[str, ...]]:
    if not isinstance(expr, list) or not expr:
        raise UnsupportedPDDL(f"bad literal {expr}")
    if expr[0] == "not":
        if len(expr) != 2:
            raise UnsupportedPDDL(f"bad negation {expr}")
        positive, atom = _literal(expr[1])
        if not positive:
            raise UnsupportedPDDL("double negation")
        return False, atom
    if expr[0] in _FORBIDDEN_HEADS or any(isinstance(x, list) for x in expr):
        raise UnsupportedPDDL(f"unsupported construct {expr}")
    return True, tuple(expr)


def _conjunction(expr) -> tuple[list[tuple[str, ...]], list[tuple[str, ...]]]:
    if expr is None or expr == [] or expr == ["and"]:
        return [], []
    parts = expr[1:] if isinstance(expr, list) and expr and expr[0] == "and" else [expr]
    pos: list[tuple[str, ...]] = []
    neg: list[tuple[str, ...]] = []
    for part in parts:
        positive, atom = _literal(part)
        (pos if positive else neg).append(atom)
    return pos, neg


class Domain:
    def __init__(self, path: str | Path):
        root = _sexp(Path(path).read_text())
        if not (isinstance(root, list) and root and root[0] == "define"):
            raise UnsupportedPDDL("domain file must start with (define")
        self.parent: dict[str, str] = {}
        self.constants: list[tuple[str, str]] = []
        self.predicates: dict[str, int] = {}
        self.actions: dict[str, tuple] = {}
        for item in root[1:]:
            if not isinstance(item, list) or not item:
                raise UnsupportedPDDL(f"bad domain section {item}")
            head = item[0]
            if head == "domain":
                continue
            if head == ":requirements":
                bad = set(item[1:]) - _ALLOWED_REQUIREMENTS
                if bad:
                    raise UnsupportedPDDL(f"unsupported requirements {sorted(bad)}")
            elif head == ":types":
                for typ, parent in _typed(item[1:]):
                    self.parent[typ] = parent
            elif head == ":constants":
                self.constants.extend(_typed(item[1:]))
            elif head == ":predicates":
                for pred in item[1:]:
                    if not isinstance(pred, list) or not pred:
                        raise UnsupportedPDDL(f"bad predicate {pred}")
                    self.predicates[pred[0]] = len(_typed(pred[1:]))
            elif head == ":action":
                name = item[1]
                fields = {}
                for i in range(2, len(item), 2):
                    fields[item[i]] = item[i + 1] if i + 1 < len(item) else None
                unknown = set(fields) - {":parameters", ":precondition", ":effect"}
                if unknown:
                    raise UnsupportedPDDL(f"unsupported action fields {sorted(unknown)}")
                params = _typed(fields.get(":parameters") or [])
                pre_pos, pre_neg = _conjunction(fields.get(":precondition"))
                add, delete = _conjunction(fields.get(":effect"))
                self.actions[name] = (params, pre_pos, pre_neg, add, delete)
            else:
                raise UnsupportedPDDL(f"unsupported domain section {head}")

    def is_subtype(self, typ: str, ancestor: str) -> bool:
        seen = set()
        while typ not in seen:
            if typ == ancestor:
                return True
            seen.add(typ)
            if typ == "object":
                return False
            typ = self.parent.get(typ, "object")
        return False


class Problem:
    def __init__(self, path: str | Path, domain: Domain):
        root = _sexp(Path(path).read_text())
        if not (isinstance(root, list) and root and root[0] == "define"):
            raise UnsupportedPDDL("problem file must start with (define")
        self.object_type: dict[str, str] = {c: t for c, t in domain.constants}
        self.init: set[tuple[str, ...]] = set()
        self.goal_pos: list[tuple[str, ...]] = []
        self.goal_neg: list[tuple[str, ...]] = []
        for item in root[1:]:
            if not isinstance(item, list) or not item:
                raise UnsupportedPDDL(f"bad problem section {item}")
            head = item[0]
            if head in {"problem", ":domain", ":requirements"}:
                continue
            if head == ":objects":
                for obj, typ in _typed(item[1:]):
                    self.object_type[obj] = typ
            elif head == ":init":
                for fact in item[1:]:
                    positive, atom = _literal(fact)
                    if not positive:
                        raise UnsupportedPDDL("negative literal in :init")
                    self.init.add(atom)
            elif head == ":goal":
                if len(item) != 2:
                    raise UnsupportedPDDL("bad :goal")
                self.goal_pos, self.goal_neg = _conjunction(item[1])
            else:
                raise UnsupportedPDDL(f"unsupported problem section {head}")


def _ground(atom: tuple[str, ...], env: dict[str, str]) -> tuple[str, ...]:
    return tuple(env.get(tok, tok) if tok.startswith("?") else tok for tok in atom)


def parse_action(text: str) -> list[str]:
    if not isinstance(text, str):
        raise ValueError("action is not a string")
    body = text.strip().lower()
    if body.startswith("(") and body.endswith(")"):
        body = body[1:-1]
    if "(" in body or ")" in body:
        raise ValueError(f"malformed action {text!r}")
    parts = body.split()
    if not parts:
        raise ValueError("empty action")
    return parts


def validate_plan(domain: Domain, problem: Problem, plan: list) -> tuple[bool, bool, int]:
    """Return ``(executable, goal_reached, steps_executed)`` for ``plan``."""
    state = set(problem.init)
    for step, text in enumerate(plan):
        try:
            parts = parse_action(text)
        except ValueError:
            return False, False, step
        schema = domain.actions.get(parts[0])
        if schema is None:
            return False, False, step
        params, pre_pos, pre_neg, add, delete = schema
        if len(params) != len(parts) - 1:
            return False, False, step
        env: dict[str, str] = {}
        for (var, typ), obj in zip(params, parts[1:]):
            obj_type = problem.object_type.get(obj)
            if obj_type is None or not domain.is_subtype(obj_type, typ):
                return False, False, step
            env[var] = obj
        if any(_ground(a, env) not in state for a in pre_pos):
            return False, False, step
        if any(_ground(a, env) in state for a in pre_neg):
            return False, False, step
        for a in delete:
            state.discard(_ground(a, env))
        for a in add:
            state.add(_ground(a, env))
    goal = all(g in state for g in problem.goal_pos) and all(g not in state for g in problem.goal_neg)
    return True, goal, len(plan)


def goal_holds_initially(problem: Problem) -> bool:
    return all(g in problem.init for g in problem.goal_pos) and all(g not in problem.init for g in problem.goal_neg)
