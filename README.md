# Math Frontier

Math Frontier helps researchers run an AI-assisted campaign on an open mathematical problem. It surveys the literature, maps known barriers, picks a verifiable subproblem, and records results, dead ends and unfinished work in a campaign ledger. Claims carry an evidence level from V0 (unverified) through V4 (Lean-checked). Literature results are marked KNOWN and cited.

## Install

| Platform | Package or location | How to start |
| --- | --- | --- |
| Claude | [math-frontier-skill.zip](https://github.com/devsnkr/math-frontier/releases/latest/download/math-frontier-skill.zip) | In **Customize → Skills → Create skill → Upload a skill**, upload the ZIP. Enable code execution for the bundled scripts. |
| Claude Code | `skills/math-frontier/` | Copy the folder into `~/.claude/skills/` or the project's `.claude/skills/`. Invoke `/math-frontier`. |
| ChatGPT workspace with skill uploads | [math-frontier-skill.zip](https://github.com/devsnkr/math-frontier/releases/latest/download/math-frontier-skill.zip) | Open **Plugins → Skills → Add → Upload from your computer**. Select the installed skill with `@`. |
| Codex | `skills/math-frontier/` | Copy the folder into `~/.agents/skills/` or the project's `.agents/skills/`. Invoke `$math-frontier`. |
| OpenAI Plugin Directory | [math-frontier-openai-plugin.zip](https://github.com/devsnkr/math-frontier/releases/latest/download/math-frontier-openai-plugin.zip) | Publisher submits the ZIP in the OpenAI developer portal. This edition targets local threads in ChatGPT desktop. |

[Claude upload guide](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) · [Claude Code skills](https://code.claude.com/docs/en/skills) · [ChatGPT skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Codex skills](https://learn.chatgpt.com/docs/build-skills)

Start with a calibrated task. “Use Math Frontier to run the bundled Mantel bound example with N=8. Create a campaign, reproduce the known optimum and show the ledger audit.” For a research task, specify the conjecture or bound, the success criterion and the available verification tools.

The bundled command-line tools use Python 3.10+ and Bash for verifier detection and setup. Lean, SageMath, PARI/GP and additional Python packages are optional. See [verification](skills/math-frontier/references/verification.md). Configure optional stdio MCP servers separately in Claude Code or Codex. The OpenAI plugin uses the bundled ledger CLI and the host’s literature-search tools. [Local MCP setup](skills/math-frontier/references/mcp-setup.md)

When delegation is unavailable, Math Frontier runs the research roles sequentially and records the verification it actually performed. V3 requires an independent adversarial review. Save campaign files from temporary sessions and attach them again when resuming.

## Publishing

Use a public GitHub repository as the main distribution point. Keep `README.md` and `skills/math-frontier/` at the repository root, and attach both ZIP files to a GitHub Release. Install from GitHub with `npx skills add devsnkr/math-frontier --skill math-frontier`. Installs through the CLI can surface the skill in the Skills.sh leaderboard. [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) · [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) · [Skills.sh listing FAQ](https://www.skills.sh/docs/faq)

For the OpenAI Plugin Directory, submit the plugin ZIP as **Skills only**, select the verified developer identity, and run the portal checks. The package targets desktop execution for local campaign files and optional mathematical verifiers. Test a clean installation before submitting. [OpenAI submission guide](https://developers.openai.com/plugins/deploy/submission) · [Desktop-only plugins](https://developers.openai.com/plugins/deploy/desktop-only)
