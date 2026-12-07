"""Run an approved verification task from a disposable, independently controlled checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from host import digest, encode, require
from provenance import snapshot
from qualify import read


def run(task, checkout, log_path):
    require(digest(encode(snapshot(checkout))) == task["sha256"], "verification checkout differs from candidate")
    require(not log_path.resolve().is_relative_to(checkout), "write the test log outside the checkout")
    if "analyzerSha256" in task:
        from clone_review import analyzer_fingerprint
        require(analyzer_fingerprint(task["command"]) == task["analyzerSha256"], "duplicate analyzer changed")
    # The observer runs this under the test account. The child receives no host credentials.
    allowed = {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "DOTNET_ROOT", "TEMP", "TMP", "TMPDIR"}
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    with log_path.open("x+b") as output:
        test = subprocess.run(task["command"], cwd=checkout, env=env, stdin=subprocess.DEVNULL,
                              stdout=output, stderr=subprocess.STDOUT, timeout=300)
        output.seek(0)
        log = hashlib.sha256()
        for chunk in iter(lambda: output.read(65536), b""):
            log.update(chunk)
    require(digest(encode(snapshot(checkout))) == task["sha256"], "test changed candidate bytes")
    if "analyzerSha256" in task:
        require(analyzer_fingerprint(task["command"]) == task["analyzerSha256"], "duplicate analyzer changed")
    return dict(task, exitCode=test.returncode, outputSha256=log.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", type=Path, required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    arguments = parser.parse_args()
    print(json.dumps(run(read(arguments.task), arguments.checkout.resolve(), arguments.log)))
