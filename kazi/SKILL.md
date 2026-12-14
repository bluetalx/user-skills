---
name: kazi
description: "Use only when the user asks for research with saved sources or says kazi."
metadata:
  version: "0.14"
---

# kazi

Kazi researches a subject before work that depends on it, so that the work is not done with missing or outdated knowledge.

One run of kazi is a dig. `<target>` is the folder of the work the research is for. A dig writes there:

- `<target>/sources/<YYYY-MM-DD>-<subject>/<NN>-<topic>/`: the sources of one topic.
- `<target>/sources/<YYYY-MM-DD>-<subject>/unused/`: the sources taken out of the scope.
- `<target>/sources/<YYYY-MM-DD>-<subject>/whole/<NN>-<topic>/`: the whole page of each source that was cut down to some of its sections.
- `<target>/references/<YYYY-MM-DD>-<subject>/`: `index.md`, and one reference for each topic, `<NN>-<topic>.md`.

The date is the day the dig starts. `<NN>-<topic>` is the topic's number and title in `index.md`, in lowercase kebab-case. `<kazi folder>` is `${CLAUDE_SKILL_DIR}`, the folder of this file. Put a path that holds a space in quotes.

## How a dig runs

Each step below names its decisions with "Decision:". Who makes a decision depends on the way the dig runs. Ask the caller which way, unless they have said it:

- `together`: the caller makes every decision. At each decision, stop, show what you found and ask.
- `semi`: you make the decisions and go on. Stop and ask only when the scope has to change, when you find something new that is worth researching, when keeping to the budget would leave something that must be known without a source, when a source cannot be had, or when something unexpected happens.
- `auto`: after step 1 you make every decision and ask nothing. You report at the close.

When you ask for a decision, give the choices, say which one you propose and why, and say what the caller did not ask for but the work may need. Where the environment has a tool that shows the caller a question with choices, use it.

## Scope

After the topics are decided, when you see a topic, a method or a tool that the plan lacks, write it in `index.md` under "Proposed". Do not research it before it is approved. Do not drop a find silently. In `together`, show the find at that step's decision. In `semi`, stop and ask if it is worth researching. In `auto`, show it in the report at the close.

## 1. Understand the work

1. Learn the work by talking with the caller, one question at a time: what will be built or decided, what the caller's own questions and worries are, what the work will be done with (tools, versions, methods), what is already decided, and where the target folder is. Do not guess what the caller has not said; ask.
2. Ask which of the project's files to read, and read no others. Ask also whether there are local files to use as sources, such as a local doc set. Do not read those; save them as sources in step 4.
3. Say back what you understood and ask whether it is right. Do this in every way of running.
4. In `semi` and `auto`, ask how deep the dig goes, for the whole dig or topic by topic. If the caller does not say, it is `normal`.

   - `narrow`: one source for each thing that must be known, of the highest rank that answers it.
   - `normal`: the same, and a second source, of another rank where there is one, for each thing that a decision of the work rests on.
   - `wide`: all three ranks are looked at for every topic, and a thing gets every source that says what the others do not.

   The caller may also set a budget: a ceiling on the total size of the sources, in KB. The writers read all of the sources, so their size is what the dig costs. A budget is a ceiling and not a target. If the caller sets none, there is none. Ask also whether a reference is to be audited at the close (point 2 of step 7): in these two ways you do not ask again.

## 2. Look

1. Write your own outline first, from what you know: the parts of the work, the ways each part can be done, and what you are unsure of. Check how current your knowledge is: a version, an edition or a date.
2. Look. Read lists, not pages: the tables of contents of the sources that own the subject, what has changed since what you know, and a search for how this work is done now. Add to the outline every part and term you did not have.
3. Search for the ways you do not know. For each part of the work that can be done in more than one way, search for other ways, not for the way you know: "<task> alternatives", "<the way you know> vs", "<task> <this year>". Look also where people compare ways: forums, discussions, videos. Read only the lists of results and open no page. Write every way and tool you see under "Alternatives", with where you saw it and whether you knew it.

- **Decision:** whether to look at another place or way. Show where you looked and what you saw there that you did not know.

## 3. Topics

A topic missing from the plan is knowledge missing in the work. A topic that is not needed wastes usage.

1. Turn the outline into topics. For each topic write what must be known and why the work needs it. Mark with "(decision)" each thing that a decision of the work rests on. A writer gets only the topic's title: word it so that it covers every thing the topic must know. Every question of the caller goes into a topic. Keep any other topic only if the work can go wrong without it. Topics do not overlap: a fact has one topic where it belongs. Each alternative goes into a topic, or under "Left out" with the reason. Note where each topic came from: the caller's question, your outline, or the look.

- **Decision:** which topics. Show each one: its title, what the work can get wrong without it, and where it came from. Show also what you left out.

