#!/usr/bin/env python3
"""Publish the Let's Encrypt certificate Traefik holds to one consumer's Secret.

Traefik is the only ACME client of the cluster: it keeps every certificate it
obtained in /data/acme.json. Mailu's `front` (IMAPS/SMTPS) and LiveKit's TURN/TLS
listener need the certificate as a file, so this job copies the right one into
a kubernetes.io/tls Secret. It runs unattended, daily, with the right to write
that Secret, so it errs on the side of changing nothing:

  - a certificate is only published if it is valid now, covers the host, is
    not from the Let's Encrypt staging CA, and its private key matches it;
  - a valid certificate is never replaced by one that expires earlier, nor by
    an expired one (the former version preferred an individual certificate
    even when it had expired, and would have published it);
  - when a dedicated certificate (no wildcard) is valid with a week to spare it
    is preferred over the wildcard: a key that leaks from an internet-facing
    service then only impersonates that one host. Otherwise the wildcard is used;
  - nothing secret is ever printed.

Exit status (any non-zero makes the Job fail, which is what makes it visible):
  0  up to date and comfortably valid
  1  no usable certificate in acme.json: nothing was changed
  2  published, but it expires soon: Traefik's renewals are not working
  3  the consumer serves another certificate than the Secret holds
  4  the cluster could not be reached or answered unexpectedly

Python standard library only (the image has no openssl and no cryptography).
Certificates are read with ssl._ssl._test_decode_cert, the private helper CPython's
own test suite uses; the test file of this repo fails if it ever disappears.
"""

import argparse
import base64
import binascii
import json
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

DAY = 86400
# Traefik renews 30 days before expiry. Under WARN_DAYS left means two weeks of
# failed renewals: say so loudly while there is still time to act.
WARN_DAYS = 14
# A dedicated certificate must have at least this long left to be preferred
# over the wildcard (otherwise a stuck renewal of it would leave us with less).
PREFER_DEDICATED_DAYS = 7
# A new certificate takes a while to reach the consumer: the kubelet refreshes a
# mounted Secret within a minute or two, then front's certwatcher reloads nginx.
# Seen on the dev cluster, where a check made a few minutes too early cried wolf.
PROBE_WAIT = 150
PROBE_EVERY = 15

EXIT_OK, EXIT_NONE, EXIT_SOON, EXIT_NOT_SERVED, EXIT_CLUSTER = 0, 1, 2, 3, 4


class ClusterError(Exception):
    pass


@dataclass
class Cert:
    main: str
    names: list = field(default_factory=list)
    not_after: float = 0.0
    serial: str = ""
    issuer: str = ""
    cert_pem: str = ""
    key_pem: str = ""
    problem: str = ""

    @property
    def dedicated(self):
        return not any(n.startswith("*.") for n in self.names)


# --------------------------------------------------------------------------
# reading certificates

def decode_pem(pem_text, workdir):
    """(names, not_after, serial, issuer) of the first certificate of a PEM."""
    path = Path(workdir) / "decode.pem"
    path.write_text(pem_text)
    path.chmod(0o600)
    try:
        info = ssl._ssl._test_decode_cert(str(path))
    finally:
        path.unlink(missing_ok=True)
    names = [value for kind, value in info.get("subjectAltName", ()) if kind == "DNS"]
    issuer = " ".join(value for rdn in info.get("issuer", ()) for _, value in rdn)
    return names, float(ssl.cert_time_to_seconds(info["notAfter"])), str(info.get("serialNumber", "")), issuer


def key_matches(cert_pem, key_pem, workdir):
    cert_file, key_file = Path(workdir) / "chain.pem", Path(workdir) / "key.pem"
    cert_file.write_text(cert_pem)
    key_file.write_text(key_pem)
    key_file.chmod(0o600)
    try:
        ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(str(cert_file), str(key_file))
        return True
    except ssl.SSLError:
        return False
    finally:
        cert_file.unlink(missing_ok=True)
        key_file.unlink(missing_ok=True)


