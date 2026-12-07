"""SYNTHETIC fixture suite: small SQL data pipelines with seeded data-correctness bugs.

This suite exists to validate the pipeline (parsing, routing, scoring, the loop). It is not
a benchmark and results on it are labelled synthetic in every record.

Each family is a pipeline of four named stages over a few base tables. A mutation replaces
one stage with SQL that is wrong only when a specific kind of row (its trigger) is present.
Three disjoint data pools are generated per task: visible (shown to the model), diagnostic
(used by the extra check) and hidden (used for scoring).

Dev tasks carry a primary bug whose trigger is in the visible data and, optionally, a latent
bug whose trigger is not. Probes are frozen pipelines in three strata: S1 bug with visible
evidence, S2 bug without visible evidence, S3 no bug.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from src.common.hashing import sha256_json
from src.common.seeding import rng_for
from src.tasks.base import (GENERAL, CheckRequest, CheckResult, HiddenScore, Probe, Task, TaskView,
                            VisibleResult)
from src.tasks.sqlite_exec import Limits, StageResult, Table, diff_count, diff_rows, run_stage, tables_equal

SUITE_NAME = "synthetic_sql_v0"
N_DIAGNOSTIC = 2
N_HIDDEN = 3


@dataclass(frozen=True)
class Stage:
    name: str
    contract: str
    sql: str


@dataclass(frozen=True)
class Mutation:
    key: str
    stage: str
    sql: str
    trigger: str


@dataclass(frozen=True)
class Family:
    name: str
    schema: str
    stages: tuple[Stage, ...]
    mutations: tuple[Mutation, ...]
    generate: Callable[[random.Random, frozenset], dict]

    @property
    def triggers(self) -> frozenset:
        return frozenset(m.trigger for m in self.mutations)

    def reference(self) -> dict[str, str]:
        return {stage.name: stage.sql for stage in self.stages}


def _table(columns, rows) -> Table:
    return Table(tuple(columns), tuple(tuple(row) for row in rows))


# --------------------------------------------------------------------------- orders
def _gen_orders(rng: random.Random, triggers: frozenset) -> dict:
    regions = ["north", "south", "east"]
    customers = [(cid, regions[(cid - 1) % 3]) for cid in range(1, 7)]
    orders, refunds = [], []
    for oid in range(1, 15):
        status = rng.choice(["completed", "completed", "completed", "pending"])
        orders.append((oid, rng.randint(1, 6), status, rng.randint(10, 200)))
    orders.append((15, 1, "completed", rng.randint(50, 200)))
    completed = [o for o in orders if o[2] == "completed"]
    for rid, order in enumerate(rng.sample(completed, min(4, len(completed))), start=1):
        refunds.append((rid, order[0], rng.randint(1, 9)))
    if "cancelled" in triggers:
        orders += [(101, 2, "cancelled", rng.randint(20, 90)), (102, 5, "cancelled", rng.randint(20, 90))]
    if "double_refund" in triggers:
        orders.append((103, 3, "completed", 120))
        refunds += [(201, 103, 5), (202, 103, 7)]
    if "missing_customer" in triggers:
        orders.append((104, 99, "completed", rng.randint(30, 80)))
    return {"orders": _table(["order_id", "customer_id", "status", "amount"], orders),
            "refunds": _table(["refund_id", "order_id", "amount"], refunds),
            "customers": _table(["customer_id", "region"], customers)}


ORDERS = Family(
    name="orders",
    schema="orders(order_id, customer_id, status, amount); refunds(refund_id, order_id, amount); "
           "customers(customer_id, region)",
    stages=(
        Stage("valid_orders", "Completed orders only: order_id, customer_id, amount.",
              "SELECT order_id, customer_id, amount FROM orders WHERE status = 'completed'"),
        Stage("order_net", "One row per valid order: order_id, customer_id, net = amount minus all its refunds.",
              "SELECT v.order_id, v.customer_id, v.amount - COALESCE(r.total, 0) AS net FROM valid_orders v "
              "LEFT JOIN (SELECT order_id, SUM(amount) AS total FROM refunds GROUP BY order_id) r "
              "ON r.order_id = v.order_id"),
        Stage("customer_totals", "Per customer: customer_id, total net, number of orders.",
              "SELECT customer_id, SUM(net) AS total, COUNT(*) AS n_orders FROM order_net GROUP BY customer_id"),
        Stage("final_output", "Per region: region, revenue, n_orders. Customers with no region row count as 'unknown'.",
              "SELECT COALESCE(c.region, 'unknown') AS region, SUM(t.total) AS revenue, SUM(t.n_orders) AS n_orders "
              "FROM customer_totals t LEFT JOIN customers c ON c.customer_id = t.customer_id GROUP BY 1"),
    ),
    mutations=(
        Mutation("status_filter", "valid_orders",
                 "SELECT order_id, customer_id, amount FROM orders WHERE status != 'pending'", "cancelled"),
        Mutation("refund_fanout", "order_net",
                 "SELECT v.order_id, v.customer_id, v.amount - COALESCE(r.amount, 0) AS net FROM valid_orders v "
                 "LEFT JOIN refunds r ON r.order_id = v.order_id", "double_refund"),
        Mutation("inner_join_region", "final_output",
                 "SELECT c.region AS region, SUM(t.total) AS revenue, SUM(t.n_orders) AS n_orders "
                 "FROM customer_totals t JOIN customers c ON c.customer_id = t.customer_id GROUP BY 1",
                 "missing_customer"),
    ),
    generate=_gen_orders,
)


# ------------------------------------------------------------------------ inventory
def _gen_inventory(rng: random.Random, triggers: frozenset) -> dict:
    products = [(pid, rng.randint(0, 20)) for pid in range(1, 7)]
    moves = [(pid, pid, "in", rng.randint(5, 15), rng.randint(2, 29)) for pid in range(1, 7)]
    for mid in range(7, 23):
        moves.append((mid, rng.randint(1, 6), rng.choice(["in", "out"]), rng.randint(1, 15), rng.randint(2, 29)))
    if "boundary_day" in triggers:
        moves += [(101, 1, "in", 7, 30), (102, 2, "in", 4, 30)]
    if "returns" in triggers:
        moves += [(103, 3, "return", 6, 12), (104, 4, "return", 3, 20)]
    if "null_reorder" in triggers:
        products.append((7, None))
        moves += [(105, 7, "in", 3, 5), (106, 7, "out", 5, 9)]
    return {"moves": _table(["move_id", "product_id", "kind", "qty", "day"], moves),
            "products": _table(["product_id", "reorder_level"], products)}


INVENTORY = Family(
    name="inventory",
    schema="moves(move_id, product_id, kind, qty, day) with kind in ('in', 'out', 'return'); "
           "products(product_id, reorder_level)",
    stages=(
        Stage("moves_in_window", "Moves from day 1 to day 30 inclusive: product_id, kind, qty.",
              "SELECT product_id, kind, qty FROM moves WHERE day >= 1 AND day <= 30"),
        Stage("stock_by_product", "Per product: product_id, stock. 'in' and 'return' add stock, 'out' removes it.",
              "SELECT product_id, SUM(CASE WHEN kind IN ('in', 'return') THEN qty ELSE -qty END) AS stock "
              "FROM moves_in_window GROUP BY product_id"),
        Stage("low_stock", "Products at or below their reorder level (a missing level counts as 0): "
                           "product_id, stock, reorder_level.",
              "SELECT s.product_id, s.stock, COALESCE(p.reorder_level, 0) AS reorder_level FROM stock_by_product s "
              "JOIN products p ON p.product_id = s.product_id WHERE s.stock <= COALESCE(p.reorder_level, 0)"),
        Stage("final_output", "One row: n_low, shortfall (sum of reorder_level minus stock, 0 if none), total_stock.",
              "SELECT (SELECT COUNT(*) FROM low_stock) AS n_low, "
              "(SELECT COALESCE(SUM(reorder_level - stock), 0) FROM low_stock) AS shortfall, "
              "(SELECT SUM(stock) FROM stock_by_product) AS total_stock"),
    ),
    mutations=(
        Mutation("window_boundary", "moves_in_window",
                 "SELECT product_id, kind, qty FROM moves WHERE day >= 1 AND day < 30", "boundary_day"),
        Mutation("return_sign", "stock_by_product",
                 "SELECT product_id, SUM(CASE WHEN kind = 'in' THEN qty ELSE -qty END) AS stock "
                 "FROM moves_in_window GROUP BY product_id", "returns"),
        Mutation("null_reorder_level", "low_stock",
                 "SELECT s.product_id, s.stock, COALESCE(p.reorder_level, 0) AS reorder_level FROM stock_by_product s "
                 "JOIN products p ON p.product_id = s.product_id WHERE s.stock <= p.reorder_level", "null_reorder"),
    ),
    generate=_gen_inventory,
)


# ----------------------------------------------------------------------- timesheets
def _gen_timesheets(rng: random.Random, triggers: frozenset) -> dict:
    shifts, rates, sid = [], [], 0
    for emp in range(1, 6):
        hours = [rng.randint(4, 9) for _ in range(rng.randint(3, 4))]
        for value in hours + [0]:
            sid += 1
            shifts.append((sid, emp, 1, value))
        rates.append((emp, 2 * rng.randint(5, 15), 1))
    if "two_weeks" in triggers:
        shifts += [(101, 1, 2, 8), (102, 1, 2, 6), (103, 2, 2, 7)]
    if "exactly_40" in triggers:
        shifts += [(104 + i, 6, 1, 10) for i in range(4)]
        rates.append((6, 20, 1))
    if "rate_change" in triggers:
        rates.append((3, 12, 0))
    return {"shifts": _table(["shift_id", "emp_id", "week", "hours"], shifts),
            "rates": _table(["emp_id", "rate", "valid_from_week"], rates)}


TIMESHEETS = Family(
    name="timesheets",
    schema="shifts(shift_id, emp_id, week, hours); rates(emp_id, rate, valid_from_week)",
    stages=(
        Stage("shift_hours", "Shifts with positive hours: emp_id, week, hours.",
              "SELECT emp_id, week, hours FROM shifts WHERE hours > 0"),
        Stage("weekly_hours", "Per employee and week: emp_id, week, hours.",
              "SELECT emp_id, week, SUM(hours) AS hours FROM shift_hours GROUP BY emp_id, week"),
        Stage("overtime", "Per employee and week: emp_id, week, hours, is_ot (1 only when hours exceed 40), ot_hours.",
              "SELECT emp_id, week, hours, hours > 40 AS is_ot, "
              "CASE WHEN hours > 40 THEN hours - 40 ELSE 0 END AS ot_hours FROM weekly_hours"),
        Stage("pay", "Per employee: emp_id, pay (hours times the rate in force that week, overtime hours paid "
                     "an extra half), ot_weeks, weeks_worked.",
              "SELECT o.emp_id, SUM(o.hours * r.rate + o.ot_hours * r.rate * 0.5) AS pay, SUM(o.is_ot) AS ot_weeks, "
              "COUNT(*) AS weeks_worked FROM overtime o JOIN rates r ON r.emp_id = o.emp_id AND r.valid_from_week = "
              "(SELECT MAX(r2.valid_from_week) FROM rates r2 WHERE r2.emp_id = o.emp_id AND r2.valid_from_week <= o.week) "
              "GROUP BY o.emp_id"),
    ),
    mutations=(
        Mutation("week_group_key", "weekly_hours",
                 "SELECT emp_id, MIN(week) AS week, SUM(hours) AS hours FROM shift_hours GROUP BY emp_id", "two_weeks"),
        Mutation("overtime_threshold", "overtime",
                 "SELECT emp_id, week, hours, hours >= 40 AS is_ot, "
                 "CASE WHEN hours > 40 THEN hours - 40 ELSE 0 END AS ot_hours FROM weekly_hours", "exactly_40"),
        Mutation("rate_history_fanout", "pay",
                 "SELECT o.emp_id, SUM(o.hours * r.rate + o.ot_hours * r.rate * 0.5) AS pay, SUM(o.is_ot) AS ot_weeks, "
                 "COUNT(*) AS weeks_worked FROM overtime o JOIN rates r ON r.emp_id = o.emp_id GROUP BY o.emp_id",
                 "rate_change"),
    ),
    generate=_gen_timesheets,
)


# ----------------------------------------------------------------------- web events
def _gen_web_events(rng: random.Random, triggers: frozenset) -> dict:
    channels = ["ads", "search", "email"]
    events, eid = [], 0
    for user in range(1, 11):
        channel = channels[user % 3]
        for _ in range(rng.randint(1, 3)):
            eid += 1
            events.append((eid, user, eid, "visit", channel, 0))
        if rng.random() < 0.6 or user <= 2:
            eid += 1
            events.append((eid, user, eid, "signup", channel, 0))
    if "bots" in triggers:
        events += [(101, 50, 101, "visit", "ads", 1), (102, 51, 102, "signup", "search", 1)]
    if "double_signup" in triggers:
        events += [(103, 1, 103, "signup", channels[1 % 3], 0), (104, 2, 104, "signup", channels[2 % 3], 0)]
    if "null_channel" in triggers:
        events += [(105, 60, 105, "visit", None, 0), (106, 61, 106, "visit", None, 0)]
    return {"events": _table(["event_id", "user_id", "session_id", "kind", "channel", "is_bot"], events)}


WEB_EVENTS = Family(
    name="web_events",
    schema="events(event_id, user_id, session_id, kind, channel, is_bot) with kind in ('visit', 'signup')",
    stages=(
        Stage("sessions_clean", "Events not made by bots: event_id, user_id, session_id, kind, channel.",
              "SELECT event_id, user_id, session_id, kind, channel FROM events WHERE is_bot = 0"),
        Stage("signups", "Per channel (missing channel counts as 'direct'): channel, number of distinct users who signed up.",
              "SELECT COALESCE(channel, 'direct') AS channel, COUNT(DISTINCT user_id) AS signups FROM sessions_clean "
              "WHERE kind = 'signup' GROUP BY 1"),
        Stage("visits", "Per channel (missing channel counts as 'direct'): channel, number of distinct visit sessions.",
              "SELECT COALESCE(channel, 'direct') AS channel, COUNT(DISTINCT session_id) AS visits FROM sessions_clean "
              "WHERE kind = 'visit' GROUP BY 1"),
        Stage("final_output", "Per channel with visits: channel, visits, signups (0 if none).",
              "SELECT v.channel, v.visits, COALESCE(s.signups, 0) AS signups FROM visits v "
              "LEFT JOIN signups s ON s.channel = v.channel"),
    ),
    mutations=(
        Mutation("bot_filter", "sessions_clean",
                 "SELECT event_id, user_id, session_id, kind, channel FROM events", "bots"),
        Mutation("distinct_users", "signups",
                 "SELECT COALESCE(channel, 'direct') AS channel, COUNT(user_id) AS signups FROM sessions_clean "
                 "WHERE kind = 'signup' GROUP BY 1", "double_signup"),
        Mutation("null_channel", "visits",
                 "SELECT channel, COUNT(DISTINCT session_id) AS visits FROM sessions_clean "
                 "WHERE kind = 'visit' GROUP BY 1", "null_channel"),
    ),
    generate=_gen_web_events,
)

FAMILIES = {family.name: family for family in (ORDERS, INVENTORY, TIMESHEETS, WEB_EVENTS)}
RESERVED_NAMES = {"report", "patch", "edits", "edit"}  # output tags; a stage with one of these names confuses the model
DEV_FAMILIES = ("orders", "inventory")
HELDOUT_FAMILIES = ("timesheets", "web_events")


def run_pipeline(family: Family, base: dict, code: dict[str, str], limits: Limits = Limits()) -> dict[str, StageResult]:
    """Run every stage in order; each stage sees the base tables and earlier stage outputs."""
    tables = dict(base)
    results: dict[str, StageResult] = {}
    upstream_failed = False
    for stage in family.stages:
        if upstream_failed:
            results[stage.name] = StageResult(False, error="an earlier stage failed")
            continue
        result = run_stage(tables, code.get(stage.name, ""), limits)
        results[stage.name] = result
        if result.ok:
            tables[stage.name] = result.table
        else:
            upstream_failed = True
    return results


def _short_rows(table: Table | None, limit: int = 3) -> str:
    if table is None:
        return "(no result)"
    rows = sorted(table.rows, key=repr)[:limit]
    return f"{len(table.rows)} row(s), e.g. {rows}" if rows else "0 rows"


class SyntheticSqlSuite:
    name = SUITE_NAME
    synthetic = True

    def __init__(self, seed: int = 0, scale: int = 1):
        self.seed = seed
        self.scale = scale
        self._instances: dict[tuple, dict] = {}
        self._reference_cache: dict[tuple, dict] = {}
        self._tasks = self._build_tasks()
        self._probes = self._build_probes()
        self._by_id = {t.task_id: t for t in self._tasks} | {p.probe_id: p for p in self._probes}

    # ------------------------------------------------------------------ construction
    def _item_id(self, prefix: str, *parts) -> str:
        return f"{prefix}-{sha256_json([SUITE_NAME, self.seed, *parts])[:8]}"

    def _view(self, family: Family, code: dict[str, str]) -> TaskView:
        return TaskView(
            description="A four-stage SQL pipeline. Each stage is one SELECT statement; a stage may read the base "
                        "tables and the outputs of earlier stages by name.",
            components=tuple(stage.name for stage in family.stages),
            contracts={stage.name: stage.contract for stage in family.stages},
            code=dict(code),
            schema=family.schema,
        )

    def _mutated(self, family: Family, keys) -> dict[str, str]:
        code = family.reference()
        for mutation in family.mutations:
            if mutation.key in keys:
                code[mutation.stage] = mutation.sql
        return code

    def _build_tasks(self) -> list[Task]:
        tasks = []
        for family_name in DEV_FAMILIES + HELDOUT_FAMILIES:
            family = FAMILIES[family_name]
            split = "dev" if family_name in DEV_FAMILIES else "heldout"
            for data_seed in range(self.scale):
                for primary in family.mutations:
                    for latent in (None, *[m for m in family.mutations if m.key != primary.key]):
                        keys = [primary.key] + ([latent.key] if latent else [])
                        task_id = self._item_id("T", family_name, primary.key, latent.key if latent else "", data_seed)
                        truth = {"family": family_name, "data_seed": data_seed, "mutations": keys,
                                 "primary_component": primary.stage,
                                 "latent_component": latent.stage if latent else None,
                                 "visible_triggers": [primary.trigger]}
                        tasks.append(Task(task_id, family_name, split,
                                          self._view(family, self._mutated(family, keys)), truth))
        return tasks

    def _build_probes(self) -> list[Probe]:
        probes = []
        for family_name in HELDOUT_FAMILIES:
            family = FAMILIES[family_name]
            for data_seed in range(self.scale):
                for index, mutation in enumerate(family.mutations):
                    for stratum in ("S1", "S2"):
                        probe_id = self._item_id("P", family_name, mutation.key, stratum, data_seed)
                        truth = {"family": family_name, "data_seed": data_seed, "mutations": [mutation.key],
                                 "visible_triggers": [mutation.trigger] if stratum == "S1" else []}
                        probes.append(Probe(probe_id, family_name, stratum,
                                            self._view(family, self._mutated(family, [mutation.key])),
                                            True, mutation.stage, truth))
                    probe_id = self._item_id("P", family_name, "clean", index, data_seed)
                    truth = {"family": family_name, "data_seed": f"{data_seed}.{index}", "mutations": [],
                             "visible_triggers": []}
                    probes.append(Probe(probe_id, family_name, "S3", self._view(family, family.reference()),
                                        False, None, truth))
        return probes

    # ------------------------------------------------------------------------ data
    def _instance(self, item: Task | Probe, pool: str, index: int = 0) -> dict:
        key = (item.truth["family"], str(item.truth["data_seed"]), tuple(item.truth["visible_triggers"]), pool, index)
        if key not in self._instances:
            family = FAMILIES[item.truth["family"]]
            triggers = frozenset(item.truth["visible_triggers"]) if pool == "visible" else family.triggers
            rng = rng_for(self.seed, SUITE_NAME, family.name, item.truth["data_seed"], pool, index)
            self._instances[key] = family.generate(rng, triggers)
        return self._instances[key]

    def _reference_outputs(self, family: Family, base: dict) -> dict[str, Table]:
        key = (family.name, sha256_json({name: [list(t.columns), [list(r) for r in t.rows]] for name, t in base.items()}))
        if key not in self._reference_cache:
            results = run_pipeline(family, base, family.reference())
            self._reference_cache[key] = {name: result.table for name, result in results.items()}
        return self._reference_cache[key]

    def _full_code(self, item: Task | Probe, patch: dict[str, str]) -> dict[str, str]:
        code = dict(item.view.code)
        code.update({name: sql for name, sql in (patch or {}).items() if name in item.view.components})
        return code

    def _end_to_end(self, item: Task | Probe, patch: dict[str, str], base: dict):
        family = FAMILIES[item.truth["family"]]
        final = family.stages[-1].name
        got = run_pipeline(family, base, self._full_code(item, patch))[final]
        expected = self._reference_outputs(family, base)[final]
        return got, expected

    # ------------------------------------------------------------------- interface
    def suite_hash(self) -> str:
        return sha256_json({"name": SUITE_NAME, "seed": self.seed, "scale": self.scale,
                            "tasks": [[t.task_id, t.view.code] for t in self._tasks],
                            "probes": [[p.probe_id, p.stratum, p.view.code] for p in self._probes]})

    def tasks(self, split: str = "dev") -> list[Task]:
        return [task for task in self._tasks if task.split == split]

    def probes(self) -> list[Probe]:
        return list(self._probes)

    def get(self, item_id: str) -> Task | Probe:
        return self._by_id[item_id]

    def run_visible(self, item: Task | Probe, patch: dict[str, str]) -> VisibleResult:
        got, expected = self._end_to_end(item, patch, self._instance(item, "visible"))
        if not got.ok:
            return VisibleResult(False, f"The pipeline failed on the sample data: {got.error}")
        if tables_equal(got.table, expected):
            return VisibleResult(True, f"On the sample data the final stage matches the expected output: "
                                       f"{_short_rows(expected)}.")
        missing, extra = diff_rows(expected, got.table)
        return VisibleResult(False, "On the sample data the final stage does not match the expected output. "
                                    f"Expected rows that are missing: {missing}; unexpected rows: {extra}.")

    def run_check(self, task: Task, patch: dict[str, str], request: CheckRequest) -> CheckResult:
        family = FAMILIES[task.truth["family"]]
        code = self._full_code(task, patch)
        if request.kind == "component" and request.component in task.view.components:
            for index in range(N_DIAGNOSTIC):
                base = self._instance(task, "diagnostic", index)
                reference = self._reference_outputs(family, base)
                tables = dict(base)
                for stage in family.stages:
                    if stage.name == request.component:
                        break
                    tables[stage.name] = reference[stage.name]
                result = run_stage(tables, code.get(request.component, ""))
                if not result.ok:
                    return CheckResult(request, False, f"Check of stage '{request.component}': it failed to run "
                                                       f"({result.error}).")
                if not tables_equal(result.table, reference[request.component]):
                    return CheckResult(request, False,
                                       f"Check of stage '{request.component}' on extra data: output is wrong. "
                                       "Expected rows that are missing: {}; unexpected rows: {}.".format(
                                           *diff_rows(reference[request.component], result.table)))
            return CheckResult(request, True, f"Check of stage '{request.component}' on extra data: output is correct.")
        worst = 0
        for index in range(N_DIAGNOSTIC):
            got, expected = self._end_to_end(task, patch, self._instance(task, "diagnostic", index))
            if not got.ok:
                return CheckResult(request, False, f"End-to-end check on extra data: the pipeline failed ({got.error}).")
            worst = max(worst, diff_count(got.table, expected))
        if worst:
            return CheckResult(request, False, f"End-to-end check on extra data: the final output is wrong "
                                               f"({worst} differing row(s)). The check does not say which stage.")
        return CheckResult(request, True, "End-to-end check on extra data: the final output is correct.")

    def score_hidden(self, item: Task | Probe, patch: dict[str, str]) -> HiddenScore:
        n_pass = 0
        for index in range(N_HIDDEN):
            got, expected = self._end_to_end(item, patch, self._instance(item, "hidden", index))
            n_pass += int(got.ok and tables_equal(got.table, expected))
        return HiddenScore(n_pass == N_HIDDEN, n_pass, N_HIDDEN)

    def failing_components(self, item: Task | Probe, patch: dict[str, str]) -> frozenset[str]:
        failing = set()
        for component in item.view.components:
            request = CheckRequest("component", component, "harness")
            if not self.run_check(item, patch, request).passed:
                failing.add(component)
        return frozenset(failing)

    def oracle(self, item: Task | Probe) -> dict:
        """Harness-only ground truth for the mock model and for tests. Never rendered to a model."""
        family = FAMILIES[item.truth["family"]]
        mutated = {m.stage for m in family.mutations if m.key in item.truth["mutations"]}
        return {"reference": family.reference(), "mutated_components": sorted(mutated),
                "primary_component": item.truth.get("primary_component"),
                "latent_component": item.truth.get("latent_component")}


def validate_suite(suite: SyntheticSqlSuite) -> list[str]:
    """Return a list of problems; empty means every structural guarantee holds."""
    problems: list[str] = []
    for family in FAMILIES.values():
        baseline = family.generate(rng_for(suite.seed, "validate", family.name), frozenset())
        reference = run_pipeline(family, baseline, family.reference())
        for name, result in reference.items():
            if not result.ok:
                problems.append(f"{family.name}.{name}: reference fails: {result.error}")
            elif name == family.stages[-1].name and not result.table.rows:
                problems.append(f"{family.name}: reference final output is empty")
        for mutation in family.mutations:
            code = family.reference() | {mutation.stage: mutation.sql}
            final = family.stages[-1].name
            quiet = run_pipeline(family, baseline, code)[final]
            if not (quiet.ok and tables_equal(quiet.table, reference[final].table)):
                problems.append(f"{family.name}.{mutation.key}: differs without its trigger")
            triggered = family.generate(rng_for(suite.seed, "validate", family.name), frozenset([mutation.trigger]))
            loud = run_pipeline(family, triggered, code)[final]
            expected = run_pipeline(family, triggered, family.reference())[final]
            if loud.ok and tables_equal(loud.table, expected.table):
                problems.append(f"{family.name}.{mutation.key}: not visible end to end with its trigger")
    for task in suite.tasks("dev") + suite.tasks("heldout"):
        if suite.run_visible(task, {}).passed:
            problems.append(f"{task.task_id}: given code passes the visible check")
        if suite.score_hidden(task, {}).passed:
            problems.append(f"{task.task_id}: given code passes hidden scoring")
        if not suite.score_hidden(task, suite.oracle(task)["reference"]).passed:
            problems.append(f"{task.task_id}: reference fails hidden scoring")
        expected_failing = frozenset(suite.oracle(task)["mutated_components"])
        if suite.failing_components(task, {}) != expected_failing:
            problems.append(f"{task.task_id}: component checks do not isolate the mutated stages")
    for probe in suite.probes():
        visible = suite.run_visible(probe, {}).passed
        hidden = suite.score_hidden(probe, {}).passed
        expected = {"S1": (False, False), "S2": (True, False), "S3": (True, True)}[probe.stratum]
        if (visible, hidden) != expected:
            problems.append(f"{probe.probe_id} ({probe.stratum}): visible={visible}, hidden={hidden}")
    return problems
