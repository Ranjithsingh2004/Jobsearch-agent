"""Source registry for the Vercel edition. Fetching is parallelized in pipeline.py."""
from . import adzuna, arbeitnow, greenhouse, jooble, lever, remoteok, remotive

REGISTRY = {
    "remotive": remotive.fetch,
    "remoteok": remoteok.fetch,
    "arbeitnow": arbeitnow.fetch,
    "adzuna": adzuna.fetch,
    "jooble": jooble.fetch,
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
}
