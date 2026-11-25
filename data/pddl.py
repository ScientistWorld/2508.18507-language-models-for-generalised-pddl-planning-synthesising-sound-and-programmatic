"""Pure-Python STRIPS PDDL transition model shared by the method and baselines.

Supports :typing (with a type hierarchy), :constants, :negative-preconditions
and conjunctive positive/negative goals -- the fragment used by the IPC 2023
Learning Track Ferry and Sokoban domains.

States hold only *fluent* atoms (predicates that some action changes); atoms of
static predicates live in ``Task.static_atoms``. Applicable actions are found by
lazily joining action preconditions against the state with a fixed,
selectivity-ordered join plan per schema (the same idea as answering a database
query), and are returned sorted by their signature so that every consumer sees
a deterministic order that does not depend on Python's hash seed.

This module is *not* used to score anything: the evaluators in ``eval/`` ship
their own independent plan validators.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
import re
from typing import Iterable


Atom = tuple[str, ...]
State = frozenset  # frozenset[Atom] of fluent atoms


@dataclass(frozen=True)
class ActionSchema:
    name: str
    parameters: tuple[tuple[str, str], ...]
    pre_pos: tuple[Atom, ...]
    pre_neg: tuple[Atom, ...]
    add: tuple[Atom, ...]
    delete: tuple[Atom, ...]


@dataclass(frozen=True, eq=False)
class GroundAction:
    """A ground action. ``pre_pos``/``pre_neg`` hold only fluent preconditions;
    static preconditions were checked when the action was grounded."""

    name: str
    args: tuple[str, ...]
    pre_pos: tuple[Atom, ...]
    pre_neg: tuple[Atom, ...]
    add: tuple[Atom, ...]
    delete: tuple[Atom, ...]
    signature: str = ""

    def __hash__(self) -> int:
        return hash(self.signature)

    def __eq__(self, other) -> bool:
        return isinstance(other, GroundAction) and self.signature == other.signature


def _make_ground(name: str, args: tuple[str, ...], pre_pos, pre_neg, add, delete) -> GroundAction:
    sig = f"({name}{' ' if args else ''}{' '.join(args)})"
    return GroundAction(name, args, tuple(pre_pos), tuple(pre_neg), tuple(add), tuple(delete), sig)


# ----------------------------------------------------------------------------
# Parsing
# ----------------------------------------------------------------------------

def tokenize(text: str) -> list[str]:
    text = re.sub(r";.*", "", text)
    return re.findall(r"\(|\)|[^\s()]+", text.lower())


def parse_sexp(text: str):
    tokens = tokenize(text)
    pos = 0

    def parse_one():
        nonlocal pos
        if tokens[pos] != "(":
            atom = tokens[pos]
            pos += 1
            return atom
        pos += 1
        out = []
        while tokens[pos] != ")":
            out.append(parse_one())
        pos += 1
        return out

    forms = []
    while pos < len(tokens):
        forms.append(parse_one())
    return forms[0] if len(forms) == 1 else forms


def _typed_list(items: list, default_type: str = "object") -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    pending: list[str] = []
    i = 0
    while i < len(items):
        if items[i] == "-":
            typ = items[i + 1]
            if isinstance(typ, list):  # (either a b) -- not supported, fall back to object
                typ = "object"
            result.extend((x, typ) for x in pending)
            pending = []
            i += 2
        else:
            pending.append(items[i])
            i += 1
    result.extend((x, default_type) for x in pending)
    return result


def _atom(expr) -> Atom:
    if not isinstance(expr, list) or not expr or any(isinstance(x, list) for x in expr):
        raise NotImplementedError(f"Unsupported PDDL literal: {expr}")
    if expr[0] in {"=", "forall", "exists", "when", "or", "imply", "increase", "decrease"}:
        raise NotImplementedError(f"Unsupported PDDL construct: {expr[0]}")
    return tuple(expr)


def _condition(expr) -> tuple[tuple[Atom, ...], tuple[Atom, ...]]:
    if not expr:
        return (), ()
    clauses = expr[1:] if isinstance(expr, list) and expr and expr[0] == "and" else [expr]
    pos: list[Atom] = []
    neg: list[Atom] = []
    for clause in clauses:
        if isinstance(clause, list) and clause and clause[0] == "not":
            neg.append(_atom(clause[1]))
        else:
            pos.append(_atom(clause))
    return tuple(pos), tuple(neg)


@dataclass
class Domain:
    name: str
    schemas: list[ActionSchema]
    type_parent: dict[str, str]
    constants: list[tuple[str, str]]
    predicates: set[str]


def parse_domain_full(path: str | Path) -> Domain:
    root = parse_sexp(Path(path).read_text())
    domain_name = "domain"
    actions: list[ActionSchema] = []
    type_parent: dict[str, str] = {}
    constants: list[tuple[str, str]] = []
    predicates: set[str] = set()
    for item in root:
        if not isinstance(item, list) or not item:
            continue
        head = item[0]
        if head == "domain":
            domain_name = item[1]
        elif head == ":types":
            for typ, parent in _typed_list(item[1:]):
                if typ != "object":
                    type_parent[typ] = parent
        elif head == ":constants":
            constants.extend(_typed_list(item[1:]))
        elif head == ":predicates":
            predicates.update(p[0] for p in item[1:] if isinstance(p, list) and p)
        elif head == ":action":
            name = item[1]
            fields = {item[i]: item[i + 1] for i in range(2, len(item), 2)}
            params = tuple(_typed_list(fields.get(":parameters", [])))
            pre_pos, pre_neg = _condition(fields.get(":precondition", ["and"]))
            add, delete = _condition(fields.get(":effect", ["and"]))
            actions.append(ActionSchema(name, params, pre_pos, pre_neg, add, delete))
    return Domain(domain_name, actions, type_parent, constants, predicates)


def parse_domain(path: str | Path) -> tuple[str, list[ActionSchema]]:
    dom = parse_domain_full(path)
    return dom.name, dom.schemas


def parse_problem(path: str | Path):
    """Return ``(problem_name, objects_by_type, init_atoms, positive_goals)``.

    ``objects_by_type`` lists only the problem's declared objects under their
    declared type and under ``object``; ``load_task`` adds constants and
    supertypes. Negative goals are available through ``parse_problem_full``.
    """
    name, objects, init, goals, _ = parse_problem_full(path)
    by_type: dict[str, list[str]] = {}
    for obj, typ in objects:
        by_type.setdefault(typ, []).append(obj)
        by_type.setdefault("object", []).append(obj)
    return name, by_type, init, goals


def parse_problem_full(path: str | Path):
    root = parse_sexp(Path(path).read_text())
    problem_name = "problem"
    objects: list[tuple[str, str]] = []
    init: list[Atom] = []
    goals: tuple[Atom, ...] = ()
    neg_goals: tuple[Atom, ...] = ()
    for item in root:
        if not isinstance(item, list) or not item:
            continue
        if item[0] == "problem":
            problem_name = item[1]
        elif item[0] == ":objects":
            objects.extend(_typed_list(item[1:]))
        elif item[0] == ":init":
            for x in item[1:]:
                if isinstance(x, list) and x and x[0] == "=":
                    raise NotImplementedError("numeric fluents are not supported")
                init.append(_atom(x))
        elif item[0] == ":goal":
            goals, neg_goals = _condition(item[1])
    return problem_name, objects, frozenset(init), goals, neg_goals


def _substitute(atom: Atom, env: dict[str, str]) -> Atom:
    return tuple(env.get(part, part) for part in atom)


# ----------------------------------------------------------------------------
# Task
# ----------------------------------------------------------------------------

@dataclass
class _JoinStep:
    atom: Atom
    static: bool
    all_bound: bool
    bound_positions: tuple[int, ...]  # argument positions (1-based in atom) bound before this step
    index: dict | None = None  # static index: key tuple -> list of facts


@dataclass
class Task:
    domain_name: str
    problem_name: str
    objects_by_type: dict[str, list[str]]
    init: State
    goals: tuple[Atom, ...]
    schemas: tuple[ActionSchema, ...] = ()
    static_atoms: frozenset = frozenset()
    neg_goals: tuple[Atom, ...] = ()
    fluent_predicates: frozenset = frozenset()
    type_sets: dict[str, frozenset] = field(default_factory=dict)
    _plans: list = field(default_factory=list)
    _ground_cache: dict = field(default_factory=dict)
    _static_goals_ok: bool = True

    # -- public API -------------------------------------------------------
    @property
    def actions(self) -> list:  # backwards compatibility: actions are grounded lazily
        return []

    def all_atoms(self, state: State) -> frozenset:
        return state | self.static_atoms

    def is_goal(self, state: State) -> bool:
        if not self._static_goals_ok:
            return False
        for g in self.goals:
            if g[0] in self.fluent_predicates and g not in state:
                return False
        for g in self.neg_goals:
            if g in state:
                return False
        return True

    def applicable_actions(self, state: State) -> list[GroundAction]:
        by_pred: dict[str, list[Atom]] = {}
        for atom in state:
            lst = by_pred.get(atom[0])
            if lst is None:
                by_pred[atom[0]] = [atom]
            else:
                lst.append(atom)
        out: list[GroundAction] = []
        for schema, steps, pre_neg_static, pre_neg_fluent in self._plans:
            envs: list[dict[str, str]] = [{}]
            for step in steps:
                new_envs: list[dict[str, str]] = []
                if step.all_bound:
                    for env in envs:
                        ground = _substitute(step.atom, env)
                        if step.static:
                            if ground in self.static_atoms:
                                new_envs.append(env)
                        elif ground in state:
                            new_envs.append(env)
                elif step.static:
                    for env in envs:
                        key = tuple(env.get(step.atom[p], step.atom[p]) for p in step.bound_positions)
                        for fact in step.index.get(key, ()):
                            m = _match_atom(step.atom, fact, env)
                            if m is not None:
                                new_envs.append(m)
                else:
                    facts = by_pred.get(step.atom[0], ())
                    for env in envs:
                        for fact in facts:
                            m = _match_atom(step.atom, fact, env)
                            if m is not None:
                                new_envs.append(m)
                envs = new_envs
                if not envs:
                    break
            if not envs:
                continue
            for partial in envs:
                for env in _complete_envs(schema, partial, self.objects_by_type):
                    ok = True
                    for var, typ in schema.parameters:
                        if env[var] not in self.type_sets.get(typ, ()):
                            ok = False
                            break
                    if not ok:
                        continue
                    for neg in pre_neg_static:
                        if _substitute(neg, env) in self.static_atoms:
                            ok = False
                            break
                    if not ok:
                        continue
                    for neg in pre_neg_fluent:
                        if _substitute(neg, env) in state:
                            ok = False
                            break
                    if not ok:
                        continue
                    out.append(self._ground(schema, env))
        out.sort(key=lambda a: a.signature)
        # de-duplicate (possible when a schema has repeated preconditions)
        dedup: list[GroundAction] = []
        last = None
        for a in out:
            if a.signature != last:
                dedup.append(a)
                last = a.signature
        return dedup

    # -- internals --------------------------------------------------------
    def _ground(self, schema: ActionSchema, env: dict[str, str]) -> GroundAction:
        args = tuple(env[var] for var, _ in schema.parameters)
        key = (schema.name, args)
        cached = self._ground_cache.get(key)
        if cached is not None:
            return cached
        fp = self.fluent_predicates
        action = _make_ground(
            schema.name,
            args,
            [_substitute(a, env) for a in schema.pre_pos if a[0] in fp],
            [_substitute(a, env) for a in schema.pre_neg if a[0] in fp],
            [_substitute(a, env) for a in schema.add],
            [_substitute(a, env) for a in schema.delete],
        )
        if len(self._ground_cache) < 2_000_000:
            self._ground_cache[key] = action
        return action


def _match_atom(pattern: Atom, fact: Atom, env: dict[str, str]) -> dict[str, str] | None:
    if len(pattern) != len(fact) or pattern[0] != fact[0]:
        return None
    out = None
    for expected, actual in zip(pattern[1:], fact[1:]):
        if expected[0] == "?":
            bound = env.get(expected) if out is None else out.get(expected)
            if bound is None:
                if out is None:
                    out = dict(env)
                out[expected] = actual
            elif bound != actual:
                return None
        elif expected != actual:
            return None
    return env if out is None else out


def _complete_envs(schema: ActionSchema, env: dict[str, str], objects_by_type: dict[str, list[str]]) -> Iterable[dict[str, str]]:
    unbound = [(var, typ) for var, typ in schema.parameters if var not in env]
    if not unbound:
        yield env
        return
    domains = [objects_by_type.get(typ, []) for _, typ in unbound]
    for values in product(*domains):
        out = dict(env)
        out.update({var: value for (var, _), value in zip(unbound, values)})
        yield out


def _type_closure(type_parent: dict[str, str], objects: list[tuple[str, str]]) -> dict[str, list[str]]:
    by_type: dict[str, list[str]] = {"object": []}
    for obj, typ in objects:
        t = typ
        seen = set()
        while t is not None and t not in seen:
            seen.add(t)
            lst = by_type.setdefault(t, [])
            if obj not in lst:
                lst.append(obj)
            t = type_parent.get(t) if t != "object" else None
        if obj not in by_type["object"]:
            by_type["object"].append(obj)
    for typ in list(type_parent) + ["object"]:
        by_type.setdefault(typ, [])
    return {t: sorted(v) for t, v in by_type.items()}


def _build_plans(schemas, static_preds, static_atoms, init, fluent_preds):
    # selectivity statistics from the initial state
    counts: dict[str, int] = {}
    distinct: dict[tuple[str, int], set] = {}
    for atom in list(static_atoms) + list(init):
        counts[atom[0]] = counts.get(atom[0], 0) + 1
        for i, v in enumerate(atom[1:], start=1):
            distinct.setdefault((atom[0], i), set()).add(v)
    static_by_pred: dict[str, list[Atom]] = {}
    for atom in static_atoms:
        static_by_pred.setdefault(atom[0], []).append(atom)

    plans = []
    for schema in schemas:
        remaining = list(schema.pre_pos)
        bound: set[str] = set()
        steps: list[_JoinStep] = []
        while remaining:
            def estimate(atom: Atom) -> float:
                est = float(max(counts.get(atom[0], 0), 1e-3))
                for i, arg in enumerate(atom[1:], start=1):
                    if arg[0] != "?" or arg in bound:
                        est /= max(len(distinct.get((atom[0], i), ())), 1)
                return est

            best = min(remaining, key=lambda a: (estimate(a), remaining.index(a)))
            remaining.remove(best)
            bound_positions = tuple(i for i, arg in enumerate(best[1:], start=1) if arg[0] != "?" or arg in bound)
            all_bound = len(bound_positions) == len(best) - 1
            is_static = best[0] in static_preds
            step = _JoinStep(best, is_static, all_bound, bound_positions)
            if is_static and not all_bound:
                index: dict[tuple, list[Atom]] = {}
                for fact in static_by_pred.get(best[0], []):
                    if len(fact) != len(best):
                        continue
                    index.setdefault(tuple(fact[p] for p in bound_positions), []).append(fact)
                step.index = index
            steps.append(step)
            bound.update(arg for arg in best[1:] if arg[0] == "?")
        pre_neg_static = tuple(a for a in schema.pre_neg if a[0] in static_preds)
        pre_neg_fluent = tuple(a for a in schema.pre_neg if a[0] not in static_preds)
        plans.append((schema, steps, pre_neg_static, pre_neg_fluent))
    return plans


def load_task(domain_path: str | Path, problem_path: str | Path, lazy: bool = True) -> Task:
    dom = parse_domain_full(domain_path)
    problem_name, objects, init_all, goals, neg_goals = parse_problem_full(problem_path)
    objects_by_type = _type_closure(dom.type_parent, list(dom.constants) + list(objects))
    type_sets = {t: frozenset(v) for t, v in objects_by_type.items()}

    fluent_preds = set()
    for schema in dom.schemas:
        fluent_preds.update(a[0] for a in schema.add)
        fluent_preds.update(a[0] for a in schema.delete)
    all_preds = set(dom.predicates) | {a[0] for a in init_all} | {g[0] for g in goals}
    static_preds = all_preds - fluent_preds
    static_atoms = frozenset(a for a in init_all if a[0] in static_preds)
    init = frozenset(a for a in init_all if a[0] in fluent_preds)
    static_goals_ok = all(g in static_atoms for g in goals if g[0] in static_preds) and all(
        g not in static_atoms for g in neg_goals if g[0] in static_preds
    )

    task = Task(
        dom.name,
        problem_name,
        objects_by_type,
        init,
        tuple(goals),
        tuple(dom.schemas),
        static_atoms,
        tuple(neg_goals),
        frozenset(fluent_preds),
        type_sets,
    )
    task._static_goals_ok = static_goals_ok
    task._plans = _build_plans(dom.schemas, static_preds, static_atoms, init, fluent_preds)
    return task


def is_applicable(action: GroundAction, state: State) -> bool:
    return all(p in state for p in action.pre_pos) and all(n not in state for n in action.pre_neg)


def apply_action(action: GroundAction, state: State) -> State:
    if not is_applicable(action, state):
        raise ValueError(f"Action is not applicable: {action.signature}")
    next_atoms = set(state)
    next_atoms.difference_update(action.delete)
    next_atoms.update(action.add)
    return frozenset(next_atoms)


def action_from_signature(task: Task, signature: str) -> GroundAction:
    """Ground an action from its text form, checking types and static preconditions."""
    parts = signature.lower().replace("(", " ").replace(")", " ").split()
    if not parts:
        raise KeyError(f"Unknown action {signature}")
    for schema in task.schemas:
        if schema.name != parts[0] or len(schema.parameters) != len(parts) - 1:
            continue
        env = {var: value for (var, _), value in zip(schema.parameters, parts[1:])}
        for var, typ in schema.parameters:
            if env[var] not in task.type_sets.get(typ, ()):
                raise KeyError(f"Object {env[var]} is not a {typ} in action {signature}")
        for atom in schema.pre_pos:
            if atom[0] not in task.fluent_predicates and _substitute(atom, env) not in task.static_atoms:
                raise ValueError(f"Static precondition fails for {signature}")
        for atom in schema.pre_neg:
            if atom[0] not in task.fluent_predicates and _substitute(atom, env) in task.static_atoms:
                raise ValueError(f"Static precondition fails for {signature}")
        return task._ground(schema, env)
    raise KeyError(f"Unknown action {signature}")
