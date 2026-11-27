---
description: Validate a finished roundup post against the AGENTS.md checklist and count contributions
argument-hint: [post path] — omit to check the most recent roundup post in posts/puppetlabs-modules-roundup/
---

Verify the roundup post: **$ARGUMENTS**

If no path was given, use the most recently modified file in `posts/puppetlabs-modules-roundup/`
whose name ends in `Puppetlabs Modules Roundup.md`. The "New Modules on Puppet Forge" posts live in
`posts/new-modules-on-puppet-forge/`, are a different article, and are not checked by this command.
Report the path you picked.

Do not rewrite the post as part of this check. Report findings, then ask before fixing
anything.

1. Walk the pre-ship checklist in the `monthly-roundup` skill's
   [post-polish reference](../skills/monthly-roundup/references/post-polish.md): leftover
   `{{` / `}}` tokens, alphabetical module order, version + date + Forge URL + at least one
   bullet per module, `🌟 ***New Module:***` wording on new modules and
   `📅 Latest release:` elsewhere, all template headings present, month/year consistent
   throughout, factual tone, correct filename.
2. Check the recurring copy errors listed in that same reference — "Puppetcore" for
   "Puppet Core" being the usual one.
3. Confirm the AI Disclosure text matches `AI_DISCLOSURE` in
   `scripts/04_generate_roundup.py` verbatim.
4. Run the post validator, which also catches anything injected into the text (Liquid markers, raw
   HTML or comments, images, `[text] (url)` links, links or bare URLs other than a GitHub PR, issue
   or profile, a Forge module page or a help.puppet.com page, invisible characters):

   ```powershell
   .venv\Scripts\python.exe scripts\04_generate_roundup.py --validate "<path>"
   ```

   Add `--release-notes data\{month}_{year}_release_notes_raw.json` when that file is on disk, so it also
   checks that every module in it has a block. It exits 1 and lists every problem on failure; report
   each one verbatim. A link someone added by hand is a finding too, so only add `--allow-link URL`
   when the user confirms it is intended.
5. Count contributions:

   ```powershell
   .venv\Scripts\python.exe scripts\05_count_contributions.py --post "<path>"
   ```

   Report the internal vs. community split and list every **Unknown** handle that needs
   adding to `config/internal_contributors.yaml`.
6. Summarize as a pass/fail list, most serious first.
