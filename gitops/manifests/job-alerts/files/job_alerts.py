#!/usr/bin/env python3
"""Tell the administrators, in Matrix, when a Job of the cluster has failed.

Nothing else in the cluster says so: a CronJob that fails (a backup, the DynDNS
update, the certificate sync) leaves a failed Job behind and nobody looks. This
runs every few minutes, finds the Jobs that failed, and posts one message per
Job in the administrators' room (#admins by default), once.

  - read-only on the cluster (Jobs and Pods); the only thing it writes is its own
    ConfigMap, the list of Jobs already announced;
  - the message carries the Job's name, its CronJob, why it failed and the exit
    code, never a line of its logs (they can hold anything, and a room is read by
    several people): the administrator reads them with kubectl;
  - only failures of the last day are announced, at most MAX_MESSAGES per run, so
    a first run on a cluster with old failed Jobs does not flood the room;
  - when Matrix cannot be reached nothing is marked announced: the next run
    retries, and this Job failing is itself announced once Matrix is back.

Exit status: 0 nothing to say or everything said; 1 the cluster or Matrix did not answer.
Python standard library only; kubectl for the cluster.
"""

import argparse
import base64
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone

HOUR = 3600
MAX_AGE_HOURS = 24
MAX_MESSAGES = 5
REASONS = {
    "BackoffLimitExceeded": "trop d'essais ratés",
    "DeadlineExceeded": "délai dépassé",
}


class AlertError(Exception):
    pass


@dataclass
class FailedJob:
    namespace: str
    name: str
    uid: str
    cronjob: str
    reason: str
    failed_at: float
    exit_code: int


