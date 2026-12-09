# Putting this skill on GitHub

Steps for the maintainer. Commands assume macOS Terminal; replace `YOUR-USERNAME` with
your GitHub user name.

## 1. One-time git setup

If git has never been told who you are on this computer:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Use the email of your GitHub account (or GitHub's private `noreply` address from
github.com/settings/emails).

## 2. Make the first commit

The repository is already initialized with every file staged.

```bash
cd ~/Downloads/prompt-optimizer-skill
sed -i '' 's#OWNER/#YOUR-USERNAME/#g' README.md
git add -A
git commit -m "Prompt Optimizer skill: first version"
```

The `sed` line fills in the install commands in the README. You can also change the
author name in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and
`LICENSE` from "prompt-optimizer contributors" to your own name.

## 3. Create the empty repository on GitHub

1. Go to https://github.com/new.
2. Repository name: `prompt-optimizer-skill`.
3. Choose **Public** so anyone can install it.
4. Leave "Add a README", ".gitignore" and "license" **unticked** (the repo already has them).
5. Click **Create repository**.

## 4. Push

```bash
git remote add origin https://github.com/YOUR-USERNAME/prompt-optimizer-skill.git
git push -u origin main
```

If git asks for a password, GitHub needs a personal access token instead (github.com >
Settings > Developer settings > Personal access tokens), or sign in once with the GitHub
CLI: `brew install gh`, then `gh auth login`, then push again. GitHub Desktop also works:
File > Add local repository, pick the folder, then Publish.

## 5. Add a downloadable zip for claude.ai users (optional, recommended)

```bash
./package_skill.sh
```

Then on GitHub: **Releases > Draft a new release**, tag `v1.0.0`, and attach
`dist/prompt-optimizer.zip`. The README tells claude.ai users to download it from there.

## 6. Check that installing works

In Claude Code:

```
/plugin marketplace add YOUR-USERNAME/prompt-optimizer-skill
/plugin install prompt-optimizer@prompt-optimizer-marketplace
```

Then ask: "Optimize this prompt for ChatGPT: write a cold email to CTOs about our data tool".

## 7. Help people find it (optional)

On the repository page, click the gear next to **About** and add topics such as
`claude-skills`, `agent-skills`, `claude-code-plugin` and `prompt-engineering`.

## Releasing an update

Edit, then bump `version` in `.claude-plugin/plugin.json`, commit and push. Plugin users
get it with `/plugin marketplace update prompt-optimizer-marketplace`; attach a new zip to
a new release for claude.ai users.
