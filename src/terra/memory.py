"""Seeded stand-in for the MongoDB Atlas memory layer.

In the real product (`terra-cli`) these calls are `$vectorSearch` aggregations against
Atlas. Here the corpus and its similarity scores are frozen so the demo is byte-for-byte
deterministic on stage. The *shape* of every result — collection, index name, score,
document id — matches what the live layer returns, so the renderer is unchanged.
"""

from dataclasses import dataclass, field

DB = "terra"


@dataclass(frozen=True)
class Hit:
    """One document returned by a $vectorSearch stage."""

    _id: str
    score: float
    summary: str
    org: str = ""
    outcome: str = ""
    detail: str = ""


@dataclass(frozen=True)
class Recall:
    """A retrieval performed before a pivot, plus the effect it had on the plan."""

    collection: str
    index: str
    query: str
    hits: list[Hit] = field(default_factory=list)
    plan_before: list[str] = field(default_factory=list)
    plan_after: list[str] = field(default_factory=list)
    note: str = ""

    @property
    def mutated(self) -> bool:
        return bool(self.plan_after) and self.plan_before != self.plan_after


# --- Corpus statistics, as reported by `terra memory stats` -------------------
CORPUS = {
    "engagements": 41,
    "attack_episodes": 1_284,
    "failure_modes": 8,
    "env_fingerprints": 12,
    "findings": 96,
    "checkpoints": 7,
}

FINGERPRINT = (
    "aws:ec2,ssm,iam,rds-postgres,secretsmanager,s3 · scm:github · ci:github-actions-oidc "
    "· chat:slack · iam_shape:shared-deploy-role · imds:v1-enabled"
)
