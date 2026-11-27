---
description: Run the New Modules on Puppet Forge pipeline for a target month
argument-hint: [Month] [Year] [--spotlight slug,slug] — e.g. "November 2026 --spotlight datajt-glpi"; omit to use last month
---

Run the New Modules on Puppet Forge pipeline for: **$ARGUMENTS**

If no month/year was given above, target the previous calendar month and state that inference
in one line before starting.

Follow the `new-modules-roundup` skill from Step 0 through Step 6. In particular:

- Run every script from the repo root using `.venv\Scripts\python.exe`.
- This is a separate pipeline from `/roundup`. Its post sits next to the roundup post for the
  same month in `posts/`, and the two are told apart by file name.
- Spotlights are **operator-requested only**. Only the slugs named after `--spotlight` above
  get one. If there is no `--spotlight`, leave `spotlights` empty, and never pick modules
  yourself.
- If `calibration_mode` is true in `config/new_modules_filters.yaml`, **stop after discovery**
  and present the filter report, including its "Excluded for unreachable source: review" section. Wait for confirmation or corrections before writing the
  content YAML.
- If the month is empty (no new modules and no earlier arrivals), say so and ask whether to
  skip it. Never generate an empty post.
- Generation and `--validate` exit non-zero on a failure, so read the output and fix the cause.
- **Never edit the generated post's prose.** The opening and closing come from the template. Change what
  the post says only by editing the content YAML and regenerating. Review the post
  read-only, run `--validate`, and tell the user which wording is theirs to change by hand (for example the
  "This month" sentence of a launch post). `--validate` is also the check run on their edited copy; if they added a link of
  their own (a related article, say), pass it with `--allow-link URL` (repeatable), or validation fails on it.
- Leave the post uncommitted and report what's unresolved.
