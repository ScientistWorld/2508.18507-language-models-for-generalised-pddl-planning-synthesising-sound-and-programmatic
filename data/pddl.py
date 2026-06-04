from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
import re
from typing import Iterable


Atom = tuple[str, ...]
State = frozenset[Atom]


@dataclass(frozen=True)
class ActionSchema:
    name: str
    parameters: tuple[tuple[str, str], ...]
    pre_pos: tuple[Atom, ...]
    pre_neg: tuple[Atom, ...]
    add: tuple[Atom, ...]
    delete: tuple[Atom, ...]


@dataclass(frozen=True)
class GroundAction:
    name: str
    args: tuple[str, ...]
    pre_pos: tuple[Atom, ...]
    pre_neg: tuple[Atom, ...]
    add: tuple[Atom, ...]
    delete: tuple[Atom, ...]

    @property
    def signature(self) -> str:
        return f"({self.name} {' '.join(self.args)})"


@dataclass
class Task:
    domain_name: str
    problem_name: str
    objects_by_type: dict[str, list[str]]
    init: State
    goals: tuple[Atom, ...]
    actions: list[GroundAction]
    schemas: tuple[ActionSchema, ...] = ()
    actions_by_signature: dict[str, GroundAction] = field(default_factory=dict)
    actions_by_positive_precondition: dict[Atom, tuple[GroundAction, ...]] = field(default_factory=dict)
    always_candidate_actions: tuple[GroundAction, ...] = ()

    def applicable_actions(self, state: State) -> list[GroundAction]:
        if self.schemas and not self.actions:
            return lazy_applicable_actions(self, state)
        if not self.actions_by_positive_precondition:
            return [a for a in self.actions if is_applicable(a, state)]
        candidates = list(self.always_candidate_actions)
        seen = {action.signature for action in candidates}
        for atom in state:
            for action in self.actions_by_positive_precondition.get(atom, ()):
                if action.signature not in seen:
                    seen.add(action.signature)
                    candidates.append(action)
        return [a for a in candidates if is_applicable(a, state)]

    def is_goal(self, state: State) -> bool:
        return all(g in state for g in self.goals)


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


def _typed_list(items: list[str], default_type: str = "object") -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    pending: list[str] = []
    i = 0
    while i < len(items):
        if items[i] == "-":
            typ = items[i + 1]
            result.extend((x, typ) for x in pending)
            pending = []
            i += 2
        else:
            pending.append(items[i])
            i += 1
    result.extend((x, default_type) for x in pending)
    return result


def _atom(expr) -> Atom:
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


def _effect(expr) -> tuple[tuple[Atom, ...], tuple[Atom, ...]]:
    pos, neg = _condition(expr)
    return pos, neg


def parse_domain(path: str | Path) -> tuple[str, list[ActionSchema]]:
    root = parse_sexp(Path(path).read_text())
    domain_name = "domain"
    actions: list[ActionSchema] = []
    for item in root:
        if isinstance(item, list) and item[:1] == ["domain"]:
            domain_name = item[1]
        if isinstance(item, list) and item[:1] == [":action"]:
            name = item[1]
            fields = {item[i]: item[i + 1] for i in range(2, len(item), 2)}
            params = tuple(_typed_list(fields.get(":parameters", [])))
            pre_pos, pre_neg = _condition(fields.get(":precondition", ["and"]))
            add, delete = _effect(fields.get(":effect", ["and"]))
            actions.append(ActionSchema(name, params, pre_pos, pre_neg, add, delete))
    return domain_name, actions


def parse_problem(path: str | Path) -> tuple[str, dict[str, list[str]], State, tuple[Atom, ...]]:
    root = parse_sexp(Path(path).read_text())
    problem_name = "problem"
    objects_by_type: dict[str, list[str]] = {}
    init: list[Atom] = []
    goals: tuple[Atom, ...] = ()
    for item in root:
        if isinstance(item, list) and item[:1] == ["problem"]:
            problem_name = item[1]
        elif isinstance(item, list) and item[:1] == [":objects"]:
            for obj, typ in _typed_list(item[1:]):
                objects_by_type.setdefault(typ, []).append(obj)
                objects_by_type.setdefault("object", []).append(obj)
        elif isinstance(item, list) and item[:1] == [":init"]:
            init.extend(_atom(x) for x in item[1:])
        elif isinstance(item, list) and item[:1] == [":goal"]:
            goals, _ = _condition(item[1])
    return problem_name, objects_by_type, frozenset(init), goals


def _substitute(atom: Atom, env: dict[str, str]) -> Atom:
    return tuple(env.get(part, part) for part in atom)


