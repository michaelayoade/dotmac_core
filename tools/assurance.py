"""Check Kernel delivery records without granting or changing acceptance."""

import ast
import re
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = ("Accepted", "Reopened", "Review", "Red", "Assigned", "Blocked", "Open")
ROW = re.compile(r"K\d{2}(?:\.\d+)?[a-z]?")
HEADER = "| ID | After | Deliverable | Must succeed | Must refuse or contain | State |"
SEPARATOR = "|---|---|---|---|---|---|"
DEFECT_COLUMNS = 9
BASE = "K05"
END = "K19e"
# The row that owns each module: the row that introduced the file. An earlier row
# only where the commit or defect beside the entry shows that the code was moved out
# of that row, repairs it or was written for it too. An independent reader checks
# every change of an entry.
OWNERS = {
    "dotmac_core": BASE,
    "dotmac_core.boolean_field": BASE,
    "dotmac_core.choice_field": BASE,
    "dotmac_core.date_field": BASE,
    "dotmac_core.datetime_field": BASE,
    "dotmac_core.decimal_field": BASE,
    "dotmac_core.declared": BASE,
    "dotmac_core.fields": BASE,
    "dotmac_core.integer_field": BASE,
    "dotmac_core.nullable": BASE,
    "dotmac_core.record": BASE,
    "dotmac_core.same": BASE,  # 1756a78, D-010: repair of K05
    "dotmac_core.schema": BASE,
    "dotmac_core.text_field": BASE,
    "dotmac_core.unchangeable": BASE,  # 9d680c8: out of choice_field and schema
    "dotmac_core.uuid_field": BASE,
    "dotmac_core.values": BASE,
    "dotmac_core.conformance": "K05.1c",
    "dotmac_core.kinds": "K05.1c",
    "dotmac_core.doctype": "K06a",
    "dotmac_core.snapshot": "K06b",
    "dotmac_core.description": "K06c",
    "dotmac_core.link": "K07a",
    "dotmac_core.structure": "K07b",
    "dotmac_core.graph": "K08b",
    "dotmac_core.registry": "K08a",
    "dotmac_core._asking": "K11a",  # c1a040c: out of actor
    "dotmac_core._unpicklable": "K11a",  # 1258613, D-060: for K11a and K11b
    "dotmac_core.actor": "K11a",
    "dotmac_core.context": "K11b",
    "dotmac_core.lifecycle": "K15a",
    "dotmac_core.module": "K19a",
    "dotmac_core.assembly": "K19a",
}


@dataclass(frozen=True)
class Entry:
    """One queue row. Only its final cell declares current state."""

    name: str
    after: tuple[str, ...]
    state: str
    detail: str


def require(*, condition: bool, message: str) -> None:
    """Fail closed, including under optimised Python."""
    if not condition:
        raise ValueError(message)


def entries(text: str) -> Iterator[Entry]:
    """Read the six-column tables, refusing broken or unrecognised rows."""
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|") or line in {HEADER, SEPARATOR}:
            continue
        fields = [part.strip() for part in line.split("|")[1:-1]]
        where = f"WORK.md:{number} malformed row"
        require(
            condition=line.endswith("|")
            and len(fields) == HEADER.count("|") - 1
            and all(fields),
            message=where,
        )
        name, parents, _, _, _, detail = fields
        require(
            condition=ROW.fullmatch(name) is not None and name != BASE, message=where
        )
        after = tuple(item.strip() for item in parents.split(","))
        require(condition=len(set(after)) == len(after), message=where)
        state = detail.partition(",")[0]
        if detail.startswith(("[Accepted]", "Accepted")):
            state = "Accepted"
        require(condition=state in STATES, message=f"{name}: unknown state")
        yield Entry(name, after, state, detail)


