"""Tests for gitops/manifests/job-alerts/files/job_alerts.py.

Matrix is a real HTTP server on localhost that records what it is sent; the
cluster is a fake. Run:  python3 scripts/test_job_alerts.py
"""

import argparse
import base64
import importlib.util
import json
import re
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "gitops/manifests/job-alerts/files/job_alerts.py"
spec = importlib.util.spec_from_file_location("job_alerts", SCRIPT)
ja = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ja)

NOW = 1_800_000_000.0


def iso(seconds_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - seconds_ago))


def job(name, ns="kube-system", uid=None, failed=None, cronjob="mailu-cert-sync", reason="BackoffLimitExceeded", done=False):
    conditions = []
    if failed is not None:
        conditions.append({"type": "Failed", "status": "True", "reason": reason, "lastTransitionTime": iso(failed)})
    if done:
        conditions.append({"type": "Complete", "status": "True", "lastTransitionTime": iso(60)})
    meta = {"name": name, "namespace": ns, "uid": uid or f"uid-{name}"}
    if cronjob:
        meta["ownerReferences"] = [{"kind": "CronJob", "name": cronjob}]
    return {"metadata": meta, "status": {"conditions": conditions}}


def pod(job_name, code, ns="kube-system"):
    return {"metadata": {"name": job_name + "-x", "namespace": ns, "labels": {"job-name": job_name}},
            "status": {"containerStatuses": [{"state": {"terminated": {"exitCode": code}}}]}}


def backup(name="nextcloud-restic-backup", ns="nextcloud", created=90 * 86400, success=None, suspend=False, active=False):
    status = {"active": [{"name": name + "-1"}]} if active else {}
    if success is not None:
        status["lastSuccessfulTime"] = iso(success)
    return {"metadata": {"name": name, "namespace": ns, "uid": f"uid-{name}", "creationTimestamp": iso(created)},
            "spec": {"suspend": suspend}, "status": status}


class FakeCluster:
    def __init__(self, jobs, pods=(), announced=(), cronjobs=()):
        self.jobs, self.pods, self.state = list(jobs), list(pods), set(announced)
        self.crons = list(cronjobs)
        self.saved = None

    def jobs_and_pods(self):
        return {"items": self.jobs}, {"items": self.pods}

    def cronjobs(self):
        return {"items": self.crons}

    def announced(self, namespace, name):
        return set(self.state)

    def save_announced(self, namespace, name, uids):
        self.saved = set(uids)

    def bot(self):
        return "alertbot", "s3cret-password"


class FakeMatrix(BaseHTTPRequestHandler):
    log = []
    fail_sends_after = None

    def log_message(self, *a):
        pass

    def _reply(self, body, code=200):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}")

    def do_POST(self):
        body = self._body()
        FakeMatrix.log.append(("POST", self.path, body, self.headers.get("Authorization")))
        if self.path.endswith("/login"):
            self._reply({"access_token": "tok"})
        else:
            self._reply({})

    def do_GET(self):
        FakeMatrix.log.append(("GET", self.path, None, self.headers.get("Authorization")))
        self._reply({"room_id": "!admins:example.test"})

    def do_PUT(self):
        sent = [e for e in FakeMatrix.log if e[0] == "PUT"]
        FakeMatrix.log.append(("PUT", self.path, self._body(), self.headers.get("Authorization")))
        if FakeMatrix.fail_sends_after is not None and len(sent) >= FakeMatrix.fail_sends_after:
            self._reply({"errcode": "M_UNKNOWN"}, 500)
        else:
            self._reply({"event_id": "$e"})


def args(**kw):
    base = dict(domain="example.test", room="#admins", tuwunel_url="", state_namespace="job-alerts",
                state_name="job-alerts-state", max_age_hours=24, max_messages=5,
                backup_names=ja.BACKUP_NAMES, backup_max_age_hours=26, dry_run=False)
    base.update(kw)
    return argparse.Namespace(**base)


class Detecting(unittest.TestCase):
    def failed(self, jobs, pods=()):
        return ja.failed_jobs({"items": jobs}, {"items": list(pods)})

    def test_only_jobs_with_a_failed_condition_are_failures(self):
        got = self.failed([job("a", failed=600), job("b", done=True), job("c")])
        self.assertEqual([j.name for j in got], ["a"])

    def test_the_exit_code_comes_from_the_pod_and_the_cronjob_from_the_owner(self):
        got = self.failed([job("a", failed=600)], [pod("a", 2)])[0]
        self.assertEqual((got.exit_code, got.cronjob, got.reason), (2, "mailu-cert-sync", "BackoffLimitExceeded"))

    def test_a_job_without_a_cronjob_is_still_named(self):
        got = self.failed([job("manual", failed=60, cronjob="")])[0]
        self.assertIn("kube-system/manual", ja.message(got))

    def test_old_failures_and_announced_ones_are_not_announced(self):
        failed = self.failed([job("new", failed=600), job("old", failed=3 * 86400), job("said", failed=600)])
        fresh = ja.to_announce(failed, {"uid-said"}, NOW)
        self.assertEqual([j.name for j in fresh], ["new"])