def ground_actions(schemas: Iterable[ActionSchema], objects_by_type: dict[str, list[str]]) -> list[GroundAction]:
    grounded: list[GroundAction] = []
    for schema in schemas:
        domains = [objects_by_type.get(typ, []) for _, typ in schema.parameters]
        for values in product(*domains):
            env = {var: val for (var, _), val in zip(schema.parameters, values)}
            grounded.append(
                GroundAction(
                    schema.name,
                    tuple(values),
                    tuple(_substitute(a, env) for a in schema.pre_pos),
                    tuple(_substitute(a, env) for a in schema.pre_neg),
                    tuple(_substitute(a, env) for a in schema.add),
                    tuple(_substitute(a, env) for a in schema.delete),
                )
            )
    return grounded


def load_task(domain_path: str | Path, problem_path: str | Path, lazy: bool = True) -> Task:
    domain_name, schemas = parse_domain(domain_path)
    problem_name, objects_by_type, init, goals = parse_problem(problem_path)
    if lazy:
        return Task(domain_name, problem_name, objects_by_type, init, goals, [], tuple(schemas))
    actions = ground_actions(schemas, objects_by_type)
    by_signature = {action.signature: action for action in actions}
    precondition_index: dict[Atom, list[GroundAction]] = {}
    always_candidate_actions: list[GroundAction] = []
    for action in actions:
        if action.pre_pos:
            for atom in action.pre_pos:
                precondition_index.setdefault(atom, []).append(action)
        else:
            always_candidate_actions.append(action)
    return Task(
        domain_name,
        problem_name,
        objects_by_type,
        init,
        goals,
        actions,
        (),
        by_signature,
        {atom: tuple(indexed) for atom, indexed in precondition_index.items()},
        tuple(always_candidate_actions),
    )


def _match_atom(pattern: Atom, fact: Atom, env: dict[str, str]) -> dict[str, str] | None:
    if len(pattern) != len(fact) or pattern[0] != fact[0]:
        return None
    out = dict(env)
    for expected, actual in zip(pattern[1:], fact[1:]):
        if expected.startswith("?"):
            bound = out.get(expected)
            if bound is not None and bound != actual:
                return None
            out[expected] = actual
        elif expected != actual:
            return None
    return out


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


def _ground_schema(schema: ActionSchema, env: dict[str, str]) -> GroundAction:
    args = tuple(env[var] for var, _ in schema.parameters)
    return GroundAction(
        schema.name,
        args,
        tuple(_substitute(a, env) for a in schema.pre_pos),
        tuple(_substitute(a, env) for a in schema.pre_neg),
        tuple(_substitute(a, env) for a in schema.add),
        tuple(_substitute(a, env) for a in schema.delete),
    )


def lazy_applicable_actions(task: Task, state: State) -> list[GroundAction]:
    facts_by_predicate: dict[str, list[Atom]] = {}
    for atom in state:
        facts_by_predicate.setdefault(atom[0], []).append(atom)

    applicable: list[GroundAction] = []
    seen: set[str] = set()
    for schema in task.schemas:
        envs = [{}]
        for precondition in schema.pre_pos:
            matched_envs: list[dict[str, str]] = []
            for env in envs:
                for fact in facts_by_predicate.get(precondition[0], []):
                    matched = _match_atom(precondition, fact, env)
                    if matched is not None:
                        matched_envs.append(matched)
            envs = matched_envs
            if not envs:
                break
        for partial_env in envs:
            for env in _complete_envs(schema, partial_env, task.objects_by_type):
                action = _ground_schema(schema, env)
                if action.signature not in seen and is_applicable(action, state):
                    seen.add(action.signature)
                    applicable.append(action)
    return applicable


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
    normalized = " ".join(signature.lower().replace("(", " ( ").replace(")", " ) ").split())
    normalized = normalized.replace("( ", "(").replace(" )", ")")
    if task.actions_by_signature:
        try:
            return task.actions_by_signature[normalized]
        except KeyError as exc:
            raise KeyError(f"Unknown action {signature}") from exc
    parts = normalized.strip("()").split()
    if not parts:
        raise KeyError(f"Unknown action {signature}")
    for schema in task.schemas:
        if schema.name != parts[0] or len(schema.parameters) != len(parts) - 1:
            continue
        env = {var: value for (var, _), value in zip(schema.parameters, parts[1:])}
        for var, typ in schema.parameters:
            if env[var] not in task.objects_by_type.get(typ, []):
                raise KeyError(f"Object {env[var]} is not a {typ} in action {signature}")
        return _ground_schema(schema, env)
    raise KeyError(f"Unknown action {signature}")
