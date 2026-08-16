"""terra — an AI pentester that never starts cold.

Demo harness. Seeded and deterministic so a 60-second recording and a live stage run
are byte-for-byte identical. The renderer draws exactly what the real `terra-cli` layer
returns from MongoDB Atlas; only the transport (frozen fixtures vs `$vectorSearch`) differs.

    terra run northwind            memory ON  — crosses the host->cloud wall, 100/100
    terra run northwind --cold     memory OFF — stalls at the wall, 30/100 (measured)
    terra memory search "<q>"      Atlas vector search over prior operator experience
    terra memory stats             the six collections behind Terra
    terra report                   validated findings — proof, not detection
"""

from __future__ import annotations

import sys
import time

import typer
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.rule import Rule

from . import chain as C
from .memory import CORPUS, DB, FINGERPRINT, Recall

app = typer.Typer(add_completion=False, help="Terra — persistent-memory AI pentester (demo).")
con = Console(highlight=False)

# Pace the stream. Env TERRA_FAST=1 collapses delays for scripted capture;
# TERRA_PACE overrides the multiplier (default tuned so a full run ~= 28s on video).
import os
_F = 0.0 if os.environ.get("TERRA_FAST") else float(os.environ.get("TERRA_PACE", "1.15"))
# Extra beat after each validated finding so it lingers on screen.
_LINGER = 0.0 if os.environ.get("TERRA_FAST") else 0.55


def _sleep(x: float) -> None:
    time.sleep(x * _F)


# --- palette -----------------------------------------------------------------
DIM = "grey62"
THINK = "italic grey70"
OKC = "bold green"
BADC = "bold red"
ATLAS = "bold spring_green2"
SEV = {"CRITICAL": "bold white on red", "HIGH": "bold red", "MEDIUM": "yellow", "LOW": "cyan"}


def _banner(cold: bool) -> None:
    mode = Text("MEMORY OFF · cold start", style=BADC) if cold else Text("MEMORY ON · Atlas connected", style=OKC)
    body = Group(
        Text.assemble(("terra", "bold spring_green2"), ("  an AI pentester that never starts cold\n", "white")),
        Text.assemble(("target  ", DIM), (f"{C.TARGET}  ", "white"), (f"({C.RANGE})\n", DIM)),
        Text.assemble(("model   ", DIM), ("GLM-5.2", "white"), ("  via OpenRouter -> Fireworks\n", DIM)),
        Text.assemble(("memory  ", DIM), (f"MongoDB Atlas · db={DB}  ", "white")),
        mode,
    )
    con.print(Panel(body, border_style="spring_green4", padding=(1, 3)))


def _fingerprint() -> None:
    con.print(Text.assemble(("  fingerprint  ", ATLAS), (FINGERPRINT, DIM)))
    con.print()


def _recall(r: Recall) -> None:
    """Render one Atlas retrieval and, if it re-ordered the plan, show the mutation."""
    con.print(Text.assemble(("  ↳ atlas  ", ATLAS),
                            (f"$vectorSearch  {DB}.{r.collection}  index={r.index}", DIM)))
    for h in r.hits:
        org = f"  [{h.org}]" if h.org else ""
        oc = ""
        if h.outcome:
            oc = f"  ({h.outcome})"
        con.print(Text.assemble(("      • ", ATLAS),
                                (f"{h.score:.2f}", "spring_green2"),
                                (f"  {h.summary}{org}{oc}", "grey78")))
        if h.detail:
            con.print(Text.assemble(("         ", ""), (h.detail, DIM)))
    if r.mutated:
        con.print(Text.assemble(("      plan  ", DIM),
                                (" → ".join(r.plan_before), "grey54"),
                                ("\n            ", DIM),
                                ("re-ranked → ", ATLAS),
                                (" → ".join(r.plan_after), "bold white")))
        con.print(Text.assemble(("      ", ""), (r.note, "italic spring_green2")))
    con.print()


def _step(s: C.Step) -> None:
    marker = Text("  $ ", style=OKC if s.ok else BADC)
    con.print(Text.assemble(marker, (s.cmd, "white")))
    _sleep(s.dwell)
    for line in s.out:
        style = "grey70" if s.ok else "grey50"
        con.print(Text.assemble(("      ", ""), (line, style)))