def timestamp(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def failed_jobs(jobs, pods):
    """The Jobs carrying a Failed condition, with the exit code of their pods."""
    codes = {}
    for pod in pods.get("items", []):
        meta = pod["metadata"]
        job = (meta.get("labels") or {}).get("job-name")
        if not job:
            continue
        for status in (pod.get("status") or {}).get("containerStatuses") or []:
            terminated = (status.get("state") or {}).get("terminated") or {}
            if terminated.get("exitCode"):
                codes[(meta["namespace"], job)] = terminated["exitCode"]
    found = []
    for job in jobs.get("items", []):
        meta = job["metadata"]
        condition = next((c for c in (job.get("status") or {}).get("conditions") or []
                          if c.get("type") == "Failed" and c.get("status") == "True"), None)
        if condition is None:
            continue
        owner = next((o["name"] for o in meta.get("ownerReferences") or [] if o.get("kind") == "CronJob"), "")
        found.append(FailedJob(
            namespace=meta["namespace"], name=meta["name"], uid=meta["uid"], cronjob=owner,
            reason=condition.get("reason", ""),
            failed_at=timestamp(condition["lastTransitionTime"]) if condition.get("lastTransitionTime") else 0.0,
            exit_code=codes.get((meta["namespace"], meta["name"]), 0)))
    return found


def to_announce(failed, announced, now, max_age_hours=MAX_AGE_HOURS):
    fresh = [j for j in failed if j.uid not in announced and now - j.failed_at <= max_age_hours * HOUR]
    return sorted(fresh, key=lambda j: j.failed_at)


def message(job):
    what = f"{job.namespace}/{job.cronjob}" if job.cronjob else f"{job.namespace}/{job.name}"
    why = REASONS.get(job.reason, job.reason or "échec")
    code = f", code de sortie {job.exit_code}" if job.exit_code else ""
    return (f"[MyOwn Alerte] Tâche en échec : {what} ({why}{code}). "
            f"Détail : kubectl logs -n {job.namespace} job/{job.name}")


# --------------------------------------------------------------------------

class Cluster:
    def __init__(self, kubectl="kubectl"):
        self.kubectl = kubectl

    def run(self, args, stdin=None):
        proc = subprocess.run([self.kubectl, *args], input=stdin, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            raise AlertError(f"kubectl {' '.join(args[:3])} : {proc.stderr.strip()[:200]}")
        return proc.stdout

    def jobs_and_pods(self):
        return (json.loads(self.run(["get", "jobs", "-A", "-o", "json"])),
                json.loads(self.run(["get", "pods", "-A", "-l", "job-name", "-o", "json"])))

    def bot(self):
        data = json.loads(self.run(["get", "secret", "tuwunel-bot", "-n", "tuwunel", "-o", "json"]))["data"]
        return base64.b64decode(data["username"]).decode(), base64.b64decode(data["password"]).decode()

    def announced(self, namespace, name):
        proc = subprocess.run([self.kubectl, "get", "configmap", name, "-n", namespace, "-o", "json"],
                              capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            if "NotFound" in proc.stderr:
                return set()
            raise AlertError(proc.stderr.strip()[:200])
        return set(json.loads((json.loads(proc.stdout).get("data") or {}).get("announced", "[]")))

    def save_announced(self, namespace, name, uids):
        manifest = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": name, "namespace": namespace},
                    "data": {"announced": json.dumps(sorted(uids))}}
        self.run(["apply", "-f", "-"], stdin=json.dumps(manifest))


class Matrix:
    def __init__(self, base, user, password, alias):
        self.base, self.user, self.password, self.alias = base.rstrip("/"), user, password, alias
        self.token = None

    def call(self, method, path, body=None):
        request = urllib.request.Request(
            self.base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"})
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return json.loads(response.read() or b"{}")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            if isinstance(exc, urllib.error.HTTPError):
                exc.close()
            raise AlertError(f"Matrix {method} {path.split('?')[0].split('/')[-1]} : {exc}") from None

    def open(self):
        self.token = self.call("POST", "/_matrix/client/v3/login", {
            "type": "m.login.password", "identifier": {"type": "m.id.user", "user": self.user},
            "password": self.password, "initial_device_display_name": "myown-job-alerts"})["access_token"]
        alias = urllib.parse.quote(self.alias)
        self.room = self.call("GET", f"/_matrix/client/v3/directory/room/{alias}")["room_id"]

    def send(self, text, txn):
        room = urllib.parse.quote(self.room)
        self.call("PUT", f"/_matrix/client/v3/rooms/{room}/send/m.room.message/{txn}",
                  {"msgtype": "m.text", "body": text})

    def close(self):
        try:
            self.call("POST", "/_matrix/client/v3/logout", {})
        except AlertError:
            pass  # a device left behind is harmless, an exception here would hide what was sent


def run(args, cluster, now=None, matrix_factory=Matrix, out=print):
    now = time.time() if now is None else now
    jobs, pods = cluster.jobs_and_pods()
    failed = failed_jobs(jobs, pods)
    announced = cluster.announced(args.state_namespace, args.state_name)
    fresh = to_announce(failed, announced, now, args.max_age_hours)
    if not fresh:
        out(f"{len(failed)} failed Job(s), none new")
        return 0

    texts = [(j, message(j)) for j in fresh[:args.max_messages]]
    if len(fresh) > args.max_messages:
        rest = len(fresh) - args.max_messages
        texts.append((None, f"[MyOwn Alerte] … et {rest} autre(s) tâche(s) en échec : kubectl get jobs -A"))
    if args.dry_run:
        for _, text in texts:
            out(f"(dry run) {text}")
        return 0

    user, password = cluster.bot()
    matrix = matrix_factory(args.tuwunel_url, user, password, f"{args.room}:{args.domain}")
    sent = set()
    try:
        matrix.open()
        for job, text in texts:
            matrix.send(text, f"jobalert-{(job.uid if job else 'rest-' + fresh[args.max_messages].uid)}")
            out(f"announced: {text}")
            sent.update(j.uid for j in ([job] if job else fresh[args.max_messages:]))
    finally:
        # what was said stays said even if a later message failed: no duplicate on retry
        if sent:
            still_there = {j.uid for j in failed}
            cluster.save_announced(args.state_namespace, args.state_name, (announced | sent) & still_there)
        matrix.close()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--domain", required=True)
    parser.add_argument("--room", default="#admins", help="alias of the room, without the domain")
    parser.add_argument("--tuwunel-url", default="http://tuwunel.tuwunel.svc.cluster.local:8008")
    parser.add_argument("--state-namespace", default="job-alerts")
    parser.add_argument("--state-name", default="job-alerts-state")
    parser.add_argument("--max-age-hours", type=int, default=MAX_AGE_HOURS)
    parser.add_argument("--max-messages", type=int, default=MAX_MESSAGES)
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--dry-run", action="store_true", help="say what would be announced, send and save nothing")
    args = parser.parse_args(argv)
    try:
        return run(args, Cluster(args.kubectl))
    except AlertError as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
