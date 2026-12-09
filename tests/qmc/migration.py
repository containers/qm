# SPDX-License-Identifier: GPL-2.0-only
"""Report legacy configuration without changing administrator files."""

from pathlib import Path
import subprocess
import unittest

from testlib import FixtureTestCase

SOURCE = Path(__file__).resolve().parents[2]


class MigrationTests(FixtureTestCase):
    """Check detection of retired outer Quadlet configuration."""

    def setUp(self):
        """Create an isolated fixture for each test."""
        super().setUp()
        self.root = self.directory

    def check(self):
        """Check for legacy configuration in the test's directory tree."""
        return subprocess.run(
            [str(SOURCE / "tools/check-config-migration"), str(self.root)],
            capture_output=True,
            text=True,
        )

    def test_empty_legacy_directory(self):
        """Check empty legacy directory."""
        (self.root / "etc/containers/systemd/qm.container.d").mkdir(
            parents=True
        )
        self.assert_success(self.check())

    def test_old_admin_and_vendor_overrides_are_preserved(self):
        """Check old admin and vendor overrides are preserved."""
        for base in ("etc", "run", "usr/lib", "usr/share"):
            with self.subTest(base=base):
                directory = self.root / base / "containers/systemd"
                path = directory / "qm.container.d/devices.conf"
                path.parent.mkdir(parents=True)
                path.write_text("[Container]\nAddDevice=/dev/kvm\n")
                result = self.check()
                self.assert_failure(
                    result, str(path), "/etc/qmc.conf.d", status=1
                )
                self.assertEqual(
                    path.read_text(), "[Container]\nAddDevice=/dev/kvm\n"
                )
                path.unlink()

    def test_full_quadlet(self):
        """Check full quadlet."""
        path = self.root / "etc/containers/systemd/qm.container"
        path.parent.mkdir(parents=True)
        path.touch()
        self.assert_failure(self.check(), status=1)

    def test_application_quadlets_and_backup_files(self):
        """Check application quadlets and backup files."""
        path = self.root / "etc/qmc/containers/systemd/app.container"
        path.parent.mkdir(parents=True)
        path.touch()
        backup = (
            self.root / "etc/containers/systemd/qm.container.d/saved.conf.old"
        )
        backup.parent.mkdir(parents=True)
        backup.touch()
        self.assert_success(self.check())


unittest.main()
