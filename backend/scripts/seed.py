"""Seed the compose/app database (`tracker`): `make seed`.

Also seeds the temporary demo data (`seed_demo.py`); remove both lines to drop it.
"""

import asyncio

from seed_demo import seed_demo
from seed_lib import run

if __name__ == "__main__":
    asyncio.run(run("prod", extra=seed_demo))
