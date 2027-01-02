![SAVEgitHUB](capa-savegithub-variado-forte.gif)

# SAVEgitHUB

A daily tidy-up of your GitHub. It checks all your repositories and opens a report here, which reaches you by email. [Português](README.pt-BR.md)

![Example report with made-up data](docs/report.svg)

## What it checks

- broken workflows
- public repositories without a license, and repositories without a description
- inactive or almost empty projects, open issues and pull requests
- your achievements: what you did today and what is left for the next tier
- an inventory of each project: language, workflows, release, website and discussions

It **only reads**. It never deletes, merges or changes visibility. The only thing it writes is its own report.

## Install

1. Click **Use this template > Create a new repository** and choose **Private**.
2. In your copy, open **Actions > Tidy up > Run workflow**.

That is it. The report shows up under **Issues**, then every day at 11:00 UTC.

## Include your private repositories (optional)

1. [Create a key](https://github.com/settings/personal-access-tokens/new?name=SAVEgitHUB&actions=read&contents=read&issues=read&pull_requests=read). Under **Repository access** choose **All repositories**, keep the four permissions read-only and click **Generate token**.
2. In your copy: **Settings > Secrets and variables > Actions > New repository secret**, name `SAVE_TOKEN`.

Each person uses their own key. With a key your copy must stay **private**, because the report names your repositories. When the key expires the report stops until you create a new one.

## Settings (`config.json`)

| Option | Meaning |
|---|---|
| `idioma` | `en` or `pt` |
| `fuso` | hours from UTC, such as `-3` |
| `ja_tenho` | single-tier achievements you already have |
| `provas` | repositories that publish `provas/ULTIMA.md` on a `prova-semanal` branch |

## Credits

Idea by André Gazire ([@gazzire](https://github.com/gazzire)). If it helps you, please leave a star. MIT license.
