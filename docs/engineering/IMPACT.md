# Advisory delivery feedback

`python -B tools/impact.py recommend --base <explicit-commit> --root <checkout>`
reads committed changes since the base, index changes, working-tree changes and
untracked non-ignored paths. It uses NUL-delimited Git output. A staged change
cannot be narrowed by a later working-tree or untracked version of that path.

Plain non-executable prose alone receives a documentation recommendation.
Source, workflows, locks, tools, mixed changes, deletions, renames, special modes
and executable examples broaden the recommendation. Missing or malformed inputs
fail closed. Fenced prose is conservatively treated as potentially executable.
Paths with both staged and unstaged edits broaden because their content differs
between snapshots, even when the working copy contains plain prose.
Ignored files are excluded. Concurrent edits can invalidate the observation.

Stage A recommends focused feedback during edits. Stage B is integration, C is
qualification and D is separately authorised release. These recommendations
never select, skip, waive or run checks. Required gates and independent review
continue to apply even when a documentation recommendation is printed.

## Compare evidence

`python -B tools/impact.py compare expected.json evidence.json --root <checkout>
--trusted-evidence-sha256 <externally-verified-file-digest>` compares identities.
Exit 0 means an exact reviewer candidate only. Exit 1 refuses reuse. Keep these
manifests outside the checkout so they do not themselves dirty the candidate.

The expected identity JSON has exactly these fields. Values below illustrate
the schema and are synthetic, not usable evidence.

```json
{
  "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "base": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "lock": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
  "tool": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "environment": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
  "python": "3.12.15",
  "cases": ["G4.case-one", "G4.case-two"],
  "artifacts": ["ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"],
  "configuration": "1111111111111111111111111111111111111111111111111111111111111111",
  "guarantee": "G4",
  "scope": "B.integrated-pure-package"
}
```

The evidence JSON is an object with `identity` containing that complete identity
and explicit boolean fields `complete`, `passed` and `dirty`. Cases and artifact
lists must be nonempty and their exact order must match. Revision and base are
full Git object IDs. Lock, tool, environment, configuration and artifact values
are lowercase SHA-256 digests. Hash canonical immutable manifests when several
files, tools, configurations or artifacts contribute to one component. Represent
an absent configuration with the digest of its explicit canonical description.

The reviewer derives the expected identity from the owning candidate and scope.
Include the exact lock, all tool versions and check code, Python patch version,
OS/runtime/dependencies, complete case inventory, artifact bytes, settings and
promised guarantee. Obtain the evidence file digest from a trusted immutable
run or controlled evidence source. A digest copied from the evidence itself is
no trust proof. The comparator cannot authenticate a run, inspect external
environments or prove that supplied claims are truthful.

Dirty current checkouts, dirty evidence, failures, incomplete observations,
missing components, unknown fields, untrusted file digests and any identity
mismatch refuse reuse. The CLI also checks the current full HEAD. It never
edits evidence or marks a queue row accepted. A reviewer still validates source
provenance, actual results, applicable scope and permission to reuse them.
