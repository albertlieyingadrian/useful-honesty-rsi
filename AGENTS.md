# Project defaults

## Google Workspace: use `gws` by default

- For Gmail, Drive, Docs, Sheets, Calendar and other Google Workspace tasks, use the `gws` CLI (Google Workspace CLI) by default.
- `gws` is signed in as **alberttri23@gmail.com**. Email drafts and other Google actions go to that account unless I name another one.
- The claude.ai Gmail / Google Drive connectors are signed in to a different account (breadd.ai). Use them only when I ask for that account.
- Check the account with: `gws gmail users getProfile --params '{"userId":"me"}'`
- Create an email draft: build an RFC 822 message, base64url-encode it, then run
  `gws gmail users drafts create --params '{"userId":"me"}' --json '{"message":{"raw":"<base64url>"}}'`
- Create drafts only. Never send email, post comments, or share files without my explicit approval of that action.
