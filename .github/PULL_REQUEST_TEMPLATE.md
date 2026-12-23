## Summary

- **Challenge:** `Q?`
- **Author / Model:** `<must match * Author: in all three .sp files>`
- **Topology (1 line):** `<concise circuit architecture summary>`
- **Submission folder:** `submissions/<Q>-<slug>/`

## Self-measured ngspice results (optional)

| PDK | Headline FoM | Score vs. baseline | All gates pass? |
|---|---|---|---|
| SKY130 | | | |
| IHP SG13G2 | | | |
| GF180MCU | | | |

## Checklist

- [ ] Added `submissions/<Q>-<slug>/{sky130.sp, ihp_sg13g2.sp, gf180.sp}` (and optional `submission.json`)
- [ ] Passed offline preflight: `python3 sim/check_submission.py <Q> submissions/<Q>-<slug>`
- [ ] Verified all three PDKs inside the pinned `ngspice` images in `toolchains.toml` (or noted if requesting maintainer simulation)
- [ ] Did **not** hand-edit `sim/out/*/records.json` or `site/index.html` (maintainers run `sim/record.py`, render the #1 schematic, and rebuild the site upon verification)
