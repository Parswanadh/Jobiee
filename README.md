# Jobiee

[![ci](https://github.com/Parswanadh/Jobiee/actions/workflows/ci.yml/badge.svg)](https://github.com/Parswanadh/Jobiee/actions)

Jobiee finds jobs around Bengaluru, ranks them against your profile and tailors your resume to the ones you pick. It runs on your own laptop and works without any API keys. It never applies for you.

![Setting up a profile, ranking jobs and tailoring a resume](docs/demo.gif)

## Try it

You need Python 3.11 or newer.

```bash
curl -fsSL https://github.com/Parswanadh/Jobiee/raw/main/install.sh | bash
cd Jobiee && source .venv/bin/activate
jobiee onboard
jobiee jobs --top 20
```

The installer also downloads a browser for scraping, so give it a few minutes.

`jobiee onboard` asks about your skills and the roles you want, and it can read your resume PDF. Your answers are saved in `~/.jobiee/profile.json`.

`jobiee jobs` on its own only ranks five sample jobs, so you can see how it works offline. For real listings, add `--live`:

```bash
jobiee jobs --live --top 30
```

For now, the five sample jobs still show up in that list too.

## Tailoring your resume

```bash
jobiee tailor --jd job.txt --out tailored.md
```

You can also run `jobiee dashboard` and do everything in the browser at http://127.0.0.1:8000, or use `jobiee tui` in the terminal. The terminal screen needs Python 3.12 and `pip install -e ".[tui]"`.

`jobiee outreach --company "Name"` drafts an email to a company. It only writes the draft and never sends it. The older `jobiee pipeline` command can send emails, but only if you turn off `dry_run` in your profile file.

## How it works

- Duplicate jobs are removed first.
- Each job gets a score from how many of your skills, roles and interests appear in it. It only looks for exact words, so it can miss a job that words things differently.
- If it finds an AI tool, such as the Claude or Codex command line or a Gemini key, it sends your profile and the job description there to write the resume. If it finds none, it uses simple rules and nothing leaves your laptop.

Copy `.env.example` to `.env` if you want to add a key.

## Not done yet

- It does not filter by location, so some jobs may be in other cities.
- Resumes come out as Markdown, not PDF.
- Live listings can stop working when a job site changes its pages.

[docs/COMPARISON.md](docs/COMPARISON.md) compares it with other job tools.

If it tailors a resume badly, please open an issue with the job description. Small pull requests are welcome too, and [CONTRIBUTING.md](CONTRIBUTING.md) explains how.

MIT licence.
