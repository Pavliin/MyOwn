"""Tests for the retention of the Restic backup CronJobs, with the real restic.

Every backup runs in a pod with its own hostname, and `restic forget` groups by
host by default: each snapshot is then alone in its group and nothing is ever
removed. The commands are read from the manifests.
Run:  python3 scripts/test_backup_retention.py   (restic and jq on the PATH)
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFESTS = sorted(ROOT.glob("gitops/manifests/*-backup/**/cronjob.yaml"))
PREVIEW = ROOT / "scripts/sauvegardes-apercu.sh"
LAST = datetime(2026, 12, 25, 3, 15)
# 21 daily snapshots, then one a week for ten weeks, then one a month.
AGES = list(range(21)) + list(range(21, 91, 7)) + list(range(91, 540, 28))

# Stands in for the cluster: serves one CronJob, runs the Job's command locally.
KUBECTL = r"""#!/bin/sh
case "$1 $2" in
  "get cronjobs") jq '{items: [.]}' "$FAKE/cronjob.json" ;;
  "get cronjob") cat "$FAKE/cronjob.json" ;;
  "apply -f") cat > "$FAKE/job.json"
    jq -r '.spec.template.spec.containers[0].command[2]' "$FAKE/job.json" > "$FAKE/cmd"
    if sh "$FAKE/cmd" > "$FAKE/log" 2>&1; then echo Complete; else echo Failed; fi > "$FAKE/state" ;;
  "get job") jq -n --arg s "$(cat "$FAKE/state")" '{status: {conditions: [{type: $s, status: "True"}]}}' ;;
  "logs "*) cat "$FAKE/log" ;;
  "delete job") touch "$FAKE/deleted" ;;
  *) exit 9 ;;
esac
"""


def policy(manifest):
    lines = re.findall(r"^\s*(restic forget .*)$", manifest.read_text(), re.M)
    assert len(lines) == 1, manifest
    keep = {k: int(v) for k, v in re.findall(r"--keep-(\w+) (\d+)", lines[0])}
    return lines[0], re.search(r"--tag (\S+)", lines[0])[1], keep


class Retention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.env = {**os.environ, "RESTIC_PASSWORD": "essai", "RESTIC_CACHE_DIR": str(cls.tmp / "cache")}
        cls.tags = [policy(m)[1] for m in MANIFESTS]
        cls.base = cls.tmp / "base"
        data = cls.tmp / "data"
        data.mkdir()
        cls.restic(cls.base, "restic init")
        for i, age in enumerate(reversed(AGES)):
            (data / "file").write_text(f"day -{age}")
            tags = " ".join(f"--tag {t}" for t in cls.tags)
            when = (LAST - timedelta(days=age)).strftime("%Y-%m-%d %H:%M:%S")
            cls.restic(cls.base, f"restic backup {data} {tags} --host pod-{i} --time '{when}'")

    @classmethod
    def restic(cls, repo, command):
        return subprocess.run(["sh", "-c", command], env={**cls.env, "RESTIC_REPOSITORY": str(repo)},
                              check=True, capture_output=True, text=True).stdout

    def snapshots(self, repo):
        return sorted(s["time"][:10] for s in json.loads(self.restic(repo, "restic snapshots --json")))

    def copy(self, name):
        return Path(shutil.copytree(self.base, self.tmp / name))

    def test_every_backup_is_covered(self):
        self.assertEqual(len(MANIFESTS), 8)

    def test_without_group_by_nothing_is_removed(self):
        repo = self.copy("bug")
        command, _, _ = policy(MANIFESTS[0])
        self.restic(repo, command.replace(" --group-by tags", ""))
        self.assertEqual(len(self.snapshots(repo)), len(AGES))

    def apply_policy(self, manifest):
        command, tag, _ = policy(manifest)
        repo, out = self.copy(f"keep-{tag}"), self.tmp / f"out-{tag}"
        self.restic(repo, command)
        self.restic(repo, "restic check --read-data")
        self.restic(repo, f"restic restore latest --target {out}")
        return self.snapshots(repo), [f.read_text() for f in out.rglob("file")]

    def test_policy_is_applied(self):
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(self.apply_policy, MANIFESTS))
        for manifest, (kept, restored) in zip(MANIFESTS, results):
            _, tag, keep = policy(manifest)
            with self.subTest(tag):
                recent = [(LAST - timedelta(days=d)).strftime("%Y-%m-%d") for d in range(keep["daily"])]
                self.assertEqual(kept[-keep["daily"]:], recent[::-1])
                self.assertGreater(len(kept), keep["daily"])
                self.assertLessEqual(len(kept), sum(keep.values()))
                self.assertEqual(restored, ["day -0"])

    def preview(self, name, cronjob_command, *args):
        fake = self.tmp / name
        fake.mkdir()
        (fake / "kubectl").write_text(KUBECTL)
        (fake / "kubectl").chmod(0o755)
        (fake / "cronjob.json").write_text(json.dumps({
            "metadata": {"name": "nextcloud-restic-backup", "namespace": "nextcloud"},
            "spec": {"jobTemplate": {"spec": {"template": {"spec": {
                "initContainers": [{"name": "pg-dump"}],
                "containers": [{"command": ["sh", "-c", cronjob_command], "volumeMounts": [{"mountPath": "/data"}]}],
            }}}}}}))
        repo = self.copy(f"{name}-repo")
        run = subprocess.run([str(PREVIEW), *args], capture_output=True, text=True, env={
            **self.env, "RESTIC_REPOSITORY": str(repo), "FAKE": str(fake), "KUBECTL": str(fake / "kubectl")})
        self.assertTrue((fake / "deleted").exists(), run.stderr)
        self.assertEqual(len(self.snapshots(repo)), len(AGES))  # nothing removed
        self.assertNotIn("initContainers", (fake / "job.json").read_text())
        return run

    def test_preview_removes_nothing(self):
        command, _, _ = policy(ROOT / "gitops/manifests/nextcloud-backup/cronjob.yaml")
        # Before and after the fix is installed.
        for name, installed, args in (("after", command, ["--restaurer", "nextcloud"]),
                                      ("before", command.replace(" --group-by tags", ""), [])):
            run = self.preview(name, f"set -eu\nrestic backup /data --tag nextcloud\n{installed}\n", *args)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertRegex(run.stdout, r"remove \d\d snapshots")
            self.assertEqual("Restauration : OK" in run.stdout, bool(args))

    def test_preview_reports_a_failure(self):
        run = self.preview("fail", "restic forget --tag nextcloud --keep-nimporte 3 --prune", "nextcloud")
        self.assertEqual(run.returncode, 1)
        self.assertIn("ÉCHEC", run.stderr)


if __name__ == "__main__":
    unittest.main()
