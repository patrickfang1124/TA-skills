# Host compatibility

Installation targets below follow official documentation checked November 10,
2026. Use the paths for the assistant running this chat, on its execution machine.
`~` means that machine's user home, including on Windows.

| Assistant | Personal skills root | Project skills root | Installer |
| --- | --- | --- | --- |
| Codex desktop, CLI or Codex IDE extension | `~/.agents/skills` | `.agents/skills` | `--target codex` |
| Claude Code CLI or its own extension | `~/.claude/skills` | `.claude/skills` | `--target claude` |
| VS Code selected Codex harness | `~/.agents/skills` | `.agents/skills` (also discovers `.github/skills`) | `--target vscode --assistant codex` |
| VS Code selected Claude harness | `~/.claude/skills` | `.claude/skills` | `--target vscode --assistant claude` |
| VS Code Copilot or Local harness | `~/.copilot/skills` | `.github/skills` | `--target vscode --assistant copilot` (or `local`) |
| Cursor | `~/.cursor/skills` | `.cursor/skills` | `--target cursor` |

Each root contains a `council` folder with `SKILL.md` and its supporting files.
The installer also notices existing Codex legacy copies in `.codex/skills` and
Cursor-compatible copies to avoid creating another copy in the same scope.
Cursor also documents .agents/skills plus Claude/Codex compatibility roots (.claude/skills and .codex/skills), in both project and user scope. The table shows its preferred new-install root. Multiple copies or a custom root require checking which copy the client uses.
The VS Code selected Codex harness also discovers workspace .github/skills; use --target vscode --assistant codex for that context. Standalone Codex keeps its native roots. Copilot compatibility includes project .agents/skills and .claude/skills, plus personal ~/.claude/skills. The installer notices these supported copies before creating another.
Do not infer active discovery solely from a successful copy.

VS Code's Codex and Claude harnesses use their own directories, not the Copilot
directory. VS Code Local also supports `.agents/skills` and `.claude/skills`;
prefer an existing active copy, passing its verified root with `--skills-dir`.
Do not depend on deprecated `chat.agentSkillsLocations` settings for portability.
For another VS Code extension, verify that extension's skill support and actual
path before installing with `--skills-dir`.

The Python installer uses only the standard library and platform-aware paths.
It requires Python 3.9+; so do all three bundled provider helpers. The assistant can copy and verify files using native
tools when Python is absent, then use available native delegates or the documented runtime/manual fallback. OS installer stubs are not working runtimes. No shell-specific installation script is required.
Windows and Linux path support in the code does not constitute a live test on
those operating systems.

For remote/SSH/WSL/containers install and test on the remote execution host.
For cloud or managed clients use the host's supported installation mechanism;
personal local folders do not automatically transfer. Managed restrictions and
model access still apply. A skill cannot grant access to three providers. For the tested direct Gateway helper routes, readiness also requires accessible approved mappings for both requested and returned model IDs. CLI routes without a returned identifier follow setup.md's fixed-model invocation/profile rule. Current catalog metadata alone did not establish every mapping; the company fixed-model source or an equivalent approved source is needed.

## Check discovery in the current assistant

- Codex: inspect this chat's actual skill inventory or picker for council. After project installation, reload/start a chat in that project if the installed version needs it. In CLI/IDE, $council is an explicit invocation. Confirm the loaded path when the host exposes it.
- Claude Code: use /council in the installed project. If the command is not available, restart that project session and inspect the command/skill inventory. Check project and personal precedence when both exist.
- VS Code: first identify the selected assistant. Use its council skill selection/invocation from START-HERE. Codex and Claude follow their own directories, while Copilot/Local use their supported skill menu. Reload only when the installed extension requires it.
- Cursor: inspect council in the / skill menu in the intended project; start a new chat/reload if necessary for that installed version. Check compatible personal/project copies when precedence is ambiguous.

A manually read SKILL.md or a successful directory copy is not proof of client discovery. If the acting assistant cannot inspect the user's editor UI, save that stage as unverified and give the exact invocation to try, then resume from the result. Do not claim the interface was tested from its documented path alone.

## Verification coverage

Observed during development on November 10, 2026. Live rows below identify the revision they exercised; they are not byte-identical end-to-end certification of every later edit. The external review report records exact fingerprints and which final checks were repeated.

