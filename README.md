TA Skills plugin, version 0.8.2 (13 skills)
Built 2026-12-01. Commit 4571f31 on both branches, main and stable.

What is in this zip

  ta-skills.bundle   The Git repository with its history and both branches.
                     Use this one to create the Zendesk repository.
  ta-skills/         The same files as a plain folder, for reading only.

To create the repository at Zendesk

  git clone ta-skills.bundle ta-skills-repo
  cd ta-skills-repo
  python3 -m unittest discover -s tests -v

Then follow docs/HANDOFF.md, section 1: create the private repository, push
main and stable, turn on Issues, put the repository's real name in the README,
and add the repository address to the plugin manifest.

Before inviting anyone else

  Run each skill once yourself. docs/HANDOFF.md section 4 lists the checks that
  could only be done inside Zendesk (Gateway, Datadog, Certinia, Monitor, the
  desktop app). install-multi-model and billable-hours have never run for real.