class OverdueBackups(unittest.TestCase):
    H = 3600

    def overdue(self, cronjobs, jobs=(), now=NOW):
        jobs = {"items": list(jobs)}
        failed = ja.failed_jobs(jobs, {"items": []})
        return ja.overdue_backups({"items": list(cronjobs)}, jobs, failed, now)

    def test_only_a_backup_without_a_success_for_26_hours_is_overdue(self):
        got = self.overdue([backup("a-restic-backup", success=27 * self.H), backup("b-restic-backup", success=25 * self.H)])
        self.assertEqual([b.name for b in got], ["a-restic-backup"])

    def test_one_that_never_ran_counts_from_its_creation(self):
        got = self.overdue([backup("a-restic-backup", created=30 * self.H), backup("b-restic-backup", created=self.H)])
        self.assertEqual([b.name for b in got], ["a-restic-backup"])
        self.assertIn("jamais réussie", ja.overdue_message(got[0]))

    def test_other_cronjobs_are_not_backups(self):
        self.assertEqual(self.overdue([backup("mailu-cert-sync", success=90 * self.H)]), [])

    def test_a_backup_run_by_hand_counts(self):
        by_hand = job("manual", ns="nextcloud", cronjob="nextcloud-restic-backup", done=True)
        by_hand["status"]["completionTime"] = iso(self.H)
        self.assertEqual(self.overdue([backup(success=50 * self.H)], [by_hand]), [])
        # the same Job name elsewhere is another backup
        by_hand["metadata"]["namespace"] = "other"
        self.assertEqual(len(self.overdue([backup(success=50 * self.H)], [by_hand])), 1)

    def test_a_recent_failure_is_already_announced_as_such_an_old_one_is_not(self):
        def failure(ago):
            return job("f", ns="nextcloud", cronjob="nextcloud-restic-backup", failed=ago)
        self.assertEqual(self.overdue([backup(success=50 * self.H)], [failure(self.H)]), [])
        self.assertEqual(len(self.overdue([backup(success=50 * self.H)], [failure(27 * self.H)])), 1)

    def test_the_message_says_why(self):
        for kw, why in (({"suspend": True}, "suspendue"), ({"active": True}, "ne se termine pas"), ({}, "ne démarre pas")):
            text = ja.overdue_message(self.overdue([backup(success=50 * self.H, **kw)])[0])
            self.assertIn(why, text)
            self.assertIn("nextcloud/nextcloud-restic-backup (aucune réussite depuis 50 h", text)
            self.assertTrue(text.startswith("[MyOwn Alerte]"))

    def test_the_same_silence_keeps_its_identity_for_a_week(self):
        def uid(later, success=50 * self.H):
            return self.overdue([backup(success=success)], now=NOW + later)[0].uid
        self.assertEqual(uid(0), uid(86400))
        self.assertNotEqual(uid(0), uid(8 * 86400))
        self.assertNotEqual(uid(0), uid(0, success=40 * self.H))

    def test_every_backup_of_the_repository_is_recognised(self):
        root = SCRIPT.parents[4]
        names = [n for f in (root / "gitops/manifests").rglob("cronjob.yaml") if "restic" in f.read_text()
                 for n in re.findall(r"kind: CronJob\nmetadata:\n  name: (.+)", f.read_text())]
        self.assertGreaterEqual(len(names), 9)
        for name in names:
            self.assertRegex(name.strip(), ja.BACKUP_NAMES)


class Wording(unittest.TestCase):
    def test_message_names_the_job_the_reason_and_how_to_read_the_logs(self):
        j = ja.failed_jobs({"items": [job("mailu-cert-sync-1", failed=60)]}, {"items": [pod("mailu-cert-sync-1", 1)]})[0]
        text = ja.message(j)
        for part in ("kube-system/mailu-cert-sync", "trop d'essais ratés", "code de sortie 1",
                     "kubectl logs -n kube-system job/mailu-cert-sync-1"):
            self.assertIn(part, text)

    def test_the_message_cannot_be_taken_for_an_admin_room_command(self):
        # in #admins, a message starting with the server's command prefix is run
        j = ja.failed_jobs({"items": [job("x", failed=60)]}, {"items": []})[0]
        self.assertFalse(ja.message(j).lstrip().startswith(("!", "@")))


