# Same filename, same size, different bytes

The experiment used a dedicated public [fixture](https://github.com/dldw1314/releaseproof-fixtures) and test tokens. The release ID stayed 487595744. All mutations were intentional. The fixture remains in its changed state so the last observation can be checked.

| History | Action | Policy result | Integrity status | Difference from baseline |
|---|---|---|---|---|
| 1 | Publish sample.txt | VERIFIED | VERIFIED | Baseline |
| 2 | Delete sample.txt | PARTIAL | CHANGED | ASSET_REMOVED:sample.txt |
| 3 | Upload a same-size replacement | VERIFIED | CHANGED | ASSET_REPLACED:sample.txt, ASSET_DIGEST_CHANGED:sample.txt |
| 4 | Move v1.0.0 to a different commit | FAILED | CHANGED | TAG_MOVED, ASSET_REPLACED:sample.txt, ASSET_DIGEST_CHANGED:sample.txt |

The third observation passes the filename and size requirements. It still fails the integrity comparison. Against the preceding observation the file was added, but against the first observation it was replaced. The fourth observation preserves both earlier differences and identifies TAG_MOVED as the only new event.

## Reproduction in a fresh public fixture

1. Make two commits A and B. Create a stable release with notes tagged v1.0.0 at A. Upload sample.txt containing the five ASCII letters alpha and one LF. Use a mutable test release you control.
2. Register your own repository and pin A. Require sample.txt and notes, with a deadline after publication. Call verify_release. Wait for VERIFIED before continuing.
3. Delete only this fixture attachment. Call recheck_release and wait for the missing file report.
4. Upload sample.txt containing bravo and one LF. Recheck and wait for the replacement report.
5. Move the test tag to B without recreating the release. Recheck and compare the latest observation with the first and third.

Wait for finalized execution and fresh GitHub API responses between mutations. The onchain digest is metadata supplied by GitHub. The expected SHA-256 values below were independently computed from both local byte strings.

- Asset 900136080, 6 bytes, `sha256:b6a98d9ce9a2d9149288fa3df42d377c3e42737afdcdaf714e33c0a100b51060`
- Asset 900162897, 6 bytes, `sha256:5da8f23decf397b13f4f55b6fb8a61936238bfe08ed9d901132974f1beccc45c`

## Finalized StudioNet transactions

- [deploy ](https://explorer-studio.genlayer.com/transactions/0x5c66b8e96702a2d8a88e6ef78f3376c9d2565a75c4a9b8cdda5ef798dc52d834) · FINISHED_WITH_RETURN
- [register_release ](https://explorer-studio.genlayer.com/transactions/0x91f39157cb902fc5e05a2516f728ebda90504c8068b20a87b4f687c0cd24371c) · FINISHED_WITH_RETURN
- [verify_release 1](https://explorer-studio.genlayer.com/transactions/0x1d600da306d8de2947b0f4ca8d279e81a4ef0b57fc68a18b2123e91613a72131) · FINISHED_WITH_RETURN
- [recheck_release 2](https://explorer-studio.genlayer.com/transactions/0x4deda8082aa12f6ea4943733163d470cc9e41e145f36de89a63f22aee35eb909) · FINISHED_WITH_RETURN
- [recheck_release 3](https://explorer-studio.genlayer.com/transactions/0x20d19fb52e307423f13b4e6d4d9434bf2eabd4ec3e3a729e7765f47a35781003) · FINISHED_WITH_RETURN
- [recheck_release 4](https://explorer-studio.genlayer.com/transactions/0x26b576f33e9e7d63aadfb03c8d20488b971c69f2c3957f6ae035166deefd5ff4) · FINISHED_WITH_RETURN