2. Write `index.md` with these headings:

   ```markdown
   # <subject>

   Planned by <model> on <YYYY-MM-DD>.

   ## Work
   ## Sources
   ## Topics
   ## Alternatives
   ## Left out
   ## Proposed
   ## Named in the sources
   ## Not saved
   ## Not found
   ```

   "Work" names the work, what it will be done with, what is already decided, and the way the dig runs. "Topics" are numbered, each with its title, what must be known and why. "Left out" gives each thing not researched and the reason. "Proposed" holds the finds made during the dig that are worth researching, each with its date and whether it was approved. "Sources" and "Not saved" are filled in step 4, "Not found" in steps 4 and 5, "Named in the sources" in step 5.

   Each entry under "Not found" is one thing that must be known and has no answer, with its cause and the next step, so that a later session can close it without doing the dig again. The causes:

   - Left out for the budget: name the section and its page in `whole/`, the source in `unused/`, or the URL.
   - No source found: say where you looked.
   - The sources do not answer it: a writer found this.
   - Not research: a decision or a test that is the caller's.

   Put the gaps that matter most to the work first.

## 4. Sources

How many sources a topic needs is not known ahead; it shows, with their sizes, as the sources are found and saved. Saving costs almost nothing and writing costs much, so the scope is settled here, before the writers start.

Sources come in three ranks:

- Primary: the owner of the fact. Examples: official documentation, a standard, the text of a law, original research or data, the maker's manual, source code.
- Secondary: explains, compares or applies the primary ones. Examples: a review article, a book, a guide, an expert's article, an example project.
- Tertiary: what people met in use. Examples: a forum, a discussion, a question-and-answer site, an issue report.

1. For each topic, find the primary sources first. The local sources the caller named in step 1 come first. Choose from search results and tables of contents, not by reading pages in full. Save a source for a thing that must be known, not for the topic as a whole: a thing that has no source yet, or a thing to which the depth, or in `together` the caller, gives another source. Name the thing before you save.
2. Save every source with the script, into its topic's folder. Save a source that serves two topics into both folders. No agent writes into a source file.

   ```
   uv run <kazi folder>/scripts/save_source.py --url <URL> --dir <topic folder> --name <kind>-<publisher>-<subject>
   ```

   `<kind>` is `official`, `repo`, `forum`, `paper`, `article` or `other`. For a local file, such as a page of a local doc set, use `--file <path>` instead of `--url`. For a page saved by hand as HTML, use `--html <file> --source <its URL>`. Where a site serves a page as markdown, often at the same URL with `.md` added, save that URL.
3. After each save the script prints the title, the number of lines, and every section of the page with its number and its size. A section runs from one heading to the next. Check from these that the saved page is the page you wanted.
4. Never save a summary: the output of a tool that returns a model's retelling of a page is not a source. If the script cannot get a page, write the page under "Not saved", with its full URL and the reason. Do not disguise requests and do not use mirrors or caches of a blocked site.
5. Where a topic needs only a part of a page, keep that part: then a page is not left out whole for its size, and a writer does not retell what is off the topic. Cut a section only if its heading shows that it touches nothing of what the topic must know; when in doubt, keep it. When you cut one page for two topics, a section goes to the topic whose list of what must be known names it. The script cuts, so that no agent writes a source:

   ```
   uv run <kazi folder>/scripts/save_source.py --cut <the saved source> --keep <section numbers, such as 0,3-5,12>
   ```

   The whole page moves to `whole/<NN>-<topic>/`, and the topic's folder keeps the sections you named, under the same file name. Write under "Left out" which source was cut, to which sections, and why.
6. Run `uv run <kazi folder>/scripts/check_dig.py <folder of index.md> --no-reference`. It prints the size of each topic's folder. Write under "Sources" in `index.md`, for each topic, each thing that must be known with the sources saved for it and their ranks, or "none". Work it out from the titles and headings of what was saved.

   ```markdown
   - 02: 4 sources, 120 KB.
     - <thing> (decision): <source>, primary; <source>, tertiary.
     - <thing>: none.
   ```

   Look for a source for each thing that has none.

- **Decision:** for each topic, whether these sources are enough or the next rank is looked at too. In `semi` and `auto`, decide by the depth. Show: the topic's list with its number of sources and their size, the sources of the next rank that you saw in the lists, and what each would add. Show also each source you would cut: the sections that stay, the sections that go, and their sizes.

7. Save what was decided the same way, look at the sizes again, and ask the same decision for the next rank.
8. Balance. For a topic over 300 KB, propose to split it into its subtopics, each a topic of its own, because a writer reads a whole folder in one context. For a topic with few sources, propose: more sources, joining it with another topic, or leaving it as it is.

- **Decision:** the scope. Show: each topic's number of sources and size, the total size and the budget if there is one, what stands under "Not saved", the splits and joins you propose, and the writers' model (the default is the one in the agent file). If the total passes the budget, first cut sources down to the sections their topics need (point 5). Then propose which sources the dig can do without, each with its reason: for example low trust, or it says what another source says. If the total still passes the budget and the next source to take out is the only source of something that must be known: in `together` and `semi`, stop and show the two choices, by how many KB the budget must grow, or which things that must be known go without an answer; in `auto`, keep to the budget and take it out.

