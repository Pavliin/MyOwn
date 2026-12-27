#!/usr/bin/env python3
"""Tell the administrators, in Matrix, when a Job has failed or a backup is overdue.

Nothing else in the cluster says so: a CronJob that fails (a backup, the DynDNS
update, the certificate sync) leaves a failed Job behind and nobody looks. This
runs every few minutes, finds the Jobs that failed, and posts one message per
Job in the administrators' room (#admins by default), once.

  - a backup that never starts leaves no failed Job, so the backup CronJobs (by
    name, --backup-names) are also checked the other way round: no success for
    BACKUP_MAX_AGE_HOURS is announced once, then again every REMIND_DAYS while it
    lasts. A backup whose Job just failed is not announced twice;
  - read-only on the cluster (Jobs, CronJobs and Pods); the only thing it writes is its own
    ConfigMap, the list of what was already announced;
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
import re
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
BACKUP_NAMES = r"(-restic-backup|-noeud-ami)$"
BACKUP_MAX_AGE_HOURS = 26  # daily backups: one day, plus two hours for a slow one
REMIND_DAYS = 7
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


@dataclass
class OverdueBackup:
    namespace: str
    name: str
    uid: str  # of this silence, not of the CronJob: a success starts a new one
    hours: int
    succeeded: bool  # has it ever, as far as the cluster remembers
    suspended: bool
    running: bool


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
        found.append(FailedJob(
            namespace=meta["namespace"], name=meta["name"], uid=meta["uid"], cronjob=cronjob_of(job)[1],
            reason=condition.get("reason", ""),
            failed_at=timestamp(condition["lastTransitionTime"]) if condition.get("lastTransitionTime") else 0.0,
            exit_code=codes.get((meta["namespace"], meta["name"]), 0)))
    return found


def cronjob_of(job):
    owner = next((o["name"] for o in job["metadata"].get("ownerReferences") or [] if o.get("kind") == "CronJob"), "")
    return job["metadata"]["namespace"], owner


def overdue_backups(cronjobs, jobs, failed, now, names=BACKUP_NAMES, max_age_hours=BACKUP_MAX_AGE_HOURS):
    """The backup CronJobs without a success for max_age_hours, whatever the reason."""
    # A Job started by hand (kubectl create job --from) does not update the
    # CronJob's status: its success is read from the Job itself.
    by_hand = {}
    for job in jobs.get("items", []):
        done = (job.get("status") or {}).get("completionTime")  # only set on success
        if done:
            by_hand[cronjob_of(job)] = max(by_hand.get(cronjob_of(job), 0.0), timestamp(done))
    just_failed = {(j.namespace, j.cronjob) for j in failed if now - j.failed_at <= max_age_hours * HOUR}
    found = []
    for cronjob in cronjobs.get("items", []):
        meta, status = cronjob["metadata"], cronjob.get("status") or {}
        key = (meta["namespace"], meta["name"])
        if not re.search(names, meta["name"]) or key in just_failed:
            continue
        last = status.get("lastSuccessfulTime")
        success = max(timestamp(last) if last else 0.0, by_hand.get(key, 0.0))
        since = success or timestamp(meta["creationTimestamp"])
        late = now - since - max_age_hours * HOUR
        if late <= 0:
            continue
        reminder = int(late // (REMIND_DAYS * 24 * HOUR))
        found.append(OverdueBackup(
            namespace=meta["namespace"], name=meta["name"], uid=f"backup-{meta['uid']}-{int(since)}-{reminder}",
            hours=int((now - since) // HOUR), succeeded=bool(success),
            suspended=bool((cronjob.get("spec") or {}).get("suspend")), running=bool(status.get("active"))))
    return sorted(found, key=lambda b: -b.hours)


def to_announce(failed, announced, now, max_age_hours=MAX_AGE_HOURS):
    fresh = [j for j in failed if j.uid not in announced and now - j.failed_at <= max_age_hours * HOUR]
    return sorted(fresh, key=lambda j: j.failed_at)


def message(job):
    what = f"{job.namespace}/{job.cronjob}" if job.cronjob else f"{job.namespace}/{job.name}"
    why = REASONS.get(job.reason, job.reason or "échec")
    code = f", code de sortie {job.exit_code}" if job.exit_code else ""
    return (f"[MyOwn Alerte] Tâche en échec : {what} ({why}{code}). "
            f"Détail : kubectl logs -n {job.namespace} job/{job.name}")


def overdue_message(backup):
    since = (f"aucune réussite depuis {backup.hours} h" if backup.succeeded
             else f"jamais réussie depuis sa création, il y a {backup.hours} h")
    why = ("elle est suspendue" if backup.suspended
           else "une exécution est en cours et ne se termine pas" if backup.running
           else "elle ne démarre pas")
    return (f"[MyOwn Alerte] Sauvegarde en retard : {backup.namespace}/{backup.name} ({since}, {why}). "
            f"Détail : kubectl describe cronjob -n {backup.namespace} {backup.name}")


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

    def cronjobs(self):
        return json.loads(self.run(["get", "cronjobs", "-A", "-o", "json"]))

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
    overdue = overdue_backups(cluster.cronjobs(), jobs, failed, now, args.backup_names, args.backup_max_age_hours)
    # overdue backups first: a flood of failed Jobs must not hide them
    fresh = [(b, overdue_message(b)) for b in overdue if b.uid not in announced]
    fresh += [(j, message(j)) for j in to_announce(failed, announced, now, args.max_age_hours)]
    if not fresh:
        out(f"{len(failed)} failed Job(s), {len(overdue)} overdue backup(s), none new")
        return 0

    texts, rest = fresh[:args.max_messages], fresh[args.max_messages:]
    if rest:
        texts.append((None, f"[MyOwn Alerte] … et {len(rest)} autre(s) alerte(s) : kubectl get jobs,cronjobs -A"))
    if args.dry_run:
        for _, text in texts:
            out(f"(dry run) {text}")
        return 0

    user, password = cluster.bot()
    matrix = matrix_factory(args.tuwunel_url, user, password, f"{args.room}:{args.domain}")
    sent = set()
    try:
        matrix.open()
        for item, text in texts:
            matrix.send(text, f"jobalert-{(item.uid if item else 'rest-' + rest[0][0].uid)}")
            out(f"announced: {text}")
            sent.update([item.uid] if item else [i.uid for i, _ in rest])
    finally:
        # what was said stays said even if a later message failed: no duplicate on retry
        if sent:
            still_there = {i.uid for i in [*failed, *overdue]}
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
    parser.add_argument("--backup-names", default=BACKUP_NAMES, help="regular expression naming the backup CronJobs")
    parser.add_argument("--backup-max-age-hours", type=float, default=BACKUP_MAX_AGE_HOURS)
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
