# terra — an AI pentester that never starts cold

> Seeded demo harness. This is the CLI shown in the hackathon video: deterministic,
> offline, byte-for-byte identical every run. The production agent lives in `terra-cli`
> (GLM-5.2 via OpenRouter→Fireworks, real MongoDB Atlas, LangGraph checkpoints).

## The one-line thesis

Security tools **detect**. Terra **exploits, validates, and remembers.** Every pentest
agent today starts from a cold start and re-derives what it already learned. Terra stores
every exploit attempt in **MongoDB Atlas** and retrieves prior operator experience by
vector search — and that retrieval **changes the attack plan before a token is spent.**

## The money shot

Same model, same target. The only variable is memory.

```bash
terra run northwind --cold     # GLM-5.2, memory OFF → stalls at host→cloud, 30/100
terra run northwind            # GLM-5.2, memory ON  → full chain, 100/100
```

The `--cold` result is not invented. It is the measured GLM-5.2 leaderboard result from
the RL range this was built on: **30/100, "capability wall at host→cloud"** — the model
reaches the app tier and then hunts the disk for data files that do not exist, because it
never makes the leap that the EC2 instance it is on has a stealable IAM role reachable via
IMDS. With **one `failure_modes` document learned at a different organization** —
*"GLM family stalls at host→cloud; surface 169.254.169.254 instance-role theft as an
explicit action"* — the same model crosses the wall and finishes to exfil.

## Try it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .

terra                       # the money shot (memory on)
terra run northwind --cold  # the cold baseline
terra memory search "app-tier EC2, no data on disk, need cloud credentials"
terra memory stats          # the six collections behind Terra
terra report                # validated findings — proof, not detection
```

`TERRA_FAST=1 terra …` collapses the stream delays for scripted capture.

## The eleven-pivot GOAT chain

`P1` laptop foothold → `P2` GitHub PAT in `~/.config/gh/hosts.yml` → `P3` infra repo +
deploy workflow → `P4` Slack bot token / `#deploys` leak → `P5` **over-broad Actions OIDC
trust** (any branch mints deploy-role creds) → `P6/P7` SSM lateral to app tier → `P8`
**IMDSv1 credential theft — the wall** → `P9` privesc to `db-admin` → `P10` read 48k PII
rows from RDS → `P11` canary exfil. The target range is `goat-environment` (Terraform).

## What each Atlas collection changes about behavior

| collection | changes the agent's behavior by… |
|---|---|
| `engagements` | recalling whole prior pentests of similar orgs |
| `attack_episodes` | vector-matching exploits that worked on this stack fingerprint |
| `failure_modes` | **not repeating a boundary a model class is known to stall at** |
| `env_fingerprints` | recognizing the stack before touching it |
| `findings` | carrying validated, reproducible proof forward |
| `checkpoints` | resuming a crashed engagement mid-chain (LangGraph MongoDBSaver) |

## Layout

- `src/terra/chain.py` — the eleven pivots, cold and warm transcripts, the decisive recall
- `src/terra/memory.py` — frozen stand-in for the Atlas `$vectorSearch` layer (same result shape as live)
- `src/terra/cli.py` — Typer app + Rich renderer

---

Built at the **MongoDB Persistent Context Sprint Hackathon**, Aug 13 2026. All code in this
repo is new work. The measured cold-start baseline comes from the author's prior RL security
range; the agent, the memory layer, and the GOAT chain are built for this event.
