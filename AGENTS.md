# Project defaults

## Google Workspace: use `gws` by default

- For Gmail, Drive, Docs, Sheets, Calendar and other Google Workspace tasks, use the `gws` CLI (Google Workspace CLI) by default.
- `gws` is signed in as **alberttri23@gmail.com**. Email drafts and other Google actions go to that account unless I name another one.
- The claude.ai Gmail / Google Drive connectors are signed in to a different account (breadd.ai). Use them only when I ask for that account.
- Check the account with: `gws gmail users getProfile --params '{"userId":"me"}'`
- Create an email draft: build an RFC 822 message, base64url-encode it, then run
  `gws gmail users drafts create --params '{"userId":"me"}' --json '{"message":{"raw":"<base64url>"}}'`
- Create drafts only. Never send email, post comments, or share files without my explicit approval of that action.

## Weights & Biases (W&B): always ask first

- Before starting an experiment, ask: **"Do you want live W&B charts for this one?"** Use AskUserQuestion if you have it.
- Ask once per experiment. Don't ask again for a resume or a later step of the same experiment.
- It's off unless the user says yes. If you can't ask (a background agent, for example), leave it off and say so.
- If yes, follow `docs/wandb.md`. Send numbers only, never prompts, answers or BIRD data.
- Never print or commit the API key.
