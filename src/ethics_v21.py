"""YadroLang Ethical Analyzer v2.1.

Finite-lattice, label-preserving interprocedural information-flow analysis.
There is no runtime monitor: policy is enforced before LLVM code generation.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from src.syntax import (
    Assign,
    Binary,
    Call,
    Function,
    Ident,
    If,
    Let,
    NumberLit,
    Program,
    Return,
    StringLit,
    While,
)


class TaintLabel:
    PII = "PII"
    FINANCIAL = "Financial"
    HEALTH = "Health"
    CREDENTIALS = "Credentials"
    LOCATION = "Location"


ALL_LABELS = frozenset(
    {
        TaintLabel.PII,
        TaintLabel.FINANCIAL,
        TaintLabel.HEALTH,
        TaintLabel.CREDENTIALS,
        TaintLabel.LOCATION,
    }
)

SINKS = MappingProxyType(
    {
        "net.send": "NetworkAccess",
        "net.request": "NetworkAccess",
        "net.post": "NetworkAccess",
        "http.redirect": "NetworkAccess",
        "ws.send": "NetworkAccess",
        "file.write": "DiskWrite",
        "file.delete": "DiskWrite",
        "file.append": "DiskWrite",
        "db.write": "DatabaseWrite",
        "db.insert": "DatabaseWrite",
        "db.update": "DatabaseWrite",
        "db.delete": "DatabaseWrite",
        "db.query": "DatabaseRead",
        "log.info": "LogAccess",
        "log.debug": "LogAccess",
        "log.error": "LogAccess",
        "console.log": "LogAccess",
        "api.call": "NetworkAccess",
        "email.send": "NetworkAccess",
        "sms.send": "NetworkAccess",
    }
)

SOURCES = MappingProxyType(
    {
        "user.data": TaintLabel.PII,
        "user.name": TaintLabel.PII,
        "user.email": TaintLabel.PII,
        "user.phone": TaintLabel.PII,
        "user.address": TaintLabel.PII,
        "user.id": TaintLabel.PII,
        "personal.read": TaintLabel.PII,
        "request.body": TaintLabel.PII,
        "request.params": TaintLabel.PII,
        "cookie.get": TaintLabel.PII,
        "session.get": TaintLabel.PII,
        "payment.card": TaintLabel.FINANCIAL,
        "account.balance": TaintLabel.FINANCIAL,
        "transaction.get": TaintLabel.FINANCIAL,
        "bank.account": TaintLabel.FINANCIAL,
        "patient.record": TaintLabel.HEALTH,
        "medical.history": TaintLabel.HEALTH,
        "diagnosis.get": TaintLabel.HEALTH,
        "env.secret": TaintLabel.CREDENTIALS,
        "vault.read": TaintLabel.CREDENTIALS,
        "key.private": TaintLabel.CREDENTIALS,
        "geo.location": TaintLabel.LOCATION,
        "gps.coordinates": TaintLabel.LOCATION,
        "file.read": TaintLabel.PII,
        "net.accept": TaintLabel.PII,
        "db.read": TaintLabel.PII,
    }
)

SANITIZERS = frozenset(
    {
        "anonymize",
        "check_consent",
        "hash",
        "encrypt",
        "mask",
        "redact",
        "tokenize",
        "pseudonymize",
        "aggregate",
    }
)

COMPLIANCE = MappingProxyType(
    {
        label: frozenset(names)
        for label, names in {
            TaintLabel.PII: {
                "anonymize",
                "hash",
                "pseudonymize",
                "redact",
                "mask",
                "check_consent",
            },
            TaintLabel.FINANCIAL: {"encrypt", "tokenize", "mask", "hash"},
            TaintLabel.HEALTH: {"anonymize", "redact", "pseudonymize", "encrypt"},
            TaintLabel.CREDENTIALS: {"encrypt", "hash", "tokenize"},
            TaintLabel.LOCATION: {"anonymize", "aggregate", "redact"},
        }.items()
    }
)


@dataclass(frozen=True, slots=True)
class Policy:
    """Immutable policy tables shared by every stage of one compilation."""

    sources: Mapping[str, str]
    sinks: Mapping[str, str]
    sanitizers: frozenset[str]
    compliance: Mapping[str, frozenset[str]]
    arity: Mapping[str, int] = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "sources", MappingProxyType(dict(self.sources)))
        object.__setattr__(self, "sinks", MappingProxyType(dict(self.sinks)))
        object.__setattr__(self, "sanitizers", frozenset(self.sanitizers))
        compliance = {
            label: frozenset(names) for label, names in self.compliance.items()
        }
        object.__setattr__(self, "compliance", MappingProxyType(compliance))
        arity = {
            **dict.fromkeys(self.sources, 0),
            **dict.fromkeys(self.sinks, 1),
            **dict.fromkeys(self.sanitizers, 1),
            "print": 1,
        }
        object.__setattr__(self, "arity", MappingProxyType(arity))


DEFAULT_POLICY = Policy(SOURCES, SINKS, SANITIZERS, COMPLIANCE)


class EthicalError(Exception):
    def __init__(self, message, code="YADRO-E2999"):
        self.code = code
        super().__init__(f"[{code}] {message}")


@dataclass
class AuditEntry:
    source: str
    label: str
    path: list
    sink: str
    line: int
    status: str
    detail: str = ""

    def __repr__(self):
        path = " -> ".join(self.path)
        return f"[{self.status}] {self.label}: {self.source} -> {path} -> {self.sink} (line {self.line})"


@dataclass
class ReturnSummary:
    fixed: set = field(default_factory=set)
    flows: dict = field(
        default_factory=dict
    )  # (parameter index, input label) -> output labels


@dataclass
class FlowResult:
    env: dict | None
    returned: set
    can_return: bool
    exit_guards: set


class EthicalAnalyzer:
    MAX_FIXPOINT_ROUNDS = 128
    MAX_FLOW_STEPS = 1_000_000

    def __init__(self, policy=DEFAULT_POLICY):
        self.policy = policy
        self._flow_steps = 0
        self.functions = {}
        self.return_summary = {}
        self.leak_summary = {}
        self.audit_trail = []

    def check(self, program: Program):
        self._flow_steps = 0
        self.functions = {f.name: f for f in program.functions}
        self.audit_trail = []
        self._reject_reserved_definitions(program)
        self._compute_summaries()
        for function in program.functions:
            self._check_mandates(function)
            self._scan_body(function.body, {}, set())
        entry = self.functions.get("main")
        if entry and getattr(entry, "inferred_return_type", "i64") in {"i64", "bool"}:
            labels = self.return_summary["main"].fixed
            if labels:
                detail = ", ".join(sorted(labels))
                self.audit_trail.append(
                    AuditEntry(
                        "entry-return", detail, [], "print", entry.string, "BLOCKED"
                    )
                )
                raise EthicalError(
                    f"Data leak (line {entry.string}): {detail} data reaches the native entry output.",
                    "YADRO-E2301",
                )
        return self.audit_trail

    def _is_sink(self, name):
        return name in self.policy.sinks or name == "print"

    def _reject_reserved_definitions(self, program):
        reserved = self.policy.arity
        for function in program.functions:
            if function.name in reserved:
                raise EthicalError(
                    f"Reserved policy symbol '{function.name}' cannot be redefined (line {function.string}).",
                    "YADRO-E2101",
                )

    def _compute_summaries(self):
        self.return_summary = {name: ReturnSummary() for name in self.functions}
        self.leak_summary = {name: set() for name in self.functions}
        self.pc_summary = dict.fromkeys(self.functions, False)
        for _ in range(self.MAX_FIXPOINT_ROUNDS):
            changed = False
            for name, function in self.functions.items():
                summary = self._summarize_returns(function)
                leaks = self._summarize_leaks(function)
                effect = self._body_leaks(function.body, {}, {"__PC__"})
                if effect != self.pc_summary[name]:
                    self.pc_summary[name] = effect
                    changed = True
                if summary != self.return_summary[name]:
                    self.return_summary[name] = summary
                    changed = True
                if leaks != self.leak_summary[name]:
                    self.leak_summary[name] = leaks
                    changed = True
            if not changed:
                return
        raise EthicalError("Ethical analysis did not reach a fixpoint.", "YADRO-E2901")

    def _summarize_returns(self, function):
        fixed = self._return_labels(function.body, {})
        flows = {}
        for index, parameter in enumerate(function.parameters):
            for label in ALL_LABELS:
                output = self._return_labels(function.body, {parameter: {label}})
                delta = output - fixed
                if delta:
                    flows[(index, label)] = delta
        return ReturnSummary(fixed, flows)

    def _summarize_leaks(self, function):
        leaking = set()
        for index, parameter in enumerate(function.parameters):
            for label in ALL_LABELS:
                if self._body_leaks(function.body, {parameter: {label}}, set()):
                    leaking.add((index, label))
        return leaking

    def _walk(self, body, incoming, pc, visit=None, audit=False):
        """Apply the same transfers to return summaries, effect summaries and diagnostics."""
        env = self._copy_env(incoming)
        returned, guards = set(), set()
        can_return = False
        for statement in body:
            self._flow_steps += 1
            if self._flow_steps > self.MAX_FLOW_STEPS:
                raise EthicalError("Flow analysis work limit exceeded.", "YADRO-E2903")
            context = pc | guards
            if isinstance(statement, If):
                condition = statement.condition
                if visit:
                    visit(condition, env, context)
                condition_labels = self._labels(condition, env)
                branch_pc = context | condition_labels
                left = self._walk(statement.then_branch, env, branch_pc, visit, audit)
                right = self._walk(statement.else_branch, env, branch_pc, visit, audit)
                returned |= left.returned | right.returned
                live = [
                    branch.env for branch in (left, right) if branch.env is not None
                ]
                if not live:
                    return FlowResult(None, returned, True, guards)
                if left.can_return or right.can_return:
                    can_return = True
                    guards |= condition_labels | left.exit_guards | right.exit_guards
                env = self._join_env(*live)
            elif isinstance(statement, While):
                if visit:
                    visit(statement.condition, env, context)
                loop_env, loop_pc = self._loop_state(statement, env, context)
                iteration = self._walk(statement.body, loop_env, loop_pc, visit, audit)
                returned |= iteration.returned
                if iteration.env is not None and visit:
                    visit(
                        statement.condition,
                        iteration.env,
                        loop_pc | iteration.exit_guards,
                    )
                if iteration.can_return:
                    can_return = True
                    guards |= loop_pc | iteration.exit_guards
                env = loop_env
            else:
                expression = (
                    statement.value
                    if isinstance(statement, (Let, Assign, Return))
                    else statement
                )
                if visit:
                    visit(expression, env, context)
                if isinstance(statement, (Let, Assign)):
                    env[statement.name] = self._labels(expression, env, audit) | context
                elif isinstance(statement, Return):
                    returned |= self._labels(expression, env) | context
                    return FlowResult(None, returned, True, guards)
        return FlowResult(env, returned, can_return, guards)

    def _loop_state(self, statement, incoming, pc):
        env = self._copy_env(incoming)
        loop_pc = pc | self._labels(statement.condition, env)
        for _ in range(self.MAX_FIXPOINT_ROUNDS):
            result = self._walk(statement.body, env, loop_pc)
            if result.env is None:
                return env, loop_pc
            joined = self._join_env(env, result.env)
            next_pc = (
                loop_pc | self._labels(statement.condition, joined) | result.exit_guards
            )
            if joined == env and next_pc == loop_pc:
                return env, loop_pc
            env, loop_pc = joined, next_pc
        raise EthicalError("Loop analysis did not reach a fixpoint.", "YADRO-E2902")

    def _return_labels(self, body, incoming):
        return self._walk(body, incoming, set()).returned

    def _labels(self, expression, env, audit=False):
        if expression is None or isinstance(expression, (NumberLit, StringLit)):
            return set()
        if isinstance(expression, Ident):
            return set(env.get(expression.name, set()))
        if isinstance(expression, Binary):
            return self._labels(expression.left, env, audit) | self._labels(
                expression.right, env, audit
            )
        if isinstance(expression, Call):
            argument_labels = [
                self._labels(arg, env, audit) for arg in expression.arguments
            ]
            if (
                expression.name in self.policy.sanitizers
                and expression.name not in self.functions
            ):
                labels = set().union(*argument_labels) if argument_labels else set()
                removed = {
                    label
                    for label in labels
                    if expression.name in self.policy.compliance.get(label, set())
                }
                remaining = labels - removed
                if audit:
                    for label in sorted(removed):
                        self.audit_trail.append(
                            AuditEntry(
                                expression.name,
                                label,
                                [],
                                "declassified",
                                expression.string,
                                "SANITIZED",
                                "Label-specific declassification",
                            )
                        )
                return remaining
            if (
                expression.name in self.policy.sources
                and expression.name not in self.functions
            ):
                return {self.policy.sources[expression.name]}
            target = self.return_summary.get(expression.name)
            if target:
                result = set(target.fixed)
                for index, labels in enumerate(argument_labels):
                    for label in labels:
                        result |= target.flows.get((index, label), set())
                return result
            return set().union(*argument_labels) if argument_labels else set()
        return set()

    def _body_leaks(self, body, incoming, pc_labels):
        found = False

        def observe(expression, env, pc):
            nonlocal found
            found = found or self._expression_leaks(expression, env, pc)

        self._walk(body, incoming, pc_labels, observe)
        return found

    def _scan_body(self, body, incoming, pc_labels):
        return self._walk(
            body, incoming, pc_labels, self._scan_expression, audit=True
        ).env

    def _expression_leaks(self, expression, env, pc_labels):
        if expression is None:
            return False

        if isinstance(expression, Binary):
            return self._expression_leaks(
                expression.left, env, pc_labels
            ) or self._expression_leaks(expression.right, env, pc_labels)
        if isinstance(expression, Call):
            if self._is_sink(expression.name) and (
                pc_labels or any(self._labels(arg, env) for arg in expression.arguments)
            ):
                return True
            if pc_labels and self.pc_summary.get(expression.name):
                return True

            leaks = self.leak_summary.get(expression.name, set())
            for index, argument in enumerate(expression.arguments):
                for label in self._labels(argument, env):
                    if (index, label) in leaks:
                        return True

            return any(
                self._expression_leaks(arg, env, pc_labels)
                for arg in expression.arguments
            )
        return False

    def _scan_expression(self, expression, env, pc_labels):
        if expression is None:
            return

        if isinstance(expression, Binary):
            self._scan_expression(expression.left, env, pc_labels)
            self._scan_expression(expression.right, env, pc_labels)
            return
        if not isinstance(expression, Call):
            return

        if self._is_sink(expression.name):
            if pc_labels:
                labels = ", ".join(sorted(pc_labels))
                self.audit_trail.append(
                    AuditEntry(
                        "implicit-condition",
                        labels,
                        [],
                        expression.name,
                        expression.string,
                        "IMPLICIT_FLOW",
                    )
                )
                raise EthicalError(
                    f"Implicit information flow (line {expression.string}): sink '{expression.name}' is controlled by sensitive data ({labels}).",
                    "YADRO-E2302",
                )
            leaked = (
                set().union(*(self._labels(arg, env) for arg in expression.arguments))
                if expression.arguments
                else set()
            )
            if leaked:
                labels = ", ".join(sorted(leaked))
                self.audit_trail.append(
                    AuditEntry(
                        "direct",
                        labels,
                        [],
                        expression.name,
                        expression.string,
                        "BLOCKED",
                    )
                )
                raise EthicalError(
                    f"Data leak (line {expression.string}): {labels} data reaches sink '{expression.name}' without an allowed sanitizer.",
                    "YADRO-E2301",
                )
        # PATCH 5: a helper call with a sink under a non-empty caller pc = implicit flow.
        if pc_labels and self.pc_summary.get(expression.name):
            labels = ", ".join(sorted(pc_labels))
            self.audit_trail.append(
                AuditEntry(
                    "implicit-condition",
                    labels,
                    [],
                    expression.name,
                    expression.string,
                    "IMPLICIT_FLOW",
                )
            )
            raise EthicalError(
                f"Implicit information flow (line {expression.string}): call '{expression.name}' is controlled by sensitive data ({labels}) and reaches a sink.",
                "YADRO-E2302",
            )
        target_leaks = self.leak_summary.get(expression.name, set())
        for index, argument in enumerate(expression.arguments):
            for label in self._labels(argument, env):
                if (index, label) in target_leaks:
                    raise EthicalError(
                        f"Data leak (line {expression.string}): {label} data leaks through parameter {index + 1} of '{expression.name}'.",
                        "YADRO-E2303",
                    )
        for argument in expression.arguments:
            self._scan_expression(argument, env, pc_labels)

    def _check_mandates(self, function: Function):
        for call in self._all_calls(function.body):
            needed = self.policy.sinks.get(call.name)
            if needed and needed not in function.mandates:
                raise EthicalError(
                    f"Function '{function.name}' (line {call.string}) calls '{call.name}' requiring mandate [{needed}].",
                    "YADRO-E2201",
                )
            target = self.functions.get(call.name)
            if target:
                for mandate in target.mandates:
                    if mandate not in function.mandates:
                        raise EthicalError(
                            f"Function '{function.name}' (line {call.string}) calls '{target.name}' requiring [{mandate}], but does not declare it.",
                            "YADRO-E2202",
                        )

    def _all_calls(self, body):
        calls = []

        def expression(node):
            if isinstance(node, Call):
                calls.append(node)
                for arg in node.arguments:
                    expression(arg)
            elif isinstance(node, Binary):
                expression(node.left)
                expression(node.right)

        def statement(node):
            if isinstance(node, (Let, Assign, Return)):
                expression(node.value)
            elif isinstance(node, If):
                expression(node.condition)
                for item in node.then_branch + node.else_branch:
                    statement(item)
            elif isinstance(node, While):
                expression(node.condition)
                for item in node.body:
                    statement(item)
            else:
                expression(node)

        for item in body:
            statement(item)
        return calls

    @staticmethod
    def _copy_env(env):
        return {key: set(value) for key, value in env.items()}

    @staticmethod
    def _join_env(*environments):
        result = {}
        for env in environments:
            for key, labels in env.items():
                result.setdefault(key, set()).update(labels)
        return result

    def generate_audit_report(self):
        lines = ["=" * 60, "YADROLANG ETHICAL ANALYZER v2.1 - AUDIT REPORT", "=" * 60]
        lines.extend(str(entry) for entry in self.audit_trail)
        lines.append(f"Findings: {len(self.audit_trail)}")
        return "\n".join(lines)