def verify_evidence(plan: Path, row: Entry, defects: set[str]) -> None:
    """Match the evidence to its own row, including historical reopening links."""
    name = row.name
    target = f"(evidence/{name}.md)"
    problem = f"{name}: missing or mismatched evidence"
    if row.state == "Reopened":
        identifiers = [
            m[1] for m in re.finditer(r"\[(D-\d+)\]\(DEFECTS\.md\)", row.detail)
        ]
        require(
            condition=bool(identifiers) and set(identifiers) <= defects,
            message=f"{name}: unresolved defect reference",
        )
        require(condition=f"[accepted]{target}" in row.detail, message=problem)
    elif row.state == "Accepted":
        require(condition=row.detail == f"[Accepted]{target}", message=problem)
    else:
        return
    proof = (plan / "evidence" / f"{name}.md").read_text(encoding="utf-8")
    require(condition=proof.startswith(f"# {name} · Evidence\n"), message=problem)
    for pattern in (
        r"^\| Decision \| accepted locally\b",
        r"^\| [^|\n]*[Aa]ccepted (?:candidate|text) \| [^|\n]*`[a-f0-9]{7,40}`",
        r"^\| [^|\n]*independent reviewers? \| \S[^|\n]*\|",
    ):
        require(
            condition=re.search(pattern, proof, re.MULTILINE) is not None,
            message=problem,
        )


def ancestors(rows: dict[str, Entry]) -> dict[str, set[str]]:
    """Resolve the entire dependency graph, including indirect holds."""
    graph = {key: row.after for key, row in rows.items()}
    require(condition=END in graph, message="missing final K19e row")
    for name, after in graph.items():
        for parent in after:
            require(
                condition=parent == BASE or parent in graph,
                message=f"{name}: unknown prerequisite {parent}",
            )
    result: dict[str, set[str]] = {BASE: set()}
    try:
        for key in TopologicalSorter(graph).static_order():
            if key != BASE:
                result[key] = set(graph[key])
                for parent in graph[key]:
                    result[key].update(result[parent])
    except CycleError as error:
        message = "dependency cycle in WORK.md"
        raise ValueError(message) from error
    require(
        condition=set(graph) - {END} == result[END] - {BASE},
        message="disconnected Kernel rows",
    )
    return result


def defect_ids(text: str) -> set[str]:
    """Detect duplicate IDs or malformed nine-column register entries."""
    ids: set[str] = set()
    for line in text.splitlines():
        if match := re.match(r"^\|\s*(D-\d+)\s*\|", line):
            code = match[1]
            require(
                condition=line.rstrip().endswith("|")
                and line.count("|") == DEFECT_COLUMNS + 1,
                message=f"malformed defect row {code}",
            )
            require(condition=code not in ids, message=f"duplicate defect {code}")
            ids.add(code)
    return ids


def check_sources(root: Path) -> dict[str, Entry]:
    """Keep the queue authoritative and cross-check explicit defect holds."""
    plan = root / "docs/kernel-plan"
    defects = (plan / "DEFECTS.md").read_text(encoding="utf-8")
    ids = defect_ids(defects)
    rows: dict[str, Entry] = {}
    for row in entries((plan / "WORK.md").read_text(encoding="utf-8")):
        require(condition=row.name not in rows, message=f"duplicate row {row.name}")
        verify_evidence(plan, row, ids)
        rows[row.name] = row
    for line in defects.splitlines():
        if line.startswith("Hold "):
            code, _, names = line[5:].partition(": ")
            require(condition=bool(names), message="malformed defect hold")
            for name in names.split(", "):
                require(
                    condition=name in rows
                    and rows[name].state == "Reopened"
                    and f"[{code}](DEFECTS.md)" in rows[name].detail,
                    message=f"{name}: contradicts defect hold {code}",
                )
    check_indexes(root, rows)
    return rows


