---
name: setup-t3
description: Install, configure or verify T3 Code on a Mac with the TA team's Zendesk Gateway setup and GPT-6.3 Astra on Persistent. Run when selected by name.
---

# Set up T3 Code from Codex

Do the setup for the person. A bare invocation requests Patrick's T3 setup.
The target is a new T3 thread that uses **GPT-6.3 Astra** with **Persistent**
without picking a model manually. Use the person's own access. Keep their
regular Codex settings, login, plugins and MCP connections intact.

Read `~/.ta-skills/setup-t3.md` if present. Save lasting preferences there
only when asked. Never write a customer's name, personal identifiers, account
details, local paths or credentials there. Resolve scripts from this skill's
directory. Use a private, empty working folder outside customer projects.

## Inspect first

For **check only**, inspect the existing files locally and run
`python3 scripts/verify_t3.py` without `--project`, using the actual
instance ID. Report which checks passed and stop. No installs, changes,
network calls, sign-in, provider launches or test threads.

1. Check macOS, the architecture, Python 3.9 or newer, T3 Code, its CLI and
   the trusted Codex executable. Prefer the Mac app's bundled Codex. Check
   the actual Codex home and T3 base directory. Respect `CODEX_HOME` and
   `T3CODE_HOME`, which normally point to `~/.codex` and `~/.t3`.
2. Run `bash scripts/install_t3.sh` without flags to check the app. Check
   for a managed or nonstandard install before adding one. When available,
   run `t3 policy show` and inspect the relevant provider settings and
   project overrides. Respect managed restrictions and disabled providers.
   Don't change another account or start a competing T3 server.
3. Choose the [Gateway route](references/gateway.md) from local metadata
   only. Defer sign-in, network requests and all provider tests until
   approval. Inspect only the fields needed for setup. Never print tokens,
   auth files, full settings, environment dumps, private logs or raw
   helper output. Never ask for a credential in chat.
   Check the [other providers](references/providers.md)
   for the full setup using only local inventory. Skip them for an
   Astra-only request.
4. Preview the changes with `python3 scripts/setup_t3.py` and the selected
   route flags. For a bare invocation, propose `--layout --auto --resume-limited`
   together. Leave them off for an Astra-only request. If the Gateway
   helper is missing, include its installation in the plan and run the
   preview once it's available.

## Get one approval and do the work

Show the person the proposed installs, affected files, changes to T3,
backup and undo plan, and synthetic test requests that can incur usage.
Include the empty test project and thread. Wait for approval before making
changes. Ask for local sign-in only when required. Do the rest yourself.

1. If T3 is missing, use the approved company installer or run
   `bash scripts/install_t3.sh --apply`. The latter verifies the pinned Mac
   release, signature and Gatekeeper assessment and installs in
   `~/Applications`. Keep a working installation. Never bypass a failed
   integrity check. Open the app once if needed for onboarding and the
   bundled CLI. Use the installed app's own launcher at `bin/t3` under
   its T3 home. Check `t3 policy show` and `t3 thread configure --help`
   with that absolute path before editing.
2. Finish Gateway sign-in and preview again. Use the same binary and homes
   throughout. Preserve existing instances used for a different account
   or route, including the stock Codex instance if it has active users.
   Where policy permits an additional instance, preview a free ID
   with `--instance codex-zendesk` and use it for every subsequent command.
   Never use a second instance to bypass a disabled provider or hidden model.
3. Match **Auto** permissions with `--auto` and automatic retry of
   rate-limited threads with `--resume-limited` only if the person approved
   those choices in the plan. Otherwise preserve their explicit settings.
   If permissions are unset, propose **Approval Required**. T3 0.1.17
   can otherwise default to Full Access. Persistent works independently
   of permissions and automatic resume. Use `--layout` for Patrick's
   sidebar, fonts, chat width, panels, effort label, steering follow-ups,
   skills menu, tool calls, text wrapping, stacked diffs and compaction
   on return. Preview only the approved choices again before applying.
4. Save active work first. When changes are needed, quit T3 normally if
   idle. Never close the app hosting this run, interrupt active work, force
   quit, or delete a runtime record. If running inside that T3 instance,
   stage the plan and resume from standalone Codex. Rerun the same preview
   command with `--apply`. It tests the selected Codex app server, picker,
   provider, Astra and Persistent before saving. Keep the backup names
   and the `--expect-route` value printed by the successful run.
   Complete any approved additional providers before reopening T3.

## Verify and finish

Open the installed T3 app in the intended environment. Wait for provider
discovery. Confirm the effective permissions. Recheck the approved upstream
and auth method in the actual Codex config or adapter. The verifier
compares T3's launch settings and cannot detect a change behind a provider ID.
Run the following command using the actual instance ID, the value from
`--apply` and the absolute path to the app's CLI.

```sh
python3 scripts/verify_t3.py --instance INSTANCE --expect-route VALUE --t3 CLI
```

Once it passes, rerun it with `--project PATH`. Use a new absolute path
under a private directory you own, outside repositories and customer
folders. The verifier checks the saved launch settings, creates a new
empty directory and registers it in T3 before the test.

The verifier starts a thread with **no model override**, checks its exact
reply, then reads the actual instance, model and effort with
`t3 thread configure`. A menu entry or CLI test alone is insufficient.
Report the T3 result, any additional providers tested, and any unverified
part separately. Tell the person where to see **Astra 6.3 > Reasoning >
Persistent** in a new thread. Existing threads can keep different settings.

If a check fails, distinguish routing, access, unsupported versions and
project defaults. Retry after a concrete fix. If activation still fails,
quit the idle app and reverse this run's edits. Restore private backups
only when the corresponding files haven't changed since setup. Otherwise
revert only your fields. Remove only unchanged files you created. Check
the previous setup still opens. Leave existing apps, projects, history,
credentials, shell profiles, startup jobs and login settings alone.
