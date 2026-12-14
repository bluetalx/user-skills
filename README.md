# user-skills

Skills for [Claude Code](https://code.claude.com/docs).

## kazi

Kazi researches a subject before you start the work that depends on it. It plans the topics with you, saves the web pages or local files it uses as Markdown, and has one agent per topic write a reference from those saved sources. A script checks that no source was changed after it was saved. What the research could not answer is listed too.

### Requirements

- Claude Code 2.1.271 or later
- [uv](https://docs.astral.sh/uv/), which runs the two Python scripts and installs what they need

### Install

```
claude plugin marketplace add bluetalx/user-skills
claude plugin install kazi@user-skills
```

### Use

Start a new session in your project and say, for example:

```
Use kazi to research <subject> for <the work>.
```

Kazi first asks about the work, then how to run:

- `together`: you make every decision.
- `semi`: kazi decides and stops only when something needs you.
- `auto`: kazi asks nothing after the first questions and reports at the end.

It writes two folders into the folder you choose: `sources/`, the saved pages, and `references/`, an `index.md` and one reference for each topic. Read `index.md` first.

### Good to know

- The writers read every saved source in full, so a wide subject uses many tokens. You can set a ceiling in KB at the start.
- Pages that need a login or JavaScript cannot be saved by the script. You can save such a page by hand and give kazi the HTML file.
- The saved sources are copies of other people's pages. Check their terms before you publish them.
