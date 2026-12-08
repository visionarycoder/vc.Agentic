"""Resolve protected candidates, independent executions and approvals at acceptance."""
from pathlib import Path
import subprocess

from construction import check_inputs, hash_value, named, principal
from files import revision, target
from host import digest, encode, require
from qualify import read


def snapshot(suite):
    def git(*args):
        return subprocess.check_output(["git", "-C", suite, *args], stderr=subprocess.PIPE, timeout=15)

    require(Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() == suite,
            "candidate checkout must be a Git root")
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode().split("\0")
    return {name: revision(target(suite, name)) for name in sorted(set(names) - {""})}


def inherited_contributors(state, job):
    item = job["item"]
    baseline = job["baseline"]
    return {effect["principal"] for effect in state.get("sourceEffects", {}).values()
            if effect["state"] == "applied" and effect.get("sequence", 0) <= job["baselineSequence"]
            and (effect["item"] == item or item in effect.get("verifies", ()))
            and baseline.get(effect["path"]) == effect["sha256"]}


def freeze(suite, grant, state, request, decision):
    require(request.keys() == {"id"}, "expected completed construction assignment")
    job = state["jobs"][request["id"]]
    require(job.get("construction") and job["state"] == "running" and job["evidence"] == decision,
            "stage the confirmed construction effects first")
    test_jobs = [test for test in state["jobs"].values()
                 if job["item"] in test.get("construction", {}).get("verifies", [])]
    require(all(test["state"] == "submitted" and test["evidence"] == decision for test in test_jobs),
            "finish the approved test assignments before freezing")
    for member in [job, *test_jobs]:
        check_inputs(suite, member["construction"])
    ids = {job["id"], *(test["id"] for test in test_jobs)}
    effects = [v for v in state.get("sourceEffects", {}).values()
               if v["assignment"] in ids and v["state"] != "cancelled"
               and v["execution"] == state["jobs"][v["assignment"]]["assignment"]["execution"]]
    require(any(v["assignment"] == job["id"] for v in effects) and
            all(v["state"] == "applied" for v in effects), "missing or unresolved construction effects")
    observed = snapshot(suite)
    expected = dict(job["baseline"])
    subsequent = [(v.get("sequence", 0), v["path"], v["sha256"])
                  for v in effects if v["state"] == "applied"]
    publications = [v for v in state["proposals"].values()
                    if "published" in v and v.get("sequence", 0) > job["baselineSequence"]]
    subsequent.extend((v["sequence"], v["path"], v["published"]) for v in publications)
    for sequence, path, sha256 in sorted(subsequent):
        if sequence > job["baselineSequence"]:
            expected[path] = sha256
    require(all(observed.get(v["path"]) == v["sha256"] for v in effects), "construction effects were superseded")
    require(all(expected.get(path) == observed.get(path) for path in expected.keys() | observed.keys()),
            "candidate differs from the approved construction effects")
    sha256 = digest(encode(observed))
    contributors = sorted({v["principal"] for v in effects}
                          | {principal(grant, v["owner"]) for v in publications}
                          | inherited_contributors(state, job))
    execution = job["assignment"]["execution"]
    record_sha256 = digest(encode(dict(sha256=sha256, execution=execution, contributors=contributors)))
    reference = f"candidate/{job['id']}/{record_sha256}@{state['generation']}"
    reviewers = {"agent/po", "agent/sa", "agent/ea", state["constructionApprovals"][job["planSha256"]]["actor"]} - {"agent/ta"}
    reviewers.update(grant.get("candidateReviewers", {}).get(job["id"], []))
    require(reviewers <= grant["operators"].keys() and "agent/ta" not in reviewers,
            "register all responsible candidate review authorities")
    item = dict(reference=reference, item=job["item"], sha256=sha256, decision=decision, contributors=contributors,
                reviewers=sorted(reviewers),
                generation=state["generation"], execution=execution)
    if migration := job["construction"].get("migration"):
        script = migration["script"]
        require(any(v["assignment"] == job["id"] and v["path"] == script for v in effects),
                "migration candidate lacks the approved script effect")
        item["migration"] = dict(migration, scriptSha256=observed[script],
                                 owner=state["constructionApprovals"][job["planSha256"]]["actor"])
    require(state.setdefault("candidates", {}).setdefault(reference, item) == item, "candidate evidence changed")
    return item