9. Move each source taken out into `unused/`, and write its name and the reason under "Left out". A source that was cut is taken out the same way; its whole page stays in `whole/`. Write under "Sources" in `index.md`: the depth if one was set, the budget or that there is none, and each topic's list of point 6 as it now stands, with the number and the size of its sources.
10. Before the writers start, write under "Not found" each thing that must be known and has no source, with its cause and the next step.

## 5. Write

Start one `kazi:reference-writer` agent for each topic, all at once, with the model that was decided. Give each exactly this brief, and nothing from this conversation:

```
Topic: <the topic's title in index.md>
Sources: <absolute path of the topic's source folder>
Reference: <absolute path of the reference file>
```

If a writer reports a problem, in `together` and `semi` stop and tell the caller: which source and what problem. Agree with the caller how to get the source. When the source is saved and checked, tell the same writer to go on. In `auto`, write the problem under "Not saved" and go on.

When a writer has finished, send it this message, with what `index.md` says must be known for its topic and the ways and tools under "Alternatives":

```
The reference is finished; do not change it. Answer these two and write nothing else.
1. This is what the topic had to answer. Name each item that the reference does not answer, and say for each whether your sources answer it.
<what must be known, from index.md>
2. These are the ways and tools the dig has seen. Name each other tool, product or method that your sources name and this list lacks, with the file name of the source. Do not name the options or settings of one tool.
<the ways and tools under "Alternatives" in index.md>
```

If its sources answer an item and the reference does not, send it this message and wait until it has finished:

```
Add to the reference what your sources say on these items, and take what you add out of "Left out". Change nothing else in the reference.
<the items>
```

Add the other items of its first answer to "Not found", each with its cause and the next step. Do not add an item that stands there already. If another topic's sources hold an item, it is not a gap: say under the topic which reference holds it. Before you write that a reference holds an item, search that reference for it. Write its second answer under "Named in the sources".

## 6. Complete the index

Do not read the references in full. List each reference's headings with a search, and read its "Left out" section.

- Under each topic, write in one or two lines what its reference holds.
- Write under "Proposed" what the "Left out" sections and "Named in the sources" hold that is worth researching.

## 7. Check and close

1. Run `uv run <kazi folder>/scripts/check_dig.py <folder of index.md>`. Tell the caller each failure and how you propose to fix it.
2. An audit is a test of one reference: a `kazi:reference-auditor` agent checks the reference against its sources. Its brief is exactly this:

   ```
   Sources: <absolute path of the topic's source folder>
   Reference: <absolute path of the reference file>
   ```

   - **Decision:** whether to test a reference, and which. Propose the reference the work's decisions rest on most. In `semi` and `auto`, run an audit only if the caller asked for one at the start.

   Write the audit's result in `index.md` under its topic: the date, the totals, and each statement the audit found wrong, with its place in the reference and what the source says. Do not change the reference.
3. Report: the path of `index.md`, the number of sources, the size of the references, the audit's totals and its worst findings if there was an audit, and what stands under "Not found" and "Proposed". In `semi` and `auto`, also the decisions you made yourself. For each of the caller's questions from step 1, say which reference answers it, or that it stands under "Not found". Do not answer a question from what you saw in lists and search results: you have not read the sources. If the caller wants an answer, ask the writer of that topic, which has read them, with this message, and give the answer as the writer's:

   ```
   The reference is finished; do not change it. Answer this question only from your sources, with the file name of the source after each statement. If your sources do not answer it, say so.
   <the caller's question>
   ```

   A fault of this skill or of its scripts is not a find for `index.md`: tell the caller in the report.
4. If more research is approved, it is a new topic with its own folder and its own reference, also when it adds to a topic that exists: add it to `index.md` and do steps 4 to 7 for it. Do not rewrite a reference.

## Going on with a closed dig

A later session can close gaps of a dig without doing the dig again. It works in the dig's own folders and makes no new dig.

1. Read the dig's `index.md` and no other file of it. Ask the caller which entries under "Not found" or "Proposed" to work on, the way of running, and the depth and the budget as in point 4 of step 1. Write under "Work" the date and what this session sets out to close.
2. Use what is on disk first. This lists the sections of a page in `whole/` or of a source in `unused/` without reading it:

   ```
   uv run <kazi folder>/scripts/save_source.py --sections <the saved source>
   ```

   This writes a part of a page in `whole/` into a new topic's folder; the page stays where it is:

   ```
   uv run <kazi folder>/scripts/save_source.py --cut <the page in whole/> --keep <section numbers> --dir <the new topic's folder>
   ```

   A source in `unused/` comes back by moving it into the new topic's folder; change its line under "Left out".
3. Search only for what is not on disk.
4. What you research is a new topic, as point 4 of step 7 says: add it to `index.md` and do steps 4 to 7 for it.
5. When its reference is written, take the gap out of "Not found", or rewrite it to what is still open. Do the same for each entry of an earlier session that the new reference answers; search the reference for the fact first.