class Running(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeMatrix)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        FakeMatrix.log = []
        FakeMatrix.fail_sends_after = None

    def go(self, cluster, **kw):
        out = []
        status = ja.run(args(tuwunel_url=self.url, **kw), cluster, now=NOW, out=out.append)
        return status, out

    def sends(self):
        return [e for e in FakeMatrix.log if e[0] == "PUT"]

    def test_nothing_failed_means_no_login_at_all(self):
        status, _ = self.go(FakeCluster([job("ok", done=True)]))
        self.assertEqual(status, 0)
        self.assertEqual(FakeMatrix.log, [])

    def test_a_failure_is_announced_in_the_room_once(self):
        cluster = FakeCluster([job("a", failed=600)], [pod("a", 1)])
        self.go(cluster)
        sends = self.sends()
        self.assertEqual(len(sends), 1)
        self.assertIn("kube-system/mailu-cert-sync", sends[0][2]["body"])
        self.assertIn("/rooms/%21admins%3Aexample.test/send/", sends[0][1])
        self.assertEqual(cluster.saved, {"uid-a"})
        # asked for the right room, logged in, and logged out
        self.assertTrue(any("directory/room/%23admins%3Aexample.test" in e[1] for e in FakeMatrix.log))
        self.assertTrue(FakeMatrix.log[-1][1].endswith("/logout"))

    def test_the_bot_password_is_only_ever_sent_to_the_login_endpoint(self):
        self.go(FakeCluster([job("a", failed=600)]))
        for method, path, body, _ in FakeMatrix.log:
            if not path.endswith("/login"):
                self.assertNotIn("s3cret-password", json.dumps(body))

    def test_a_second_run_says_nothing(self):
        cluster = FakeCluster([job("a", failed=600)], announced={"uid-a"})
        self.go(cluster)
        self.assertEqual(self.sends(), [])

    def test_a_flood_is_summarised(self):
        cluster = FakeCluster([job(f"j{i}", uid=f"u{i}", failed=600 + i) for i in range(9)])
        self.go(cluster, max_messages=3)
        sends = self.sends()
        self.assertEqual(len(sends), 4)
        self.assertIn("et 6 autre(s)", sends[-1][2]["body"])
        self.assertEqual(len(cluster.saved), 9)

    def test_when_matrix_fails_midway_only_what_was_said_is_remembered(self):
        FakeMatrix.fail_sends_after = 1
        cluster = FakeCluster([job("a", uid="ua", failed=900), job("b", uid="ub", failed=600)])
        with self.assertRaises(ja.AlertError):
            self.go(cluster)
        self.assertEqual(cluster.saved, {"ua"})

    def test_when_matrix_is_down_nothing_is_remembered(self):
        cluster = FakeCluster([job("a", failed=600)])
        with self.assertRaises(ja.AlertError):
            ja.run(args(tuwunel_url="http://127.0.0.1:9"), cluster, now=NOW, out=lambda *_: None)
        self.assertIsNone(cluster.saved)

    def test_the_state_forgets_jobs_that_no_longer_exist(self):
        cluster = FakeCluster([job("a", failed=600), job("b", uid="ub", failed=700)], announced={"gone", "ub"})
        self.go(cluster)
        self.assertEqual(cluster.saved, {"uid-a", "ub"})

    def test_a_suspended_backup_is_announced_once(self):
        cluster = FakeCluster([], cronjobs=[backup(success=50 * 3600, suspend=True)])
        self.go(cluster)
        self.assertEqual(len(self.sends()), 1)
        self.assertIn("suspendue", self.sends()[0][2]["body"])
        cluster.state = cluster.saved
        self.go(cluster)
        self.assertEqual(len(self.sends()), 1)

    def test_announcing_a_failure_does_not_forget_an_overdue_backup(self):
        late = backup(success=50 * 3600)
        self.go(first := FakeCluster([], cronjobs=[late]))
        self.go(second := FakeCluster([job("a", failed=600)], announced=first.saved, cronjobs=[late]))
        self.assertEqual(second.saved, first.saved | {"uid-a"})

    def test_a_flood_of_failures_does_not_hide_an_overdue_backup(self):
        jobs = [job(f"j{i}", uid=f"u{i}", failed=600 + i) for i in range(9)]
        self.go(FakeCluster(jobs, cronjobs=[backup(success=50 * 3600)]), max_messages=3)
        self.assertIn("Sauvegarde en retard", self.sends()[0][2]["body"])

    def test_a_dry_run_sends_and_saves_nothing(self):
        cluster = FakeCluster([job("a", failed=600)])
        status, out = self.go(cluster, dry_run=True)
        self.assertEqual((status, FakeMatrix.log, cluster.saved), (0, [], None))
        self.assertTrue(out[0].startswith("(dry run) [MyOwn Alerte]"))


if __name__ == "__main__":
    unittest.main()