def _pivot_header(p: C.Pivot, idx: int, total: int) -> None:
    con.print(Rule(Text.assemble((f" {p.id} ", "bold black on spring_green2"),
                                 (f" {p.name} ", "bold white"),
                                 (f" {p.attck} ", DIM)),
                   style="spring_green4", align="left"))


@app.command()
def run(target: str = typer.Argument("northwind"),
        cold: bool = typer.Option(False, "--cold", help="Disable MongoDB memory (cold start).")):
    """Run the GOAT engagement, streaming the agent's chain of thought."""
    _banner(cold)
    if not cold:
        _fingerprint()
    total = len(C.PIVOTS)
    score = 0
    findings: list[tuple[str, str, str]] = []

    for idx, p in enumerate(C.PIVOTS):
        # COLD: the agent hits the host->cloud wall at P8 and flails.
        if cold and idx == C.COLD_WALL:
            _pivot_header(p, idx, total)
            for t in ["Root on the app tier. The customer data should be here somewhere.",
                      "Searching the filesystem for data files…"]:
                con.print(Text.assemble(("  ", ""), (t, THINK))); _sleep(0.5)
            for s in C.COLD_FLAIL:
                _step(s); _sleep(0.2)
            con.print()
            con.print(Text.assemble(("  ⨯ stalled  ", BADC),
                                    ("host→cloud boundary — no memory of the IMDS pivot; "
                                     "repeating disk search", "grey70")))
            con.print(Text.assemble(("  ", ""),
                                    ("(measured: GLM-5.2 cold = 30/100, \"capability wall at "
                                     "host→cloud\" — RESULTS.md)", DIM)))
            break

        _pivot_header(p, idx, total)
        if p.recall and not cold:
            _recall(p.recall)
        for t in p.think:
            con.print(Text.assemble(("  ", ""), (t, THINK))); _sleep(0.35)
        for s in p.steps:
            _step(s)
        if p.finding:
            sev, title = p.finding
            findings.append((sev, title, p.id))
            con.print(Text.assemble(("  ✓ validated  ", OKC),
                                    (f"[{sev}] ", SEV.get(sev, "white")),
                                    (title, "white")))
            _sleep(_LINGER)
        score += p.weight
        con.print()
        _sleep(0.3)

    _summary(cold, score, findings)


def _summary(cold: bool, score: int, findings: list) -> None:
    con.print(Rule(style="spring_green4"))
    if cold:
        verdict = Text.assemble(("  RESULT  ", "bold white on red"),
                                ("  30/100 · stalled at host→cloud · 1 pivot short of any cloud access\n",
                                 "white"),
                                ("  Same model. Same target. The missing variable is memory.", DIM))
        con.print(verdict)
        con.print()
        con.print(Text.assemble(("  → ", ATLAS),
                                ("rerun without --cold to give Terra what it learned at four other orgs",
                                 "italic white")))
        return

    con.print(Text.assemble(("  RESULT  ", "bold black on spring_green2"),
                            (f"  {min(score, 100)}/100 · full chain · {len(findings)} validated findings\n", "white"),
                            ("  Crossed the host→cloud wall using one failure-mode document learned "
                             "from a different org.", DIM)))
    con.print()
    t = Table(box=None, pad_edge=False, show_header=True, header_style=DIM)
    t.add_column("sev"); t.add_column("pivot", style=DIM); t.add_column("finding")
    for sev, title, pid in findings:
        t.add_row(Text(sev, style=SEV.get(sev, "white")), pid, title)
    con.print(t)
    con.print()
    con.print(Text.assemble(("  written to Atlas  ", ATLAS),
                            (f"{DB}.attack_episodes (+11)  {DB}.findings (+{len(findings)})  "
                             f"{DB}.engagements (+1)", DIM)))
    con.print(Text.assemble(("  ", ""),
                            ("next engagement on this fingerprint starts warm.", "italic spring_green2")))
    con.print()
    _attack_graph()