def read_acme(acme_path, workdir):
    """Every certificate of acme.json, each one assessed (problem set if unusable)."""
    data = json.loads(Path(acme_path).read_text())
    certs = []
    for body in data.values():
        for entry in (body or {}).get("Certificates") or []:
            domain = entry.get("domain") or {}
            cert = Cert(main=domain.get("main", "?"))
            try:
                cert.cert_pem = base64.b64decode(entry["certificate"], validate=True).decode()
                cert.key_pem = base64.b64decode(entry["key"], validate=True).decode()
                cert.names, cert.not_after, cert.serial, cert.issuer = decode_pem(cert.cert_pem, workdir)
            except (KeyError, ValueError, binascii.Error, ssl.SSLError):
                cert.problem = "unreadable entry"
            else:
                if "STAGING" in cert.issuer.upper():
                    cert.problem = "issued by the Let's Encrypt staging CA"
                elif not key_matches(cert.cert_pem, cert.key_pem, workdir):
                    cert.problem = "private key does not match the certificate"
            certs.append(cert)
    return certs


def covers(names, host):
    host = host.lower()
    for name in names:
        name = name.lower()
        if name == host:
            return True
        # a wildcard stands for exactly one label
        if name.startswith("*.") and "." in host and host.split(".", 1)[1] == name[2:]:
            return True
    return False


def choose(certs, host, now):
    """The certificate to publish for `host`, or None when there is no usable one."""
    valid = [c for c in certs if not c.problem and covers(c.names, host) and c.not_after > now]
    if not valid:
        return None
    preferred = [c for c in valid if c.dedicated and c.not_after - now >= PREFER_DEDICATED_DAYS * DAY]
    return max(preferred or valid, key=lambda c: c.not_after)


# --------------------------------------------------------------------------
# the cluster

class Cluster:
    def __init__(self, kubectl="kubectl"):
        self.kubectl = kubectl

    def _run(self, args, stdin=None):
        proc = subprocess.run([self.kubectl, *args], input=stdin, capture_output=True, text=True, timeout=60)
        return proc

    def current_cert(self, namespace, name):
        """The tls.crt now in the Secret, or None when the Secret does not exist."""
        proc = self._run(["get", "secret", name, "-n", namespace, "-o", "json"])
        if proc.returncode != 0:
            if "NotFound" in proc.stderr:
                return None
            raise ClusterError(proc.stderr.strip() or "kubectl get secret failed")
        raw = (json.loads(proc.stdout).get("data") or {}).get("tls.crt")
        return base64.b64decode(raw).decode() if raw else None

    def publish(self, namespace, name, cert):
        manifest = {
            "apiVersion": "v1", "kind": "Secret", "type": "kubernetes.io/tls",
            "metadata": {"name": name, "namespace": namespace},
            "data": {
                "tls.crt": base64.b64encode(cert.cert_pem.encode()).decode(),
                "tls.key": base64.b64encode(cert.key_pem.encode()).decode(),
            },
        }
        proc = self._run(["apply", "-f", "-"], stdin=json.dumps(manifest))
        if proc.returncode != 0:
            raise ClusterError("kubectl apply failed: " + proc.stderr.strip()[:300])

    def restart(self, namespace, target):
        proc = self._run(["rollout", "restart", target, "-n", namespace])
        if proc.returncode != 0:
            raise ClusterError("kubectl rollout restart failed: " + proc.stderr.strip()[:300])


def served_leaf(hostport, server_name, workdir):
    """(serial, not_after) of the certificate a TLS endpoint presents right now."""
    host, port = hostport.rsplit(":", 1)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # we only read what it serves, we trust nothing from it
    with socket.create_connection((host, int(port)), timeout=10) as raw:
        with context.wrap_socket(raw, server_hostname=server_name) as tls:
            pem = ssl.DER_cert_to_PEM_cert(tls.getpeercert(binary_form=True))
    _, not_after, serial, _ = decode_pem(pem, workdir)
    return serial, not_after


