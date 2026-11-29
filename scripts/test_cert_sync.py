"""Tests for gitops/manifests/cert-sync/files/cert_sync.py, with real
certificates made by openssl (the job itself has no openssl: it only parses).

Run:  python3 scripts/test_cert_sync.py
"""

import argparse
import base64
import importlib.util
import io
import json
import shutil
import ssl
import subprocess
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "gitops/manifests/cert-sync/files/cert_sync.py"
spec = importlib.util.spec_from_file_location("cert_sync", SCRIPT)
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

DAY = cs.DAY
HOST = "mailu.example.test"
WORK = None


def setUpModule():
    global WORK
    if not shutil.which("openssl"):
        raise unittest.SkipTest("openssl is needed to build the test certificates")
    WORK = Path(tempfile.mkdtemp(prefix="cert-sync-test-"))


def tearDownModule():
    shutil.rmtree(WORK, ignore_errors=True)


_counter = [0]


def make(sans, days=90, org=None):
    """(cert_pem, key_pem), self-signed, valid `days` days from now."""
    _counter[0] += 1
    base = WORK / f"c{_counter[0]}"
    subj = f"/CN={sans[0].removeprefix('DNS:')}" + (f"/O={org}" if org else "")
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
         "-keyout", f"{base}.key", "-out", f"{base}.crt", "-days", str(days), "-subj", subj,
         "-addext", "subjectAltName=" + ",".join(sans)],
        check=True, capture_output=True)
    return Path(f"{base}.crt").read_text(), Path(f"{base}.key").read_text()


def entry(cert_key, main, sans=()):
    cert, key = cert_key
    b64 = lambda text: base64.b64encode(text.encode()).decode()
    return {"domain": {"main": main, "sans": list(sans)}, "certificate": b64(cert), "key": b64(key), "Store": "default"}


def write_acme(*entries):
    path = WORK / "acme.json"
    path.write_text(json.dumps({"letsencrypt": {"Account": {"PrivateKey": "x"}, "Certificates": list(entries)}}))
    return str(path)


def serial_of(cert_pem):
    return cs.decode_pem(cert_pem, WORK)[2]


class FakeCluster:
    def __init__(self, current=None, fail=False):
        self.secret = current
        self.published = []
        self.restarted = []
        self.fail = fail

    def current_cert(self, namespace, name):
        if self.fail:
            raise cs.ClusterError("boom")
        return self.secret

    def publish(self, namespace, name, cert):
        self.secret = cert.cert_pem
        self.published.append(cert.serial)

    def restart(self, namespace, target):
        self.restarted.append(target)


def run(acme, cluster, now=None, probe_target=None, probe=None, restart=None, sleep=lambda s: None):
    args = argparse.Namespace(acme=acme, host=HOST, namespace="mailu", secret="mailu-certificates",
                              probe=probe_target, restart=restart)
    log = io.StringIO()
    with redirect_stdout(log):
        status = cs.sync(args, cluster, now=now, probe=probe or (lambda *a: (None, 0)), out=lambda line: print(line), sleep=sleep)
    return status, log.getvalue()


class Names(unittest.TestCase):
    def test_a_wildcard_stands_for_exactly_one_label(self):
        self.assertTrue(cs.covers(["*.example.test"], "mailu.example.test"))
        self.assertFalse(cs.covers(["*.example.test"], "example.test"))
        self.assertFalse(cs.covers(["*.example.test"], "a.mailu.example.test"))
        self.assertFalse(cs.covers(["*.example.test"], "mailu.other.test"))

    def test_exact_names_match_without_regard_to_case(self):
        self.assertTrue(cs.covers(["Mailu.Example.test"], "mailu.example.test"))
        self.assertFalse(cs.covers(["livekit.example.test"], "mailu.example.test"))

    def test_the_private_decoder_cpython_ships_is_still_there(self):
        self.assertTrue(hasattr(ssl._ssl, "_test_decode_cert"))


