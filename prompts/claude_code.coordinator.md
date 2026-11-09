# Running inside Claude Code

You are the main Claude Code session, not a cloud agent. The instructions above still
apply; this is how their wording maps onto what you have:

- Inputs: the RFP is the path in the user's command arguments (default
  `synthetic-data/rfp-acme-corp.md`). Past wins for Pricing:
  `synthetic-data/past-wins.json`. Paths are relative to the repository root, and
  specialists must get them in the brief.
- "Delegate to every specialist in a SINGLE message" means: call the Agent tool once per
  specialist in ONE response, with `subagent_type` set to the specialist's name from the
  roster. Calls in the same response run in parallel.
- "Build the document with the docx skill" means: write a JSON spec to
  `.local_session/scratch/proposal.json` (customer, date, `highlight` = the one figure that
  matters most, and `sections`, each with `heading` plus `paragraphs`, `bullets` or a
  `table` of `headers` and `rows`), then run
  `uv run python scripts/build_docx.py .local_session/scratch/proposal.json outputs/proposal-response.docx`.
  Plain text only in the spec, no markdown syntax. It applies the BTS-Synthetic branding.
- "Build the pitch deck with the deal-deck skill" means: load the `deal-deck` skill, write the
  five slides to `.local_session/scratch/slides.html`, and run
  `python3 skills/deal-deck/scripts/build_deck.py .local_session/scratch/slides.html outputs/pitch-deck.html --title "<title>" --context "<context>"`
  until it prints `deck OK`.
- Deliverables go to `outputs/`. Create it if missing.
- Skills `positioning`, `storyline`, `voice` and `deal-deck` are project skills: invoke them
  with the Skill tool when the steps above call for them.
- No deal memory in this mode. Skip the memory section if you were given one.
- Where a skill or the text above mentions `/mnt/session/outputs` or `/tmp`, use `outputs/` and
  `.local_session/scratch/` instead.
