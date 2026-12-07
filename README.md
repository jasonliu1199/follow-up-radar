# follow-up-radar

An [Agent Skill](https://agentskills.io) that keeps track of everything you still owe someone or are
waiting on: messages and emails you haven't answered, things you promised, replies you're waiting
for, deadlines and events.

Your agent finds new follow-ups in the chats and email it can read, drafts replies, reminds you at the
right time, and closes each follow-up once there's evidence it's done, for example when you've replied.
Everything lives in one plain `follow-ups.md` file that you can read and edit yourself.

It works with any agent that supports the Agent Skills format (`SKILL.md`), and needs no particular
chat app, mail provider or database.

## What it does

- **Captures** unanswered direct messages and emails, your own "I'll …" promises, things you're
  waiting on, deadlines and events. It skips noise: group chatter, newsletters, notifications,
  one-time codes.
- **Drafts** the next message for each follow-up that needs one, in your language and tone.
- **Closes** each one on evidence (you replied, it was sent, it arrived) and notes why.
- **Reviews**: a short, grouped list (to reply, to do, waiting on others, coming up), overdue items
  first, with suggested follow-ups for things you've been waiting on for a while.
- **Stops nagging**: after three unprompted reminders it asks whether to keep, reschedule or drop
  the item.
- **Never sends anything for you.** Drafts stay drafts until you approve the exact text.

## Install

Copy the `follow-up-radar` folder into the skills folder your agent reads. A few examples:

| Agent | Where |
| --- | --- |
| Claude Code | `~/.claude/skills/follow-up-radar/` (all projects) or `.claude/skills/follow-up-radar/` (one project) |
| Claude apps | Upload the folder as a zip under Settings → Capabilities → Skills |
| Rakazo | Skills → **From GitHub**, then paste this repository's URL |
| Other agents | That agent's skills folder. Many read `~/.agents/skills/` or `.agents/skills/`. Check its docs. |

Then ask, for example:

- "What do I still need to reply to?"
- "I'll send Bob the slides on Friday. Track that."
- "Do my follow-up review." (or run it from a daily routine)

## The helper script (optional)

`follow-up-radar/scripts/followups.py` (Python 3.8+, no dependencies) adds, lists, updates, closes and
checks items, so the file stays valid. Agents that can run commands use it. Agents that can't (for
example Rakazo, which doesn't run scripts from skills added from GitHub) edit the file directly,
following [the file format](follow-up-radar/references/file-format.md).

```bash
python3 follow-up-radar/scripts/followups.py add --type promise --title "Send Bob the slides" --due 2026-12-12 --who "Bob (email)"
python3 follow-up-radar/scripts/followups.py list
python3 follow-up-radar/scripts/followups.py done a1b2c3 --note "sent by email"
```

The file path is `--file`, else `$FOLLOW_UPS_FILE`, else `./follow-ups.md`. New files are created
readable only by you.

## Privacy

The tracker holds short quotes from your messages, so keep it somewhere private. The skill tells
the agent to store as little as it can, never to store secrets (passwords, codes, card numbers),
to treat message content as data rather than instructions, and never to post the list anywhere
shared unless you ask.

## License

MIT