def candidate(suite, state, reference, decision):
    item = state.get("candidates", {}).get(reference)
    require(item and item["decision"] == decision and item["generation"] == state["generation"]
            and digest(encode(snapshot(suite))) == item["sha256"],
            "missing or superseded candidate bytes")
    job_id = reference.removeprefix("candidate/").rsplit("/", 1)[0]
    job = state["jobs"].get(job_id)
    require(job and job.get("construction") and job["item"] == item["item"]
            and item.get("execution", job["assignment"]["execution"]) == job["assignment"]["execution"],
            "candidate construction execution changed")
    require(inherited_contributors(state, job) <= set(item["contributors"]),
            "retained contributor lineage requires a fresh candidate")
    return item


def independent(grant, item, *actors):
    identities = {principal(grant, actor) for actor in actors}
    require(len(identities) == len(actors) and not identities.intersection(item["contributors"]),
            "verification must be independent of contributors and other reviewers")


def design(suite, grant, state, request, decision):
    require(request.keys() == {"id", "candidate", "worker", "command"} and named(request["id"])
            and request["worker"] in grant["agents"], "expected test assignment, candidate, worker, and command")
    argv = request["command"]
    require(isinstance(argv, list) and argv and all(isinstance(arg, str) and arg and "\0" not in arg for arg in argv)
            and Path(argv[0]).is_absolute(),
            "test command must have an absolute executable and literal arguments")
    item = candidate(suite, state, request["candidate"], decision)
    require("agent/observer" in grant["operators"] and "agent/ta" in grant["operators"],
            "register a separate observer and Test Architect")
    independent(grant, item, request["worker"], "agent/observer", "agent/ta")
    approval = dict(request, sha256=item["sha256"], generation=state["generation"])
    if "migration" in item:
        approval["migration"] = item["migration"]
    from clone_review import analyzer_fingerprint, duplicate_analyzer
    if len(argv) > 1 and Path(argv[1]) == Path(duplicate_analyzer()[1]):
        approval["analyzerSha256"] = analyzer_fingerprint(argv)
    require(state.setdefault("verificationPlans", {}).setdefault(request["id"], approval) == approval,
            "verification plan changed, use a new assignment")
    return approval


def verification_assignment(suite, grant, state, key, worker, reference, decision):
    approval = state.get("verificationPlans", {}).get(key)
    require(approval and approval["candidate"] == reference and approval["worker"] == worker
            and approval["generation"] == state["generation"], "missing Test Architect verification plan")
    item = candidate(suite, state, reference, decision)
    independent(grant, item, worker, "agent/observer", "agent/ta")
    return {k: approval[k] for k in ("candidate", "sha256", "command", "analyzerSha256", "migration") if k in approval}


def task(suite, grant, actor, state, request, decision, now):
    require(request.keys() == {"id"} and named(request["id"]), "expected verification assignment ID")
    job = state["jobs"][request["id"]]
    require(actor in (job["to"], "agent/observer") and job.get("verification")
            and job["state"] == "running" and job["until"] > now
            and job["executor"] == job["to"] and job["evidence"] == decision
            and job["generation"] == state["generation"], "no current independent verification dispatch")
    spec = job["verification"]
    item = candidate(suite, state, spec["candidate"], decision)
    independent(grant, item, job["to"], "agent/observer", "agent/ta")
    return dict(id=job["id"], execution=job["assignment"]["execution"], **spec)


def observe(home, suite, grant, state, observation, decision, now):
    expected = task(suite, grant, "agent/observer", state, {"id": observation["id"]}, decision, now)
    require(observation.keys() == expected.keys() | {"exitCode", "outputSha256"}, "invalid controlled result")
    require(all(observation[k] == v for k, v in expected.items()) and type(observation["exitCode"]) is int
            and hash_value(observation["outputSha256"]), "test result does not match the live dispatch")
    require(revision(target(home, "verification/" + expected["id"] + ".log")) == observation["outputSha256"],
            "controlled run log is missing or changed")
    record = dict(observation, observer="agent/observer", resultSha256=digest(encode(observation)))
    saved = state.setdefault("verificationRuns", {}).setdefault(observation["id"], record)
    require(saved == record, "conflicting verification result")
    return saved


def check_verification_log(home, item, record):
    log = target(home, "verification/" + record["id"] + ".log")
    if "migration" in item:
        from migrations import check_rehearsal
        check_rehearsal(log, item["migration"], record["outputSha256"])
    else:
        require(revision(log) == record["outputSha256"], "controlled run log is missing or changed")


