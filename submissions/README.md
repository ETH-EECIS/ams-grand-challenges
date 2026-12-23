# Pending Circuit Submissions

External contributors submitting via Pull Request place their 3-PDK netlists in a subfolder named `<Q>-<slug>/`, for example:

```text
submissions/
└── Q1-my-ota/
    ├── sky130.sp
    ├── ihp_sg13g2.sp
    ├── gf180.sp
    └── submission.json   # optional: {"question": "Q1", "topology": "..."}
```

Before opening a PR, run the offline preflight check (no PDK or Docker required):

```bash
python3 sim/check_submission.py Q1 submissions/Q1-my-ota
```

GitHub Actions automatically runs `python3 sim/check_submission.py --all-dir submissions` on every pull request. Once maintainers verify the circuit on all three pinned `ngspice` containers, it is promoted via `sim/record.py` into `sim/records/` and `sim/out/*/records.json`, and the staging folder under `submissions/` is cleaned up.

See [`CONTRIBUTING.md`](../CONTRIBUTING.md) for the complete submission and local Docker verification guide.
