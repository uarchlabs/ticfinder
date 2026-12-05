<!-- SPDX-License-Identifier: Apache-2.0                       -->
<!-- Copyright (c) 2026 Jeff Nye, uarchlabs.com                -->
<!-- SPDX-FileCopyrightText: 2026 Jeff Nye <jeff@uarchlabs.com -->
# Editing Flow for Blog Labels

How to edit a pacino blog so that `eval/harvest.py` gets clean labels
from it (roadmap step 12). The example blog is
`BLOG_decoder_1_rva23_profile.md`. Replace the name for other blogs.

## What harvest reads

`harvest.py` compares two versions of a blog:

- the **draft**: the first commit of the file in the pacino history
  (`git log --follow`, oldest entry)
- the **final**: the file as it is on disk when harvest runs

It reads the blog from `$PACINO/blogs/` and its waivers from
`$PACINO/waivers/`. Waivers written anywhere else are never read, so
all editing happens from the pacino repo root.

Each draft finding gets one label:

| label | meaning |
|---|---|
| accepted | still in the final, and waived |
| rewritten | gone from the final, and a sentence at least 60% similar survives |
| deleted | gone from the final, and the sentence is gone too |
| open | still in the final, not waived: no label, the data is lost |

A waiver matches a hash of the construction, the pattern, the matched
text and the whole sentence. An edit anywhere in a sentence breaks the
waivers on that sentence.

## Kinds of blog

Pick the kind before you start. Record it in the provenance log at the
end of this file.

**Kind A: LLM draft, with or without earlier edits by you.** This is
the usual case. You may not know how much you changed before the first
commit, and that is fine. The labels measure your judgment on the
findings that were in the draft when you edited it. A finding in a
sentence you had already changed is still a finding you kept or cut.
Record the kind as "LLM, prior edits unknown" unless you know better.
Use the full flow below.

**Kind B: written by you from scratch.** Findings in your own prose
say how often ticfinder flags human writing, a different question
from the one harvest answers. You can still edit it with ticfinder and
waive what you keep. Leave the blog out of the harvest `--docs` list. Record it as "human". It may serve later as human-side data.

**Kind C: the prose changed after the first commit.** Harvest always
takes the first commit as the draft, so edits made in later commits
would count as labels from this session. Step 2 below checks for this.
If it happens, stop and ask Claude. A fix needs a harvest option to
name the draft commit, which would be a new task file.

## Before editing

Run these from the pacino repo root.

1. **Clean start.** The blog and its waiver file have no uncommitted
   changes, and the waiver file does not exist yet:

   ```
   git status --short blogs/BLOG_decoder_1_rva23_profile.md waivers/
   ls waivers/BLOG_decoder_1_rva23_profile.waivers.json
   ```

   The first command prints nothing for this blog, and the second
   reports that the file is missing. If a waiver file exists, stop and
   ask.

2. **Find the draft and check the later commits.**

   ```
   git log --follow --format='%h %ad %s' --date=short -- blogs/BLOG_decoder_1_rva23_profile.md
   git show <oldest>:blogs/BLOG_decoder_1_rva23_profile.md | wc -l
   git diff <oldest> HEAD -- blogs/BLOG_decoder_1_rva23_profile.md
   ```

   The `git show` must work. If it fails, the file was renamed and
   harvest cannot read the draft: stop and ask. Read the diff. Changes
   to the header, links, TODO lines and SPDX lines are fine. A change
   to prose makes the blog kind C.

   For this blog the oldest commit is `c3e1a86` (2026-05-12), and the
   later commits change only the header date, a Navigation TODO and
   the SPDX lines.

3. **Note the ticfinder commit** (from the ticfinder repo):
   `git log -1 --format=%h -- tools/ticfinder.py`. Do not change any
   detector, phrase file or fingerprint until the blog is finished. A
   change would make new or different findings in the final, and they
   would show up as open.

## While editing

4. **Run ticfinder** from the pacino repo root:

   ```
   ../ticfinder/tools/ticfinder.py --model en_core_web_md --waiver-dir waivers blogs/BLOG_decoder_1_rva23_profile.md
   ```

   Add `--html ../ticfinder/reports` for the side-by-side view. This
   uses the same phrase file and code masker as harvest.

5. **Edit.** For each finding, either change the sentence or leave it.
   - Do not waive anything until the text is final. A waived sentence
     that is edited later loses its waiver and the finding turns open.
   - Harvest cannot tell why a sentence changed. Rewriting a sentence
     with a finding for some other reason (a fact, a link) still
     labels the finding rewritten. Where you can, leave such sentences
     alone, or fix the fact in a separate pass and accept the label.
   - Rewriting gives a clearer label than deleting. "Deleted" mixes
     cut constructions with cut sections. Delete when deleting is the
     right edit, but do not restructure only to remove a finding.

6. **Never use `--gen-waivers`.** It waives every current finding at
   once, which marks the whole draft as accepted.

## When the text is final

7. **Waive what you kept.** Run the step 4 command again. Every
   finding still listed is one you chose to keep. Waive them:

   ```
   ../ticfinder/tools/ticfinder.py --model en_core_web_md --waiver-dir waivers --waive all blogs/BLOG_decoder_1_rva23_profile.md
   ```

   Use `--waive id1,id2` instead of `all` to waive them one at a time.
   Run the step 4 command once more. It should list no findings.

8. **Check the labels** from the ticfinder repo root. Write the output
   to `reports/`, which git ignores. Without `--out`, harvest
   overwrites the committed `eval/labels.jsonl`.

   ```
   python3 eval/harvest.py ../pacino --waiver-dir waivers --docs blogs/BLOG_decoder_1_rva23_profile.md --out reports/decoder1-labels.jsonl
   ```

   The stderr line names the draft commit (`c3e1a86` here). The
   summary should show 0 open. If it shows any open findings, a
   sentence changed after its waiver: repeat step 7 and check again.

9. **Commit** in pacino: the blog and
   `waivers/BLOG_decoder_1_rva23_profile.waivers.json` together.

10. **Log it** in the provenance table below.

After several blogs, ask Claude to run the combined harvest. The
combined numbers feed Section 6 of the article and debt rows 5 and 9.

## Provenance log

| blog | kind | draft commit | ticfinder commit | pacino commit | notes |
|---|---|---|---|---|---|
| BLOG_decoder_1_rva23_profile.md | | c3e1a86 | | | |
