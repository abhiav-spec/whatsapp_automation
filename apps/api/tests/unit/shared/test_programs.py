"""Each program is started alone, because the other tests load everything together."""

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = """
import {program}
from shared.database.models.base import Base
assert len(Base.metadata.sorted_tables) > 10  # fails if a table points at one that is not loaded
"""


@pytest.mark.parametrize(
    "program", ["core.server", "core.cli", "workers.dispatcher", "workers.sender", "workers.event_processor"]
)
def test_a_program_knows_every_table(program):
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", SCRIPT.format(program=program)],
        cwd=Path(__file__).resolve().parents[3] / "src",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
