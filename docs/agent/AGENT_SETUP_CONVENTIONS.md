# Akademos Agent Setup Conventions

## Why this structure exists

Persistent repository context, shared behavioral principles, scoped rules, reusable workflows, and product requirements serve different purposes. Keeping them separate reduces contradictory instructions and prevents every task from loading every technical detail.

## File responsibilities

| Location | Responsibility | When the agent should load it |
|---|---|---|
| `AGENTS.md` | Short project summary, durable constraints, workflow, safety, and mandatory instruction pointers | Every task in this repository |
| `docs/agent/CODING_AGENT_PRINCIPLES.md` | Vendor-neutral behavioral standards for reasoning, changes, tool use, verification, and reporting | Every task; required by `AGENTS.md` |
| `.agents/rules/*.md` | Narrow coding invariants for matching file types | When matching files are edited/read |
| `.agents/skills/<name>/SKILL.md` | Repeatable, multi-step workflow for one domain | Only when the task matches the skill |
| `docs/project/` | Product purpose and frozen scope | Product/scope tasks |
| `docs/requirements/` | Testable, milestone-specific requirements | Before implementing a milestone |
| `docs/architecture/` | Architecture and explicit technical decisions | When changing system boundaries or technology |
| `docs/research/` | Research question, assumptions, evaluation limits | Research/model/evaluation tasks |
| `docs/development/` | Brief dated work log and verified outcomes | At the end of each work session |

## Antigravity conventions

- Workspace skills use `.agents/skills/<skill-folder>/SKILL.md`.
- Each skill has YAML frontmatter with a concise `name` and a specific `description`.
- Skills should be focused. Move lengthy schemas and examples into `references/` rather than building one giant skill.
- Rules live in `.agents/rules/*.md`. Each rules file needs valid YAML frontmatter including `trigger`; use `always_on`, `model_decision`, `glob`, or `manual` as appropriate.
- Keep `.agents/rules/` files directly inside that directory unless `.agents/rules.json` is explicitly configured. Antigravity documents that it scans immediate children, not arbitrary nested folders, by default.
- Root `AGENTS.md` needs no YAML frontmatter and is the concise always-on entry point.

## Operating discipline

1. Explore the repository and read the relevant requirement.
2. Create a short implementation plan naming files and tests.
3. Implement the smallest coherent slice.
4. Verify with executable checks.
5. Review the diff and report evidence.

Do not store day-specific implementation instructions permanently in root `AGENTS.md`. Put them in `docs/requirements/day-NN/`. Do not create empty day folders for work that has not been specified yet.

## Research sources used for this setup

- Google Antigravity, *Agent skills*: https://antigravity.google/docs/skills/
- Google Antigravity, *Rules*: https://antigravity.google/docs/rules/
- Google Antigravity, *CLI best practices*: https://antigravity.google/docs/cli/best-practices/
- Google Gemini CLI, *GEMINI.md context files*: https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md
- Anthropic, *Claude Code: Best practices for agentic coding*: https://www.anthropic.com/research/claude-code-best-practices
- OpenAI, *Testing Agent Skills Systematically with Evals*: https://developers.openai.com/blog/eval-skills

These references inform the organization and workflow. They do not override Akademos-specific requirements or the active user's decisions.
