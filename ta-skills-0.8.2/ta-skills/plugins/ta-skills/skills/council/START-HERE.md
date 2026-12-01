# Council: start here

Council gets three AI providers to review the same work independently, then helps you decide which findings to act on.

## If you got council through the TA Skills plugin

Council is already installed, and updates arrive through the plugin. Skip the ZIP steps below. Open an Agent-mode chat in the project where you want to use council and send this prompt:

```text
Set up council for the assistant I'm using in this workspace.
It is already installed through the TA Skills plugin, so skip installation.
Verify this assistant can discover it, and test the available review routes
with the fictional example. Do the setup work yourself, preserving my existing
login, default model, provider and permissions.
Save setup progress so I can resume after a restart or sign-in.
If I need to sign in or obtain access, take me to the exact step, explain it in
plain language, then continue verification once it's done.
Show what works, what is blocked, and the next action. Don't submit anything.
```

Then continue from "What happens" below.

## If you received council as a ZIP

Extract the ZIP and keep the whole council folder together. Open an Agent-mode chat in the project where you want to use council, then attach the extracted council folder or include its absolute folder path with this prompt:

```text
Set up council for the assistant I'm using in this workspace.
Read SKILL.md and references/setup.md in the council folder.
Install it for this workspace, verify this assistant can discover it, and test
the available review route with the fictional example. Do the setup work
yourself, preserving my existing login, default model, provider and permissions.
Save setup progress so I can resume after a restart or sign-in.
If I need to sign in or obtain access, take me to the exact step, explain it in
plain language, then continue verification once it's done.
Show what works, what is blocked, and the next action. Don't submit anything.
```

This installs for the project open in that chat. Add "Use a personal installation" if you want it available across projects. You don't need to know what AI Gateway is or edit configuration files.

In VS Code, use the assistant's Agent mode so it can work with files and run commands. Setup targets the assistant in that chat: Codex, Claude Code, Copilot or Local. A host that only answers questions needs an agent with file access to install anything.

## Update an older copy

Extract the new ZIP into a separate folder, keeping its full council folder together. In the assistant you already use, attach that new folder or include its absolute path with this prompt:

```text
Update my existing council skill using this newly extracted council folder.
Read the NEW folder's SKILL.md and references/setup.md first.
Use its NEW installer, or its new file inventory for a native copy.
Find and update the installation this assistant actually uses, keeping its scope
and location. Preserve my existing login, defaults, permissions, isolated
profiles, model catalogs and local extensions. Reuse approved working routes.
Use old setup notes only as hints, then verify discovery and run fresh fictional
checks for three provider families. Save progress for a new chat and show the
result. Do the update yourself. Don't submit anything.
```

An older personal copy in ~/.codex/skills/council can be updated in place. You don't need to uninstall it or create another project copy. You may attach your old setup transcript to help the assistant find existing routes. Basic Memory is optional; old notes are not proof that access still works.

Council members don't need to appear in your main model menu. If you want a specific member, add its exact name to the prompt, for example "Use Claude Opus 5.5 as the Anthropic member." The assistant should test that model through an approved route, such as an existing Claude Code connection or the bundled Gateway Anthropic helper, and report a block if it is unavailable. Adding Opus to Codex's main model menu is a separate setup task.

## What happens

The assistant installs council, checks that your actual assistant discovers it, and tests three different model providers. It uses existing approved access first. The package includes Codex, Claude Code and text-only Zendesk Gateway helpers, so Gateway access can fill a missing provider without installing another AI CLI or changing your default model.

The bundled provider helpers need a working Python 3.9+ runtime on the execution machine. If it is missing, the assistant can still install the skill and use available native delegates; it will explain the supported runtime or manual-review option. It should not launch an operating-system installer just to probe for Python.

Gateway is Zendesk's shared access service for several AI providers. It is optional when your current access already works. Access and organization restrictions still apply; the package cannot grant an entitlement. If access is missing, setup shows the next exact sign-in or access step and saves progress.

Gateway setup also needs access to Zendesk's approved model mappings. If that access is missing, the assistant will identify the single access request needed and keep readiness blocked.

You should see a compact table for installation, discovery and each provider, followed by the next action. Automatic council is ready only after discovery and three completed fictional checks from different provider families.

## Resume after sign-in or a restart

Return to the same workspace and say:

```text
Resume council setup for this workspace.
```

The assistant reads its local checkpoint, checks what is still valid and continues. You shouldn't need to repeat setup commands or reconstruct the previous chat. If you chose a custom credential file or environment variable, you may need to confirm its nonsecret location or name again; never share its contents. Progress lives in private operating-system user-state storage. Setup reports stay in chat. Saved successes are rechecked before declaring council ready.

## Run your first review

```text
Use council to review [my document, proposal, code or skill].
The work is here: [attach it or give an accessible path].
The goal is: [what it should accomplish].
Check especially: [your main concern].
Use three independent providers. Explain the findings and disagreements,
check proposed fixes against the evidence, and apply the useful fixes within
this task. Report anything you couldn't verify.
```

| Assistant | Explicit selection |
| --- | --- |
| Codex desktop, CLI or VS Code | Select council in the skill picker; CLI/editor also support $council. |
| Claude Code CLI or its VS Code assistant | /council |
| VS Code Copilot or Local | Select council from the / menu in the intended assistant. |
| Cursor | Select council from the / menu. |

Each reviewer consumes usage. Council runs up to two rounds by default, stopping earlier when satisfied. You can request another review budget, including continuing until convergence. Three models from one provider are not a full council.

## If access stays blocked

The assistant should first check the supported native, existing CLI and approved Gateway routes. It should report the remaining access problem clearly.

You can then ask: "Prepare a manual council request I can copy into three company-approved assistants from different model provider families, with the evidence included and a place for each actual reply."

Return their replies for synthesis. Manual review is a separate fallback. If you only have one provider, you can request a clearly labeled single-provider review.

[Supported hosts and testing limits](references/hosts.md)
