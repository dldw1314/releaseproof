# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import u256
from genlayer.storage import TreeMap
import json
import re
from hashlib import sha256
from datetime import datetime, timezone


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def require(ok):
    if not ok:
        raise gl.vm.UserError("Invalid policy, key or verification sequence")


def observe(policy):
    root = "https://api.github.com/repos/" + policy["repo"]
    tag = policy["tag"]

    def fetch(path, missing=False):
        response = gl.nondet.web.get(root + path)
        if missing and response.status == 404:
            return None
        if response.status != 200:
            raise ValueError()
        return json.loads(response.body.decode("utf-8"))

    try:
        release = fetch("/releases/tags/" + tag, True)
        if release is None:
            if fetch("")["full_name"].lower() != policy["repo"]:
                raise ValueError()
            return encode({"missing": True})
        if release["tag_name"] != tag or release["draft"]:
            raise ValueError()
        ref = fetch("/git/ref/tags/" + tag, True)
        commit = ""
        if ref is not None:
            if ref["ref"] != "refs/tags/" + tag:
                raise ValueError()
            obj = ref["object"]
            if obj["type"] == "tag" and re.fullmatch("[a-f0-9]{40}", obj["sha"]):
                obj = fetch("/git/tags/" + obj["sha"])["object"]
            if obj["type"] != "commit" or not re.fullmatch("[a-f0-9]{40}", obj["sha"]):
                raise ValueError()
            commit = obj["sha"]
        assets = {}
        if len(release["assets"]) > 24:
            raise ValueError()
        for a in release["assets"]:
            if a["state"] != "uploaded" or a["name"] in assets or len(a["name"]) > 128:
                raise ValueError()
            assets[a["name"]] = dict(id=a["id"], size=a["size"], digest=a.get("digest") or "")
        body = release["body"] or ""
        published = int(datetime.fromisoformat(release["published_at"].replace("Z", "+00:00")).timestamp())
        return encode(dict(release_id=release["id"], published=published, commit=commit,
                           prerelease=release["prerelease"], assets=assets,
                           notes=sha256(body.encode()).hexdigest(), has_notes=bool(body.strip())))
    except Exception:
        return encode({"unavailable": True})


def diff(old, new):
    if not old or old == new:
        return []
    if new.get("missing"):
        return ["RELEASE_MISSING"]
    if old.get("missing"):
        return ["RELEASE_RETURNED"]
    changes = []
    for field, code in [("release_id", "RELEASE_REPLACED"), ("published", "DATE_CHANGED"),
                        ("prerelease", "CHANNEL_CHANGED"), ("notes", "NOTES_CHANGED")]:
        if old[field] != new[field]:
            changes.append(code)
    if old["commit"] != new["commit"]:
        changes.append("TAG_MISSING" if not new["commit"] else "TAG_MOVED" if old["commit"] else "TAG_ADDED")
    left, right = old["assets"], new["assets"]
    for name in sorted(set(left) | set(right)):
        if name not in right:
            changes.append("ASSET_REMOVED:" + name)
        elif name not in left:
            changes.append("ASSET_ADDED:" + name)
        else:
            for field, code in [("id", "REPLACED"), ("size", "RESIZED"), ("digest", "DIGEST_CHANGED")]:
                if left[name][field] != right[name][field]:
                    changes.append("ASSET_" + code + ":" + name)
    return changes


def report(p, data, baseline, previous, now):
    changes = []
    delta = []
    checks = {}
    if data.get("unavailable"):
        status = "UNAVAILABLE"
    else:
        changes = diff(baseline, data)
        delta = diff(previous, data)
        if data.get("missing"):
            status = "PENDING" if now <= p["deadline"] else "FAILED"
        else:
            checks = dict(on_time=data["published"] <= p["deadline"], stable=not data["prerelease"],
                          commit=bool(data["commit"]) and (not p["sha"] or data["commit"] == p["sha"]),
                          notes=not p["notes"] or data["has_notes"])
            for name in p["required"]:
                checks["asset:" + name] = data["assets"].get(name, {}).get("size", 0) > 0
            status = "VERIFIED" if all(checks.values()) else "PARTIAL"
            if not all(checks[k] for k in ("on_time", "stable", "commit")):
                status = "FAILED"
    return dict(status="CHANGED" if changes else status, policy_result=status, checks=checks,
                changes=changes, since_previous=delta, observed_at=now, evidence=data)


class ReleaseProof(gl.contract.Contract):
    policies: TreeMap[str, str]
    counts: TreeMap[str, u256]
    history: TreeMap[str, str]
    baseline: TreeMap[str, str]
    previous: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def register_release(self, name: str, repo: str, tag: str, deadline: u256,
                         assets: list[str], commit: str, require_notes: bool):
        require(re.fullmatch("[A-Za-z0-9_-]{1,40}", name))
        key = str(gl.message.sender_address).lower() + ":" + name
        require(key not in self.policies and 0 < deadline < 4102444800)
        require(re.fullmatch("[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}", repo))
        require(repo.split("/")[1] not in (".", "..") and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", tag))
        require(not commit or re.fullmatch("[0-9a-f]{40}", commit))
        require(len(assets) <= 12 and len(set(assets)) == len(assets))
        for asset in assets:
            require(re.fullmatch("[A-Za-z0-9_.+-]{1,128}", asset))
        self.policies[key] = encode(dict(repo=repo.lower(), tag=tag, deadline=int(deadline),
                                         required=sorted(assets), sha=commit, notes=require_notes))
        self.counts[key] = u256(0)

    def _check(self, key: str, first: bool):
        require(key in self.policies and (self.counts[key] == 0) == first)
        p = json.loads(self.policies[key])
        raw = gl.eq_principle.strict_eq(lambda: observe(p))
        data = json.loads(raw)
        base = json.loads(self.baseline[key]) if key in self.baseline else None
        prev = json.loads(self.previous[key]) if key in self.previous else None
        r = report(p, data, base, prev, int(datetime.now(timezone.utc).timestamp()))
        if not data.get("unavailable"):
            if not base and not data.get("missing") and data["commit"]:
                self.baseline[key] = raw
            self.previous[key] = raw
        n = int(self.counts[key]) + 1
        self.history[key + "/" + str(n)] = encode(dict(r, index=n, policy=p))
        self.counts[key] = u256(n)

    @gl.public.write
    def verify_release(self, key: str):
        self._check(key, True)

    @gl.public.write
    def recheck_release(self, key: str):
        self._check(key, False)

    @gl.public.view
    def get_report(self, key: str) -> str:
        require(key in self.policies)
        if not self.counts[key]:
            return encode(dict(status="REGISTERED", policy=json.loads(self.policies[key])))
        return self.history[key + "/" + str(self.counts[key])]

    @gl.public.view
    def get_history(self, key: str, index: u256) -> str:
        require(key in self.counts and 1 <= index <= self.counts[key])
        return self.history[key + "/" + str(index)]

    @gl.public.view
    def get_changes(self, key: str) -> str:
        r = json.loads(self.get_report(key))
        return encode(dict(status=r["status"], changes=r.get("changes", []), since_previous=r.get("since_previous", [])))

    @gl.public.view
    def is_verified(self, key: str) -> bool:
        return json.loads(self.get_report(key))["status"] == "VERIFIED"