| Check | Result |
| --- | --- |
| Automated installation, rollback and helper checks | 146 checks passed on Python 3.9.6 and 3.12.13 on macOS; one native Windows junction test is skipped there. Includes Gateway response, proxy configuration, simulated junction and checkpoint metadata cases. |
| Codex CLI codex-cli 0.167.0-alpha.3.2 | Observed on v1.1.2: fresh project discovery and a fictional OpenAI member review completed. Helpers have since been revised and regression-tested. |
| Claude Code 2.1.160 (Claude Code) | Observed on v1.1.2: fresh project discovery, /council invocation and a fictional Anthropic member review completed. Helpers have since been revised and regression-tested. A separate fresh session performed project installation and offline checks itself. |
| VS Code and Cursor targets | Their directory installation paths were exercised on macOS. Their actual client interfaces and model execution were not tested. |
| Claude helper real file-review mode | Observed on v1.1.2: a fictional file review completed with zero reported permission denials and returned a random marker present only in the source file. Individual tool calls were not captured. |
| Three-provider fictional test | Earlier Gateway helper revision (SHA256 prefix 21b917ec) completed OpenAI, Anthropic and Z.ai checks at provider-default effort using an explicit existing approved token file and protocol-specific APIs. No private adapter was used. All identified the unsupported savings claim and proposed measurable evaluation. Word-count guidance was not a pass criterion. The Anthropic catalog was incomplete; its selected model completed the direct smoke test. A separate larger-page probe found the intended model in that listing. |
| Nine-file personal upgrade and fresh-chat resume | Earlier fingerprint prefix 07c9abce: an actual v1.1.2 archive was upgraded in a disposable custom CODEX_HOME on macOS. Upgrade and new-chat resume completed six Gateway fictional checks, including requested Opus 5.5. Synthetic settings/profile and local extras were unchanged; no additional backup or reinstall; checkpoint 0600. Independent native inventory verified the enabled user path. The three provider helpers remain identical; the installer now also rejects an invalid explicit workspace path in personal scope. Later changes are separately reviewed and regression-tested. No fresh SSO or Basic Memory service was exercised. |
| Explicit credential choice across fresh-chat resume | Candidate fingerprint prefix 4a1900b8: with a simulated prior explicit-file selection, synthetic stale default and available fake aigw, a fresh Codex CLI chat requested only the approved file location, invoked neither child authentication helper, marked old checks unverified, and preserved tracked settings. No original selector or credential value was saved. |
| Installed aigw token route | Unit-simulated only, including explicit selection and timeout; not live-exercised. Live Gateway checks used an existing approved token file or environment interface. |
| HTTP CONNECT proxy routing | Unit-simulated, including NO_PROXY and unsupported credential/scheme refusal; not live-tested through a proxy. HTTPS/authenticated/SOCKS proxy configurations need an approved integration. |
| Windows, Linux, SSH, WSL, containers, hosted/cloud | Not live-tested. Native Windows junction regression is present but skipped on macOS; detector cases are simulated there. |
| Native file-copy fallback and resume | Candidate fingerprint prefix f718fbe3: two fresh offline Codex CLI chats used native Node/shell tools under a simulated no-Python restriction. All 11 installed files matched, resume created no backup or extra project paths, one checkpoint remained 0600, and tracked settings were unchanged. Provider stages stayed unverified. The machine itself still has Python; the supervising harness used it. |
| Exact START-HERE bootstrap prompt and assistant-run online route setup | Earlier fingerprint prefix 4f6a8e96: clean Codex CLI first-use and separate fresh resume completed with the exact prompt, actual discovery and six semantic fictional passes through the bundled Gateway helper using an existing approved environment interface. All 11 installed files matched; no extra project paths or backups; checkpoint 0600; tracked config/login hashes unchanged. Command-trace audit found no private Council helper reads/invocations. Personal Council metadata was visible in the shared-home inventory, so this was not isolated-HOME testing. No fresh sign-in was exercised. The external report binds later targeted checks to their actual fingerprints. |

File installation, runtime discovery and completed provider reviews are separate
checks. The three-provider test verifies the bundled Gateway route with existing approved access. It does not establish a new user's access. No fresh provider onboarding was tested.
Documentation compatibility is not certification of every app version, custom
configuration, policy or account. Keep a blocked or untested stage visible.

## Official sources

- [OpenAI: Build skills](https://learn.chatgpt.com/docs/build-skills)
- [Anthropic: Extend Claude with skills](https://code.claude.com/docs/en/skills)
- [Anthropic: CLI reference](https://code.claude.com/docs/en/cli-reference)
- [VS Code: Agent skills](https://code.visualstudio.com/docs/agent-customization/agent-skills)
- [Cursor: Agent Skills](https://cursor.com/docs/skills)
