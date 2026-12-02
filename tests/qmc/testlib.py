# SPDX-License-Identifier: GPL-2.0-only
"""Small fixtures shared by the qmc regression tests."""

from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest


class FixtureTestCase(unittest.TestCase):
    """Give each test a temporary directory and command result assertions."""

    def setUp(self):
        """Create an isolated directory and a path for a future runtime."""
        self.temp = tempfile.TemporaryDirectory(prefix="qmc-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.runtime = self.directory / "runtime"

    def assert_success(self, result):
        """Require success and report the command's diagnostic on failure."""
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_failure(self, result, *messages, status=None):
        """Require failure and the expected stderr fragments."""
        if status is None:
            self.assertNotEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, status, result.stderr)
        for message in messages:
            self.assertIn(str(message), result.stderr)

    def json_output(self, result):
        """Check success before decoding a command's JSON output."""
        self.assert_success(result)
        return json.loads(result.stdout)


class QmcTestCase(FixtureTestCase):
    """Run a test's launcher against its temporary runtime directory."""

    def command(self, command, *args):
        """Build a launcher command with an explicit runtime directory."""
        return [
            str(self.launcher),
            command,
            "--runtime-dir",
            str(self.runtime),
            *args,
        ]

    def qmc(self, command, *args, **kwargs):
        """Capture launcher output without assuming success."""
        return subprocess.run(
            self.command(command, *args),
            text=True,
            capture_output=True,
            **kwargs,
        )


@contextmanager
def blocked_output(use_socket):
    """Yield a full, blocking pipe or socket and close both ends afterward."""
    with ExitStack() as cleanup:
        if use_socket:
            reader, writer = socket.socketpair()
            cleanup.callback(reader.close)
            cleanup.callback(writer.close)
            descriptor = writer.fileno()
        else:
            reader, descriptor = os.pipe()
            cleanup.callback(os.close, reader)
            cleanup.callback(os.close, descriptor)
        os.set_blocking(descriptor, False)
        try:
            while True:
                os.write(descriptor, b"x" * 4096)
        except BlockingIOError:
            pass
        os.set_blocking(descriptor, True)
        yield descriptor