def check_indexes(root: Path, rows: dict[str, Entry]) -> None:
    """Allow reference tables, refuse a parallel ledger of row verdicts."""
    for page in ("README.md", "ROADMAP.md"):
        text = (root / page).read_text(encoding="utf-8")
        require(
            condition="](docs/kernel-plan/WORK.md)" in text,
            message=f"{page}: missing queue link",
        )
        for found in re.finditer(
            r"^\|[ \t]*(K[\w.]+)[ \t]*\|(.+)$", text, re.MULTILINE
        ):
            if not re.search(
                r"\|[ \t]*[\[*]*(?:" + "|".join(STATES) + r")\b",
                found[0],
                re.IGNORECASE,
            ):
                continue
            name = found[1]
            require(
                condition=not any(
                    key == name or (key[-1].islower() and key[:-1] == name)
                    for key in rows
                ),
                message=f"{page}: duplicate status ledger for {name}",
            )


def imported(path: Path, package: list[str], known: set[str]) -> Iterator[str]:
    """Name the project modules that a file imports, wherever it does so."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            stem = ".".join(base + ([node.module] if node.module else []))
            names = [f"{stem}.{alias.name}" for alias in node.names]
            names = [name if name in known else stem for name in names]
        else:
            continue
        yield from (one for one in names if one.partition(".")[0] == "dotmac_core")


def check_imports(
    root: Path, rows: dict[str, Entry], before: dict[str, set[str]]
) -> None:
    """Refuse an import whose owning row the importer's row doesn't come after."""
    source = root / "src"
    modules: dict[str, Path] = {}
    for path in sorted((source / "dotmac_core").rglob("*.py")):
        require(
            condition=path.parent == source / "dotmac_core",
            message=f"{path.relative_to(source)}: subpackages aren't supported yet",
        )
        stem = "" if path.stem == "__init__" else f".{path.stem}"
        modules[f"dotmac_core{stem}"] = path
    require(condition=bool(modules), message="no modules in src/dotmac_core")
    owners: dict[str, str] = {}
    for name in modules:
        owner = OWNERS.get(name)
        require(condition=owner is not None, message=f"{name}: no owner in OWNERS")
        require(
            condition=owner == BASE or owner in rows,
            message=f"{name}: unknown owner {owner}",
        )
        owners[name] = str(owner)
    for name, path in modules.items():
        row = owners[name]
        for target in imported(path, ["dotmac_core"], set(modules)):
            require(condition=target in owners, message=f"{name}: no module {target}")
            needed = owners[target]
            short = [one.removeprefix("dotmac_core.") for one in (name, target)]
            require(
                condition=needed == row or needed in before[row],
                message=f"{short[0]} imports {short[1]}: {row} does not come after "
                f"{needed} in WORK.md (After)",
            )


def report(root: Path) -> str:
    """Summarise recorded state and dependency impact without inferring approval."""
    rows = check_sources(root)
    before = ancestors(rows)
    check_imports(root, rows, before)
    counts = Counter(one.state for one in rows.values())
    summary = [", ".join(f"{state} {counts[state]}" for state in STATES)]
    ready: list[str] = []
    accepted = {BASE} | {r.name for r in rows.values() if r.state == "Accepted"}
    for name, row in rows.items():
        unmet = sorted(before[name] - accepted)
        if row.state == "Open" and not unmet:
            ready.append(name)
        consumers = [key for key in rows if name in before[key]]
        description = row.detail.replace("[Accepted]", "Accepted ")
        summary.append(f"{name}: {description}")
        summary.append("  Downstream: " + (", ".join(consumers) or "none"))
        if unmet:
            summary.append("  Unresolved prerequisites: " + ", ".join(unmet))
    summary.append("Eligible by prerequisites: " + (", ".join(ready) or "none"))
    summary.append("Records checked. Confirm ownership and evidence before dispatch.")
    return "\n".join(summary)


def main() -> int:
    """Return failure for drift, missing records or unreadable files."""
    try:
        print(report(ROOT))
    except (ValueError, OSError) as error:
        print(f"Assurance check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