# --------------------------------------------------------------------------

def days(seconds):
    return int(seconds // DAY)


def sync(args, cluster, now=None, probe=served_leaf, out=print, sleep=time.sleep, probe_wait=PROBE_WAIT):
    now = time.time() if now is None else now
    with tempfile.TemporaryDirectory() as workdir:
        certs = read_acme(args.acme, workdir)
        for c in certs:
            state = c.problem or ("expired" if c.not_after <= now else f"valid {days(c.not_after - now)} days")
            out(f"  acme.json: {c.main} names={','.join(c.names) or '-'} -> {state}")

        best = choose(certs, args.host, now)
        if best is None:
            out(f"ERROR: no usable certificate for {args.host} in acme.json, nothing changed")
            return EXIT_NONE
        left = best.not_after - now
        out(f"selected: {best.main} ({'dedicated' if best.dedicated else 'wildcard'}), {days(left)} days left")

        current_pem = cluster.current_cert(args.namespace, args.secret)
        current = None
        if current_pem:
            try:
                names, not_after, serial, _ = decode_pem(current_pem, workdir)
                current = Cert(main="current", names=names, not_after=not_after, serial=serial)
            except (ValueError, ssl.SSLError):
                out("current Secret holds an unreadable certificate: it will be replaced")

        usable = current is not None and covers(current.names, args.host) and current.not_after > now
        if usable and current.serial == best.serial:
            published = False
            out(f"{args.namespace}/{args.secret} already holds it")
        elif usable and current.not_after > best.not_after:
            published = False
            out(f"{args.namespace}/{args.secret} holds a certificate valid longer ({days(current.not_after - now)} days): kept")
        else:
            cluster.publish(args.namespace, args.secret, best)
            published = True
            out(f"published to {args.namespace}/{args.secret}")
            if args.restart:
                cluster.restart(args.namespace, args.restart)
                out(f"restarted {args.restart} (it reads the certificate once, at startup)")

        status = EXIT_OK
        if args.probe:
            wanted = best.serial if published else current.serial
            served, waited = None, 0
            while True:
                try:
                    served, _ = probe(args.probe, args.host, workdir)
                except (OSError, ssl.SSLError, ValueError) as exc:
                    served = None
                    out(f"could not read the certificate served on {args.probe}: {exc}")
                if served == wanted or waited >= probe_wait:
                    break
                sleep(PROBE_EVERY)
                waited += PROBE_EVERY
            if served == wanted:
                out(f"{args.probe} serves the published certificate" + (f" (after {waited} s)" if waited else ""))
            else:
                out(f"ERROR: {args.probe} does not serve the certificate of the Secret {waited} s after it was published: the consumer did not reload it")
                status = EXIT_NOT_SERVED

        if status == EXIT_OK and left < WARN_DAYS * DAY:
            out(f"ERROR: the certificate expires in {days(left)} days (Traefik renews 30 days before): its renewal is failing, see the Traefik logs")
            status = EXIT_SOON
        return status


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--acme", default="/data/acme.json", help="Traefik's acme.json")
    parser.add_argument("--host", required=True, help="name the certificate must cover")
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--secret", required=True)
    parser.add_argument("--probe", help="HOST:PORT of a TLS endpoint that must serve the published certificate")
    parser.add_argument("--restart", help="KIND/NAME in the same namespace to restart when the certificate changes")
    parser.add_argument("--kubectl", default="kubectl")
    args = parser.parse_args(argv)
    try:
        return sync(args, Cluster(args.kubectl))
    except ClusterError as exc:
        print(f"ERROR: {exc}")
        return EXIT_CLUSTER
    except (OSError, ValueError, KeyError, AttributeError) as exc:
        print(f"ERROR: unexpected {type(exc).__name__}: {exc}")
        return EXIT_CLUSTER


if __name__ == "__main__":
    sys.exit(main())