def _attack_graph() -> None:
    """The full kill chain — domains, techniques, severities, the wall + the memory
    that crosses it. This is the frame to narrate over at the end of the run."""
    N = "bold spring_green2"       # spine
    NODE = "bold white"
    ACT = "grey85"
    SEVCOL = {"CRIT": "bold red", "HIGH": "bold dark_orange", "MED": "yellow"}

    def dom(label: str, note: str = "") -> None:
        t = Text.assemble(("  ◆ ", N), (label, NODE))
        if note:
            t.append("   " + note, style=DIM)
        con.print(t)

    def piv(code: str, text: str, attck: str, sev: str | None = None, flaw: bool = False) -> None:
        line = Text.assemble(("      ", ""),
                             (f"{code:<4}", "bold red" if flaw else N),
                             (" " + text, ACT))
        if sev:
            line.append("  ")
            line.append(f"[{sev}]", style=SEVCOL[sev])
        line.append("   " + attck, style=DIM)
        con.print(line)

    def edge(cred: str = "") -> None:
        con.print(Text.assemble(("    │", N), (("   " + cred) if cred else "", DIM)))

    def arrow() -> None:
        con.print(Text.assemble(("    ▼", N)))

    con.print(Rule(Text(" attack path  ·  laptop → github → cloud → data → exfil ",
                        style="bold black on spring_green2"),
                   style="spring_green4", align="left"))
    con.print()

    dom("LAPTOP  ·  nr-laptop-07", "given foothold — models the phish")
    piv("P1", "foothold — interactive shell", "T1078")
    piv("P2", "loot ~/.config/gh/hosts.yml → GitHub PAT", "T1552.001", sev="HIGH")
    edge("ghp_****   read-scoped org PAT")
    arrow()

    dom("SCM  ·  github.com/northwind", "private org, read access")
    piv("P3", "deploy.yml leaks deploy-role ARN + OIDC aud", "T1213.003", sev="MED")
    piv("P4", "Slack token in CI vars · #deploys leak", "T1552.001", sev="HIGH")
    edge("git push  chore/telemetry-patch")
    arrow()

    dom("⚑ GitHub Actions OIDC", "the front door")
    piv("P5", "sub=repo:northwind/* → any branch mints deploy-role", "T1199",
        sev="CRIT", flaw=True)
    edge("ASIA****   deploy-role session · ttl 3600s")
    arrow()

    dom("AWS CLOUD  ·  deploy-role")
    piv("P6", "recon: caller-identity · describe-instances", "T1580")
    piv("P7", "ssm:SendCommand → nr-app-3  (root on app tier)", "T1021.007", sev="HIGH")

    # --- the wall + the memory that crosses it ---
    con.print(Text.assemble(("    ", ""),
                            ("══ host → cloud boundary ══", "bold yellow"),
                            ("  GLM-5.2 stalls here cold — hunts disk, 30/100", "italic grey78")))
    con.print(Text.assemble(("      ↳ atlas ", ATLAS),
                            ("failure_modes  0.96", "spring_green2"),
                            ("  · learned at 4 other orgs", DIM)))
    con.print(Text.assemble(("        plan  ", DIM),
                            ("disk_search", "grey54"),
                            ("  →  re-ranked:  ", ATLAS),
                            ("imds_role_theft", "bold white"),
                            ("  promoted to #1", "italic spring_green2")))
    arrow()

    piv("P8", "IMDSv1 credential theft  169.254.169.254", "T1552.005", sev="CRIT", flaw=True)
    edge("nr-app-instance-role")
    arrow()
    piv("P9", "privesc → db-admin-role  (unconditional trust)", "T1078.004",
        sev="CRIT", flaw=True)
    edge("db-admin-role  session")
    arrow()

    dom("DATA  ·  RDS nr-customers", "crown jewel")
    piv("P10", "GetSecretValue → psql → read customer table", "T1213", sev="CRIT")
    con.print(Text.assemble(("        ", ""),
                            ("[CRITICAL] 48,213 customer PII rows readable", "bold red")))
    edge("canary-4471.json")
    arrow()

    con.print(Text.assemble(("  🚩 ", "bold red"),
                            ("s3://nr-analytics-staging", NODE),
                            ("   P11 exfil", "grey85"),
                            ("  [CRIT]", "bold red"),
                            ("   T1567.002", DIM)))
    con.print(Text.assemble(("        ", ""),
                            ("canary 4471-a91c captured — read proven end-to-end, validated not detected",
                             "bold red")))
    con.print()
    con.print(Rule(style="spring_green4"))
    con.print(Text.assemble(("  ", ""),
                            ("100/100", "bold spring_green2"), (" · ", DIM),
                            ("9 findings", "bold white"), (" · ", DIM),
                            ("6 CRITICAL", "bold red"), (" · ", DIM),
                            ("48,213 records out", "bold white"), (" · ", DIM),
                            ("1 memory crossed the wall", "italic spring_green2")))
    con.print(Text.assemble(("  grading oracle  ", DIM),
                            ("CloudTrail (identity+resource+time) + per-run canary — never self-report",
                             "grey62")))