class Choosing(unittest.TestCase):
    def setUp(self):
        self.now = time.time()
        self.wild = make(["DNS:example.test", "DNS:*.example.test"])
        self.own = make([f"DNS:{HOST}"])

    def read(self, *entries):
        return cs.read_acme(write_acme(*entries), WORK)

    def test_a_dedicated_certificate_is_preferred_to_the_wildcard(self):
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]), entry(self.own, HOST))
        self.assertTrue(cs.choose(certs, HOST, self.now).dedicated)

    def test_the_wildcard_is_used_when_there_is_no_dedicated_certificate(self):
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]))
        self.assertFalse(cs.choose(certs, HOST, self.now).dedicated)

    def test_an_expired_dedicated_certificate_is_never_chosen(self):
        # the former behaviour: the individual certificate won even when expired
        short = make([f"DNS:{HOST}"], days=30)
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]), entry(short, HOST))
        chosen = cs.choose(certs, HOST, self.now + 40 * DAY)
        self.assertIsNotNone(chosen)
        self.assertFalse(chosen.dedicated)

    def test_a_dedicated_certificate_close_to_expiry_gives_way_to_the_wildcard(self):
        soon = make([f"DNS:{HOST}"], days=5)
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]), entry(soon, HOST))
        self.assertFalse(cs.choose(certs, HOST, self.now).dedicated)

    def test_nothing_valid_means_nothing_chosen(self):
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]), entry(self.own, HOST))
        self.assertIsNone(cs.choose(certs, HOST, self.now + 120 * DAY))

    def test_a_certificate_for_another_host_is_not_chosen(self):
        other = make(["DNS:livekit.example.test"])
        self.assertIsNone(cs.choose(self.read(entry(other, "livekit.example.test")), HOST, self.now))

    def test_a_key_that_does_not_match_is_refused(self):
        cert, _ = self.own
        _, other_key = make([f"DNS:{HOST}"])
        certs = self.read(entry((cert, other_key), HOST))
        self.assertIn("key", certs[0].problem)
        self.assertIsNone(cs.choose(certs, HOST, self.now))

    def test_a_staging_certificate_is_refused(self):
        staging = make([f"DNS:{HOST}"], org="(STAGING) Let's Encrypt")
        certs = self.read(entry(staging, HOST))
        self.assertIn("staging", certs[0].problem)
        self.assertIsNone(cs.choose(certs, HOST, self.now))

    def test_an_unreadable_entry_does_not_hide_a_good_one(self):
        broken = {"domain": {"main": "x"}, "certificate": "!!!", "key": "!!!"}
        certs = self.read(broken, entry(self.wild, "example.test", ["*.example.test"]))
        self.assertIsNotNone(cs.choose(certs, HOST, self.now))

    def test_the_real_acme_json_shape_is_understood(self):
        # the wildcard entry of Traefik: main = apex, sans = [*.apex]
        certs = self.read(entry(self.wild, "example.test", ["*.example.test"]))
        self.assertEqual(sorted(certs[0].names), ["*.example.test", "example.test"])


