"""Seed the compose/app database (`tracker`): `make seed`."""

import asyncio

from seed_lib import run

if __name__ == "__main__":
    asyncio.run(run("prod"))
