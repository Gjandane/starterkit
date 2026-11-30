---
name: larper
description: Draft a LinkedIn post about a repo or personal milestone, with an optional visual, after a short interview.
disable-model-invocation: true
---

Draft a short LinkedIn post for the reader the user chooses. Deliver it in chat for the user to publish.

An **Insight** is a lesson or choice the user approves for the post. The user may bring their own.

## Process

1. **Identify the subject.** Use the user's request. If the subject is unclear, ask which story they want before inspecting a repo.

   - **Repo accomplishment.** Read the README and the sources relevant to the angle. Follow `docs/agents/context-docs.md` at the git root when present, or look for `ARCHITECTURE.md`, the glossary, ADRs and specs. Check examples or code for capabilities, and benchmark results for a claimed speedup. A recent commit can locate the change. In a thin repo, use the git log and top-level files. Take the browser URL from the git remote when available. Bring the interview one concrete outcome and its source, or identify what only the user can supply.
   - **Personal milestone.** Start with the user's account and any material they supply, even when the current directory contains a repo. For a certificate, distinguish the exam passed or credential earned from what the user learned. Record only the details the user or credential confirms. A text-only post can start from their account alone.

2. **Interview.** Load the `interview` skill. Skip its Orient step, and write no Interview log and no Context docs. Settle these choices using the subject and evidence above.

   - **Reader and angle.** Who should care, how technical are they, and what should they remember? For a repo, choose capabilities, architecture, optimizations or a combination. For a milestone, settle what happened and why it mattered to the user.
   - **Insights.** Offer up to 6 sourced candidates, labelled `I1` to `I6`. Give each a one-line source. Invite the user to choose labels or add lessons of their own. With no sourced repo candidate, say "No Insight found in the repo".
   - **Link and media.** For a repo, ask for its URL only if the remote yields none, and accept a linkless post. For a milestone, include a credential link only when the user wants to share one. Choose text only or an attachment and settle what it should show.

   A post carries 2 to 3 Insights. When the user approves more than 3, ask which to keep. When they approve fewer than 2, the post carries what they approved, and with none it has no Insight part. Done when every branch is settled and the user confirms the shared understanding.

3. **If the user wants an attachment.** Load the `showcase-media` skill. Use the agreed subject and format. Either reuse or capture the visual in this run, including when the README skill has never run.

4. **Write the post.** Follow the post rules below. Check each motive, claimed benefit and performance figure against the user's account or a source you inspected. Drop unsupported claims from the post and hooks. Check the body length and edit out repetition. Print the draft in chat with 2 alternative hooks underneath. Give the exact file to attach and its alt text outside the post when applicable. Apply any revisions the user requests and print the revised post.

## Post rules

**Order:**

1. Hook: 2 lines that carry the Angle. LinkedIn shows these before "see more", so they carry the reason to read on.
2. For a repo, the problem and what the project does about it. For a milestone, the accomplishment and why the user pursued it.
3. The approved Insights, when present.
4. The agreed link, when present.
5. 3 hashtags, on the last line.

**Length.** Use 120 to 200 words for a repo post, including the hook. For a milestone, stop once the accomplishment and approved lessons are clear. A certificate and one lesson may take only a few sentences. The link, hashtags, attachment details and alternative hooks fall outside the count.

**Voice.** Write in the first person, confident and plain. State what the user did and what changed.

**Reader.** Use technical detail at the agreed depth. For a nontechnical reader, explain unfamiliar terms in everyday words. For an engineer, name the design choice and its observed effect.

**Plain language:**

- Every claim is a fact the repo or the user backs. A word that only praises (excited, thrilled, game-changing, powerful, seamless) is cut.
- Use the plain word: "use", "is", "has", "help", "many". Words that mark AI text (delve, showcase, pivotal, crucial, enhance, foster, landscape, testament, underscore, leverage, serves as, boasts) get the plain word in their place.
- Sentences read as a person talks: uneven lengths, direct statements, one idea each. Each names who acts, in the active voice. A trailing "-ing" clause (highlighting, ensuring, reflecting) becomes its own sentence with a fact, or is cut.
- A list has as many items as there are facts, and the last sentence before the link adds a fact.
- A point is stated once, as what it is. Cut a question the next sentence answers, and a "not X, but Y" contrast.
- Plain text, no emoji.
