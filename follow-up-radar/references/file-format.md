# `follow-ups.md` file format

The tracker is one Markdown file that a person can read and edit as easily as an agent can. Keep it
somewhere that persists between sessions: the workspace root, the agent's home folder, or a notes
folder the user chose.

```markdown
# Follow-ups

## Open

- [ ] Reply to Alice about the invoice
  - id: a1b2c3
  - type: reply
  - priority: high
  - due: 2026-12-10
  - who: Alice (WhatsApp)
  - source: WhatsApp, 2026-12-08 14:20 "Can you send the invoice?"
  - ref: whatsapp:85291234567@s.whatsapp.net
  - added: 2026-12-08 14:25
  - reminded: 1
  - draft: Hi Alice, attached is the invoice for November. Let me know if anything looks off.

## Done

- [x] Send slides to Bob
  - id: d4e5f6
  - type: promise
  - added: 2026-12-05 10:00
  - closed: 2026-12-06 09:12
  - note: closed: user sent the slides by email
```

## Rules

- An item is one `- [ ]` (open) or `- [x]` (done) line with the title, followed by indented
  `- key: value` lines. Unknown keys are kept as they are.
- `id` is 6 lowercase hex characters, unique in the file. Never reuse one.
- Open items stay under `## Open`. When an item closes, tick it, add `closed` (and a `note` saying
  why), and move it to the top of `## Done`.
- Keep at most the 50 most recent items under `## Done`. Delete older ones, or move them to an
  `follow-ups-archive.md` file next to it if the user wants history.
- Times are local time in `YYYY-MM-DD HH:MM`. Due dates may be just `YYYY-MM-DD`.

## Fields

| Key | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Stable short id, used to close or update the item. |
| `type` | yes | One of the types below. |
| `priority` | no | `high`, `normal` (default) or `low`. |
| `due` | no | When it has to be done by. |
| `who` | no | The other person, and the channel, when there is one. |
| `source` | no | Where the follow-up came from, with a short quote when that helps. |
| `ref` | no | A machine id for auto-closing, such as `whatsapp:<chat id>`, `email:<thread id>`, `slack:<channel>/<ts>`. |
| `added` | yes | When it was added. |
| `reminded` | no | How many times the user has been reminded. |
| `draft` | no | A suggested reply or next message, never sent without the user's approval. |
| `closed` | done items | When it closed. |
| `note` | no | Why it closed, or anything else worth keeping. |

## Types

| Type | Use it when |
| --- | --- |
| `reply` | Someone is waiting for the user's answer (a message, email or comment). |
| `promise` | The user said they would do something ("I'll send it tomorrow"). |
| `waiting` | The user is waiting on someone else, and may need to chase them. |
| `deadline` | Something is due by a date: homework, a bill, a form, a submission. |
| `event` | Something to show up for, which needs preparation or a reply. |
