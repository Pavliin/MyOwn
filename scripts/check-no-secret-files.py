#!/usr/bin/env python3
"""Garde-fou : aucun fichier secret dans le dépôt, même chiffré.

Depuis le 2026-11-28, les secrets d'une installation vivent dans son cluster
(scripts/lib/cluster-secrets.py), sa sauvegarde des secrets et sa copie hors
machine (scripts/secrets-usb.sh) — jamais dans ce dépôt public, qui reste le
même pour tous les foyers. Ce script refuse :

  - un fichier SOPS (`*.sops.yaml`, `.sops.yaml`) ou une clé age ;
  - une clé privée PEM, une config WireGuard avec `PrivateKey`, une clé age
    (`AGE-SECRET-KEY-`) dans n'importe quel fichier texte.

Il n'affiche jamais le contenu trouvé, seulement le fichier et la raison.

Usage :
  scripts/check-no-secret-files.py            # tous les fichiers suivis par git
  scripts/check-no-secret-files.py --staged   # ceux de l'index (hook pre-commit)
"""
import re
import subprocess
import sys

NAMES = re.compile(r"(^|/)(\.sops\.yaml|[^/]*\.sops\.ya?ml|[^/]*\.age|keys\.txt)$")
CONTENT = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "clé privée PEM"),
    (re.compile(r"^\s*PrivateKey\s*=\s*[A-Za-z0-9+/]{42,}={0,2}\s*$", re.M), "clé privée WireGuard"),
    (re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}"), "clé privée age"),
]
# Ce fichier décrit les motifs qu'il cherche : seul exempté.
SELF = "scripts/check-no-secret-files.py"


def git(*args, text=True):
    return subprocess.check_output(["git", *args], text=text)


def main(argv):
    staged = argv[:1] == ["--staged"]
    if staged:
        paths = [p for p in git("diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if p]
        read = lambda p: subprocess.check_output(["git", "show", f":{p}"])  # noqa: E731
    else:
        paths = [p for p in git("ls-files").splitlines() if p]
        read = lambda p: open(p, "rb").read()  # noqa: E731
    problems = []
    for p in paths:
        if p == SELF:
            continue
        if NAMES.search(p):
            problems.append(f"{p} : fichier de secrets (SOPS ou age) — les secrets vivent dans le cluster")
            continue
        try:
            text = read(p).decode("utf-8")
        except (UnicodeDecodeError, FileNotFoundError, subprocess.CalledProcessError):
            continue  # binaire ou supprimé
        for pattern, label in CONTENT:
            if pattern.search(text):
                problems.append(f"{p} : {label}")
    for line in problems:
        print(f"REFUSÉ  {line}", file=sys.stderr)
    print(f"{len(paths)} fichier(s) vérifié(s), {len(problems)} refusé(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