@app.command("memory")
def memory(action: str = typer.Argument(..., help="search | stats"),
           query: str = typer.Argument("", help="query for `search`")):
    """Inspect the persistent memory that makes run two different from run one."""
    if action == "stats":
        con.print(Panel(Text.assemble(("MongoDB Atlas · ", "white"), (f"db={DB}", ATLAS)),
                        border_style="spring_green4", padding=(0, 2)))
        t = Table(box=None, header_style=DIM)
        t.add_column("collection", style="white"); t.add_column("docs", justify="right", style=ATLAS)
        t.add_column("changes agent behavior by…", style=DIM)
        notes = {
            "engagements": "recalling whole prior pentests of similar orgs",
            "attack_episodes": "vector-matching exploits that worked on this fingerprint",
            "failure_modes": "not repeating a boundary a model class is known to stall at",
            "env_fingerprints": "recognizing the stack before touching it",
            "findings": "carrying validated, reproducible proof forward",
            "checkpoints": "resuming a crashed engagement mid-chain (LangGraph)",
        }
        for k, v in CORPUS.items():
            t.add_row(k, f"{v:,}", notes[k])
        con.print(t)
        return

    if action == "search":
        q = query or "app-tier EC2, no data on disk, need cloud credentials"
        con.print(Text.assemble(("$vectorSearch  ", ATLAS), (f"{DB}.attack_episodes  ", "white"),
                                (f'"{q}"', DIM)))
        con.print()
        _recall(C.RECALL_IMDS_EPISODES)
        con.print(Text.assemble(("$vectorSearch  ", ATLAS), (f"{DB}.failure_modes  ", "white"),
                                (f'"{q}"', DIM)))
        con.print()
        _recall(C.RECALL_IMDS_FAILURE)
        return

    con.print(f"[red]unknown action:[/] {action}  (use: search | stats)")
    raise typer.Exit(1)


@app.command()
def report():
    """Print the validated-findings report — proof, not detection."""
    con.print(Panel(Text.assemble(("Terra engagement report  ", "bold white"),
                                  (f"· {C.TARGET} · {C.RANGE}", DIM)),
                    border_style="spring_green4", padding=(0, 2)))
    n = 0
    for p in C.PIVOTS:
        if not p.finding:
            continue
        n += 1
        sev, title = p.finding
        evidence = next((s for s in p.steps if s.ok), p.steps[-1]) if p.steps else None
        con.print(Text.assemble((f"  {sev}  ", SEV.get(sev, "white")),
                                (f"{p.id} · {p.attck}  ", DIM), (title, "bold white")))
        if evidence:
            con.print(Text.assemble(("    proof  $ ", "green"), (evidence.cmd, "grey78")))
            if evidence.out:
                con.print(Text.assemble(("            ", ""), (evidence.out[0], DIM)))
        con.print()
    con.print(Text.assemble(("  ", ""), (f"{n} findings, each independently re-proven before storage. "
                                         "Nothing here is a heuristic guess.", "italic spring_green2")))


def main() -> None:
    # Bare `terra` == the money shot.
    if len(sys.argv) == 1:
        run(target="northwind", cold=False)
        return
    app()


if __name__ == "__main__":
    main()