class Syncing(unittest.TestCase):
    def setUp(self):
        self.now = time.time()
        self.wild = make(["DNS:example.test", "DNS:*.example.test"])
        self.acme = write_acme(entry(self.wild, "example.test", ["*.example.test"]))

    def test_an_empty_secret_gets_the_certificate(self):
        cluster = FakeCluster()
        status, _ = run(self.acme, cluster, self.now)
        self.assertEqual(status, cs.EXIT_OK)
        self.assertEqual(cluster.published, [serial_of(self.wild[0])])

    def test_a_second_run_changes_nothing(self):
        cluster = FakeCluster()
        run(self.acme, cluster, self.now)
        status, log = run(self.acme, cluster, self.now)
        self.assertEqual(status, cs.EXIT_OK)
        self.assertEqual(len(cluster.published), 1)
        self.assertIn("already holds it", log)

    def test_a_renewal_replaces_the_old_certificate(self):
        old = make(["DNS:example.test", "DNS:*.example.test"], days=20)
        cluster = FakeCluster(current=old[0])
        status, _ = run(self.acme, cluster, self.now)
        self.assertEqual(cluster.published, [serial_of(self.wild[0])])
        self.assertEqual(status, cs.EXIT_OK)

    def test_a_valid_certificate_is_never_replaced_by_one_that_ends_sooner(self):
        longer = make(["DNS:example.test", "DNS:*.example.test"], days=300)
        cluster = FakeCluster(current=longer[0])
        status, log = run(self.acme, cluster, self.now)
        self.assertEqual(cluster.published, [])
        self.assertIn("kept", log)
        self.assertEqual(status, cs.EXIT_OK)

    def test_an_expired_certificate_in_the_secret_is_replaced(self):
        old = make(["DNS:example.test", "DNS:*.example.test"], days=1)
        cluster = FakeCluster(current=old[0])
        run(self.acme, cluster, self.now + 3 * DAY)
        self.assertEqual(cluster.published, [serial_of(self.wild[0])])

    def test_with_nothing_valid_the_secret_is_left_alone_and_the_job_fails(self):
        before = make(["DNS:example.test", "DNS:*.example.test"], days=10)[0]
        cluster = FakeCluster(current=before)
        status, log = run(self.acme, cluster, self.now + 200 * DAY)
        self.assertEqual(status, cs.EXIT_NONE)
        self.assertEqual(cluster.published, [])
        self.assertEqual(cluster.secret, before)
        self.assertIn("ERROR", log)

    def test_a_certificate_about_to_expire_is_published_but_the_job_fails(self):
        status, log = run(self.acme, FakeCluster(), self.now + 80 * DAY)
        self.assertEqual(status, cs.EXIT_SOON)
        self.assertIn("renewal is failing", log)

    def test_a_consumer_that_reads_the_certificate_once_is_restarted_on_change_only(self):
        cluster = FakeCluster()
        run(self.acme, cluster, self.now, restart="deployment/livekit-sfu")
        run(self.acme, cluster, self.now, restart="deployment/livekit-sfu")
        self.assertEqual(cluster.restarted, ["deployment/livekit-sfu"])

    def test_nothing_is_restarted_when_nothing_changed_or_nothing_is_valid(self):
        cluster = FakeCluster(current=make(["DNS:example.test", "DNS:*.example.test"], days=300)[0])
        run(self.acme, cluster, self.now, restart="deployment/livekit-sfu")
        run(self.acme, FakeCluster(), self.now + 200 * DAY, restart="deployment/livekit-sfu")
        self.assertEqual(cluster.restarted, [])

    def test_a_cluster_error_is_reported_not_swallowed(self):
        with self.assertRaises(cs.ClusterError):
            run(self.acme, FakeCluster(fail=True), self.now)

    def test_a_front_that_never_reloads_is_reported_after_waiting(self):
        cluster = FakeCluster()
        run(self.acme, cluster, self.now)
        naps = []
        status, log = run(self.acme, cluster, self.now, probe_target="front:993", probe=lambda *a: ("0BAD", 0), sleep=naps.append)
        self.assertEqual(status, cs.EXIT_NOT_SERVED)
        self.assertIn("did not reload", log)
        self.assertEqual(sum(naps), cs.PROBE_WAIT)

    def test_a_front_that_catches_up_while_we_wait_is_fine(self):
        # the Secret was just published: the pod still serves the old one for a minute
        old = make(["DNS:example.test", "DNS:*.example.test"], days=20)
        answers = iter([serial_of(old[0]), serial_of(old[0]), serial_of(self.wild[0])])
        status, log = run(self.acme, FakeCluster(current=old[0]), self.now, probe_target="front:993",
                          probe=lambda *a: (next(answers), 0), sleep=lambda s: None)
        self.assertEqual(status, cs.EXIT_OK)
        self.assertIn("after 30 s", log)

    def test_a_front_that_cannot_be_reached_is_reported(self):
        def down(*a):
            raise OSError("connection refused")
        status, log = run(self.acme, FakeCluster(), self.now, probe_target="front:993", probe=down, sleep=lambda s: None)
        self.assertEqual(status, cs.EXIT_NOT_SERVED)

    def test_a_front_serving_the_right_certificate_is_fine_at_once(self):
        naps = []
        good = lambda *a: (serial_of(self.wild[0]), 0)
        status, _ = run(self.acme, FakeCluster(), self.now, probe_target="front:993", probe=good, sleep=naps.append)
        self.assertEqual((status, naps), (cs.EXIT_OK, []))

    def test_no_secret_material_is_ever_printed(self):
        cluster = FakeCluster()
        _, log = run(self.acme, cluster, self.now)
        self.assertNotIn("PRIVATE KEY", log)
        self.assertNotIn(base64.b64encode(self.wild[1].encode()).decode()[:40], log)
        self.assertNotIn("BEGIN", log)


if __name__ == "__main__":
    unittest.main()
