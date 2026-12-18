# ReleaseProof

A GitHub release can keep the same version and filename while its contents change. ReleaseProof records the first observable release on GenLayer StudioNet, then checks later observations against that baseline and the preceding successful observation. A DAO can pin a grant to a commit, or a maintainer can check whether a published artifact still matches an earlier observation.

[Contract source](releaseproof.py) · [Explorer](https://explorer-studio.genlayer.com/address/0xe11607AC1514dCce936448a9D0fB1Da4358b7169) · [Open in Studio](https://studio.genlayer.com/?import-contract=0xe11607AC1514dCce936448a9D0fB1Da4358b7169) · [Test release](https://github.com/dldw1314/releaseproof-fixtures/releases/tag/v1.0.0) · [Experiment](EXPERIMENT.md)

## Inspect without a wallet

Import the address above into Studio. Call get_history with the key below and index 1. Compare it to later indices in [evidence.json](evidence.json). get_report returns the latest snapshot, which may change after the experiment.

```
0x04a9044fa41735e7ccff081b8959952a4f9598b6:sample
```

For a read-only receipt and history audit, use Python 3.12 in a virtual environment. Run from this repository's root.

```sh
python -m unittest -v test_releaseproof
python -m pip install genlayer-py==0.19.0
python audit.py
```

The offline suite mocks HTTP, consensus execution and storage. The audit checks the source hash against the recorded deployment input, transaction finality and execution, deployment address, and each historical report against live StudioNet. It creates an ephemeral account for reads and sends no transactions.

## Monitor your own release

1. Call register_release with a unique name, public owner/repo, exact tag, UTC deadline in Unix seconds, list of required filenames, expected 40-character lowercase commit SHA (empty string to allow any), and a boolean requiring nonblank release notes. Example arguments follow.
2. Use your lowercase sender address followed by a colon and the name as the key. Registration locks the policy. It does not establish repository ownership.
3. Call verify_release(key) once. Anyone can later call recheck_release(key). Each observation needs a separate transaction. Estimate fees and check both finality and execution. No background scheduler runs.
4. Read get_report(key), get_changes(key), get_history(key, index) starting at 1, or is_verified(key). For a consequential decision, check the exact policy, evidence age and history too.

```json
["sample","dldw1314/releaseproof-fixtures","v1.0.0",1801353600,["sample.txt"],"272b656bc9fd7a75b0b5b0db239091e2dd2cffbe",true]
```

The sample release has intentionally changed. Registering it now cannot reproduce its original state. Use a fresh test repository to repeat the experiment.

## Consensus and state

Validators read [release metadata](https://docs.github.com/en/rest/releases/releases) and the [Git tag reference](https://docs.github.com/en/rest/git/refs) from api.github.com. One annotated tag layer is resolved to a commit. The release's target_commitish may be a branch and is never used as the pinned commit.

Strict equality applies to canonical JSON containing release ID, publication time, prerelease flag, resolved commit, notes hash and presence, and uploaded assets keyed by filename with ID, size and optional GitHub digest. Asset order, download counts and unrelated fields do not affect comparison. A disagreement can prevent consensus. A failed transaction is not a report.

- VERIFIED means all required checks passed with no baseline drift.
- PARTIAL means the core checks pass but a required nonempty asset or notes field is missing.
- FAILED means a late publication, prerelease, missing or mismatched commit, or a missing release after deadline. An absent release before deadline is PENDING.
- CHANGED takes precedence when evidence differs from baseline. policy_result preserves the independent compliance verdict. Additions and benign edits can also cause drift.
- UNAVAILABLE covers failed reads, unsupported evidence and malformed responses. A release 404 is treated as missing only after a successful repository identity check. A missing tag ref has an empty commit. An outage never overwrites the comparison snapshots.

The first readable release with a resolved commit pins the baseline even if it violates the policy. Each report records changes from baseline and since_previous. Restoration can return VERIFIED while the history retains earlier differences. A re-created asset with identical bytes still has a different ID.

## Scope and limits

GitHub is the single evidence provider. Validators compare observations of its API. They do not download binaries, authenticate maintainers, prove build reproducibility or infer malicious intent. A missing digest weakens evidence. The deadline applies to publication time only. Current attachments do not prove what was attached at the deadline. Changes between observations may be missed. GitHub caching, non-atomic reads, rate limits and temporary inconsistencies can affect reports. Recheck before taking action.

Use simple tags without slashes, at most 12 required filenames and releases with at most 24 embedded assets. Oversized or incomplete payloads may be unavailable. The contract stores public append-only observations and does not custody funds.
