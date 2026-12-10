# Repository health monitor

GitHub Actions checks this repository daily at **10:17 AM India Standard Time** (04:47 UTC). The [latest maintenance report](MAINTENANCE.md) records the execution time, the Git revision, and the results. All checks run on a standard GitHub-hosted runner using Git and Python's standard library.

- **README links** checks that relative file and directory targets in inline Markdown links exist and are tracked. External URLs and fragment IDs are outside this check.
- **Git object integrity** runs `git fsck --full --no-dangling` against a full checkout.

The first run each IST day publishes the report to the default branch with an `automated health report` commit message. Further runs that day skip the report and commit. If a check fails, the workflow publishes the findings and then marks the run as failed. The workflow uses the built-in `GITHUB_TOKEN` with `contents: write` in the maintenance job. The owner’s verified GitHub noreply email is the commit author and GitHub Actions is the committer.

## Run, change, or disable the workflow

- **Run once** from **Actions → Daily repository maintenance → Run workflow**. Select the default branch.
- **Change the time** by editing the UTC `cron` in the [workflow](.github/workflows/daily-maintenance.yml). The report date and duplicate guard use the `TZ` setting. Change `TZ` and the report’s time zone label together if you switch time zones.
- **Change the checks** in the [health-check script](scripts/check_health.py).
- **Pause all runs** from **Actions → Daily repository maintenance → ··· → Disable workflow**. Use **Enable workflow** to resume.
- **Pause scheduled runs only** by removing the `schedule` block from the workflow and keeping `workflow_dispatch`.

GitHub may delay scheduled runs. Public repositories can have scheduled workflows disabled after 60 days without repository activity. Commit contributions can take up to 24 hours to appear on the profile.
