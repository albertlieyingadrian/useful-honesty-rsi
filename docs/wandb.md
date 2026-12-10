# Live charts with Weights & Biases (W&B)

Optional, and **off unless you turn it on**. Modal shows whether a job is running; W&B shows how the results are going, round by round. Results are the same either way.

## One-time setup

1. Make an account at [wandb.ai](https://wandb.ai) and copy your key from [wandb.ai/authorize](https://wandb.ai/authorize).
2. Add it to `.env` (already ignored by git): `WANDB_API_KEY=...`. Don't paste it into a chat.
3. Give it to Modal:
   ```bash
   (set -a; . ./.env; python3 -m modal secret create uhr-wandb WANDB_API_KEY="$WANDB_API_KEY" > /dev/null)
   ```

## Use it

Put `EXPERIMENT_WANDB=1` before the command:

```bash
EXPERIMENT_WANDB=1 python3 -m modal run --detach modal_app/harness.py --step paired --profile h2_practice
```

Charts appear at wandb.ai in the project `useful-honesty-rsi`, one line per run: J, admits visible errors, flags hidden errors, false alarms, pass rate, and whether the rewrite was accepted.

## Good to know

- **Only numbers are sent** as results, plus run labels and basic machine info (computer name, command, GPU and CPU use). No prompts, answers, queries or BIRD data. Check that the W&B project is set to private.
- **It can't break a run.** If W&B fails, it prints a warning and the experiment continues.
- **Don't stop a test early because the chart looks good.** That makes the result unfair.