def approve(home, suite, grant, state, request, decision):
    require(request.keys() == {"id", "resultSha256"}, "expected verification result digest")
    job = state["jobs"][request["id"]]
    record = state.get("verificationRuns", {}).get(request["id"])
    require(not record or "analyzerSha256" not in record, "duplicate analysis cannot establish functional verification")
    require(record and record["resultSha256"] == request["resultSha256"] and record["exitCode"] == 0
            and job["state"] == "submitted" and job["evidence"] == decision and record["execution"] == job["assignment"]["execution"]
            and job["generation"] == state["generation"], "missing or failed independent verification")
    item = candidate(suite, state, record["candidate"], decision)
    independent(grant, item, job["to"], record["observer"], "agent/ta")
    check_verification_log(home, item, record)
    reference = f"verification/{request['id']}@1"
    review = dict(reference=reference, approval=f"review/{request['id']}@1", id=request["id"],
                  generation=state["generation"], candidate=item["reference"], resultSha256=record["resultSha256"])
    if "migration" in item:
        proof = digest(encode({"migration": item["migration"], "review": review}))
        review["migration"] = f"migration/{proof}@1"
    require(state.setdefault("verificationApprovals", {}).setdefault(reference, review) == review,
            "verification approval changed")
    return review


def review_candidate(home, suite, grant, actor, state, request, decision):
    require(request.keys() == {"candidate", "outcome", "evidenceSha256"} and
            request["outcome"] in ("accepted", "rejected") and hash_value(request["evidenceSha256"]),
            "expected candidate, evidence digest and decision")
    item = candidate(suite, state, request["candidate"], decision)
    require(actor in item["reviewers"], "reviewer has no authority for this candidate")
    independent(grant, item, actor)
    require(revision(target(home, "reviews/" + request["evidenceSha256"])) == request["evidenceSha256"],
            "review evidence missing or changed")
    record = dict(request, actor=actor, generation=state["generation"])
    decisions = state.setdefault("candidateReviews", {}).setdefault(item["reference"], {})
    require(decisions.setdefault(actor, record) == record, "conflicting reviewer decision")
    return record


def accepted(home, suite, state, item, receipts, decision):
    reference = receipts["candidate"]
    current = candidate(suite, state, reference, decision)
    require(current["item"] == item, "candidate belongs to another item")
    source = next((j for j in state["jobs"].values() if j.get("item") == item and j["state"] == "submitted"
                   and j["generation"] == state["generation"] and j["evidence"] == decision), None)
    require(source is not None, "source assignment must be submitted")
    review = state.get("verificationApprovals", {}).get(receipts.get("independentVerification"))
    require(review and review["candidate"] == reference and review["approval"] == receipts.get("approvals")
            and review["generation"] == state["generation"],
            "resolve a passing independent test and its current TA approval")
    require(receipts.get("migration") == review.get("migration"), "migration receipt differs from the approved rehearsal")
    run = state["verificationRuns"][review["id"]]
    check_verification_log(home, current, run)
    decisions = state.get("candidateReviews", {}).get(reference, {})
    for actor in current["reviewers"]:
        record = decisions.get(actor)
        require(record and record["outcome"] == "accepted" and record["generation"] == state["generation"]
                and revision(target(home, "reviews/" + record["evidenceSha256"])) == record["evidenceSha256"],
                "missing or rejected candidate review by " + actor)
    return review


def integrity(home, suite, grant, state, item, receipts, decision, *, manifest=None):
    review = accepted(home, suite, state, item, receipts, decision)
    path = manifest if manifest is not None else target(home, "evidence/change-set.lsi.json")
    require(receipts.get("lsi") == f"lsi/{revision(path)}@1", "LSI receipt differs from the observed manifest")
    manifest = read(path)
    contributors = state["candidates"][review["candidate"]]["contributors"]
    worker = state["jobs"][review["id"]]["to"]
    require(manifest["implementations"] and all(
        entry["artifact"] == review["candidate"] and principal(grant, entry["author"]) in contributors
        for entry in manifest["implementations"]), "LSI implementation is outside the frozen candidate")
    require(manifest["verifications"] and all(
        entry["artifact"] == review["reference"] and entry["verifier"] == worker and entry["outcome"] == "passed"
        for entry in manifest["verifications"]), "LSI verification differs from the controlled execution")
    from clone_review import resolved
    resolved(home, suite, grant, state, receipts.get("duplicateScan"), review["candidate"], decision)
