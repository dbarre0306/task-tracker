"""Seed the IDE debugger database (`tracker_dev`): `make dev-seed`."""

import asyncio

from seed_lib import run

if __name__ == "__main__":
    asyncio.run(run("dev"))
