# The codes of the Metodo, explained

## Before you start

A code like **G.25** is the number of a rule, like the number of an article in a regulation. It is there to cite it quickly. You do not have to learn it by heart: when you meet one, come here and read its story. There is no need to read the whole page.

Many rules were born from a real mistake, and then you find what had gone wrong. Others are precautions, and we say so.

The most important rules have a complete explanation. The others take a few lines: what the rule asks, where it comes from, what you risk without it.

If you use the Metodo in a project of yours, your own list of work will also have codes like G.1 or M.2: those you choose yourself, and they are about your project. Here there are only those of the Metodo.

The words we will use:

- **Commit**: a snapshot of the work at a certain moment. It has a date and a description, and you can always go back to that snapshot.
- **Test**: a small program that checks whether something works. If it works it is **green**, if it does not work it is **red**.
- **All the tests** (the *suite*): all the checks of the project together, run one after the other.
- **Session**: a working conversation with an AI. You can have more than one open, and each does not know what the others are doing.
- **Pilot**: the person who decides. It is you.
- **Direction** (*Regia* in Italian): the session that acts as site foreman. It gives out the work to the other sessions and checks that it is done well.
- **Branch**: a separate line of work. You work there without touching the main version, and when the work is ready you join it.
- **Full round**: the longest proof. The project is built from scratch in a clean folder and all the tests are run.
- **List of the work**: the file that contains every piece of work with its state. The **Plan** is the page that shows it in a readable way.
- **Live site**, or *production*: the one customers use, not the test copy.

## What the letter means

- **A**: the quality areas of the project.
- **G**: the guards, that is, the automatic checks.
- **IA**: work with other AIs (*IA* is Italian for AI).
- **K**: the heart of the project.
- **M**: measurements and consumption.
- **N**: the working rules.
- **P**: the Plan, the page that shows the state of the work.
- **R**: the revision before publication.
- **U**: the rules of the providers.

## Index

- A.1 — Basic rules for being found
- A.2 — Basic rules for interfaces
- A.4 — No new errors, no new slowdowns
- A.5 — One page about privacy
- A.11 — Who sees what, for every role
- A.12 — Test with a lot of data
- A.14 — A blind check stops
- A.15 — Numbers compared with the real data
- G.1 — Whoever changes the list says who they are
- G.3 — Dangerous commands are forbidden
- G.4 — Few permissions, chosen
- G.6 — Copies are made again before the commit
- G.7 — Numbers that age are not written in documents
- G.14 — Names that Windows does not accept
- G.15 — Do not get worse
- G.18 — No branch change in the shared folder
- G.20 — Messages go to the Direction on duty
- G.21 — "Verified" only if the test has been run
- G.22 — Easy answers
- G.23 — A new rule reaches every project
- G.25 — One folder per session
- G.26 — A light round if only documents change
- G.27 — Red because of the computer
- G.30 — In chat every code has its name
- G.34 — "Proven" only with a green suite
- G.38 — The quick round first
- G.43 — AI-Slop prevention: code is not copied
- G.46 — What to do when it is urgent
- G.47 — Only the red e2e tests are run again
- G.48 — A grade counts if its date is recent
- G.49 — The plan to improve does not cite dead work
- G.50 — The weakest part first
- G.51 — Always measure with the same ruler
- G.52 — Measures that stand still are shown
- G.53 — One big round at a time
- G.54 — Only proven code is published
- IA.1 — A single model of instructions
- IA.2 — The other AI delivers on a branch
- IA.3 — Outside the given files, it goes back
- IA.4 — Only open work on the table
- K.1 — The heart of the project is declared
- K.2 — One element, one file
- K.3 — One shared piece for every kind of thing
- M.1 — How much the rules weigh
- M.5 — What every piece of work cost
- M.6 — Every saving tip has a number
- M.7 — What is not needed is switched off
- M.9 — Small work is done together
- M.10 — The Plan is updated in groups
- M.12 — Ready-made instructions for the sessions
- M.17 — You correct the line, not the whole answer
- M.19 — The basket of small touches
- N.5 — Short conversations
- N.6 — A session only for questions
- N.7 — Whoever receives answers "LETTO"
- N.9 — Who coordinates several projects
- N.10 — A code never travels alone
- N.14 — Your preferences in one place
- N.15 — One command to begin
- N.16 — The panel
- N.19 — Applying the Metodo to a project
- N.20 — One group, one session
- N.22 — Only the open work is read
- N.25 — Gentle or severe
- N.28 — No command stays silent
- N.29 — "Passed to the project"
- N.36 — Real screens in the tests
- N.37 — Every icon has a name
- N.38 — Existing tests change only with an ok
- N.39 — Deleting a person's data
- N.40 — Special characters do not stop a check
- N.41 — The AI's answers are kept, they do not train other AIs
- N.43 — Before switching on, ask how it can be attacked
- N.44 — The way back has already been tried
- N.45 — You spend for the product, not for the bureaucracy
- P.10 — False proofs are blocked
- P.12 — The overview
- P.16 — `/myaoki`
- R.7 — An external AI asks before deleting
- U.3 — The rules of whoever provides the AI

---

## A.1 — Basic rules for being found

Every public page has a title, a description, a single main heading and the information search engines need, and an automatic check reports the pages where something is missing. It was born from looking at two real sites: one had no description at all, the other had two. Without it, the site exists but people who search on Google do not find it, or read a wrong description.

---

## A.2 — Basic rules for interfaces

Before building a screen its drawing is approved, and then you check automatically that it is easy to read, that it can be used with the keyboard alone and that every field has a name. It is a precaution: whoever builds a page knows it too well to notice where others get lost. Without it, you discover when the work is finished that the page is not liked, or that someone cannot use it.

---

## A.4 — No new errors, no new slowdowns

At every change a machine checks the mistakes in the code, the speed and the known security defects in the pieces taken from others. It only asks you not to add new ones: cleaning up everything old in one go would stop the work. Without it, a defect that is public and already known to everyone can stay in your program for months.

---

## A.5 — One page about privacy

Every project that keeps people's data has a page that says which data, where it is, for how long, who sees it and how it is deleted. One page is enough: it is a precaution, not paperwork. Without it, on the day a customer asks "what do you know about me?" nobody can answer.

---

## A.11 — Who sees what, for every role

**In one sentence.** For every kind of user you really try what they can see and what they cannot.

**Imagine** a hotel where every guest has the key to their own room. Everyone checks that their own door opens. Nobody tries their key in the other doors, until one day a guest walks into the wrong room.

**What had happened.** In one project sixteen addresses with people's data could all be opened by a role that was not supposed to see them. It was noticed by someone who read the program line by line: the automatic checks of that time did not see it.

**What you do.**
1. A table, taken from the program and not written by hand, lists all the addresses and says which role can open them.
2. For every role a test tries the addresses with personal data. Whoever may see them must succeed, whoever may not must be turned away.
3. If someone adds a new address and does not put it in the table, the test turns red.

**What you risk without it.** Your customers' data is open to people who should not see it, and you get no signal. Hiding a button is not closing a door.

---

## A.12 — Test with a lot of data

**In one sentence.** A page that works with ten rows must also be tried with a hundred thousand.

**Imagine** a bridge tested by one person on foot. It holds perfectly. On opening day two hundred trucks drive over it.

**What had happened.** A page with a ranking always worked during the tests. On the live site, with two hundred thousand rows, it used so much memory that it stopped with an error. The first fix solved the memory, but after three minutes the page had still not answered. Without a test with a lot of data it would have been published as "solved".

**What you do.**
1. The project writes the list of the pages that grow over time: rankings, histories, customer lists, searches.
2. For each one a test creates at least a hundred thousand fake rows.
3. The test measures two things: how long it takes and how much memory it uses. The limits are written in the project.
4. Over the limit, the test is red.

**What you risk without it.** The program breaks exactly when it starts to succeed, because that is when the data grows.

---

## A.14 — A blind check stops

**In one sentence.** If a check cannot look, it must say "I saw nothing", never "everything is fine".

**Imagine** a night guard with a dead torch. He does his round in the dark and writes "all quiet" in the log. He did not lie: he saw nothing strange, because he saw nothing.

**What had happened.** One project had a check that was supposed to examine every commit. On Windows, because of a technical detail, it could not read the changes. It found zero problems and answered green. From the outside it looked like a protection, and it was checking nothing.

**What you do.**
1. Before answering green, every check makes sure it has really read what it had to read.
2. If the reading fails it stops, turns red and says what it could not read.
3. For every check there is a test that breaks the reading on purpose and demands red.

**What you risk without it.** A fake safety, which is worse than none: people who know they have no checks are careful, people who believe they have them are not.

---

## A.15 — Numbers compared with the real data

**In one sentence.** Before trusting a page full of figures, check that the data they come from really exists.

**Imagine** a car dashboard with the fuel gauge stuck at zero. You may think the tank is empty. Or the wire was never connected.

**What had happened.** One dashboard had a table that was always empty. On the live site a piece of information it needed was never written. The page gave no errors: it showed an empty space, and an empty space is easily mistaken for "nothing has happened yet".

**What you do.**
1. For every page with figures you write which information in the database they come from.
2. A command goes and sees, on the live site, how many rows have that information. It only reads, it counts, and it does not look at people's data.
3. If a piece of information is always empty, it is red. Or there is a written explanation.

**What you risk without it.** You make decisions on numbers that nobody is collecting.

---

## G.1 — Whoever changes the list says who they are

Every commit that touches the list of the work carries the name of whoever makes it, and a work session can change only its own row. It is a precaution: the list is the only place where you read how far everything has got, so not just anyone can write anywhere in it. Without it, one session can declare another session's work finished.

---

## G.3 — Dangerous commands are forbidden

**In one sentence.** Some commands delete work or switch off the checks: the AI is never allowed to use them.

**Imagine** leaving your house to a good, fast helper. You hand over the keys, but you lock the gas meter. Not because you do not trust them: because a mistake there cannot be repaired.

**What had happened.** No accident is on record: it is a precaution. The reason is simple. An AI that meets an obstacle looks for a way around it, and those commands are the shortest way.

**What you do.** The forbidden commands are of three kinds:
1. the one that commits while skipping the checks (`--no-verify`);
2. the one that publishes by erasing the history already published (`push --force`);
3. the one that throws away all the work not committed yet (`reset --hard`).

The ban is in the settings of the AI, not just in a document: the command does not start, even if it is hidden in the middle of another one. If it is really needed, a person runs it.

**What you risk without it.** Hours of work gone in a second. Or, worse, a red check skipped in silence and discovered a long time later.

---

## G.4 — Few permissions, chosen

An AI asks for permission before using certain commands, and the list of those already granted stays short and is cleaned up every month. The first time it was counted there were 101, piled up over time; 17 were left. Without it, after a few months the AI can do almost everything and you do not remember having allowed it.

---

## G.6 — Copies are made again before the commit

Some documents are produced by a program from other documents, like the manual, and the commit stops if the copy no longer matches the original. It is a precaution: changing the original and forgetting the copy is very easy. Without it, two people read two different versions and both are right.

---

## G.7 — Numbers that age are not written in documents

Sentences like "version 3", "12 green tests" or "work finished" are written only in the list of the work, and the commit stops if they appear in the rules or in the AI's notes. At the first count there were already 47 of them, spread over 13 files. Without it, the AI reads a month-old note and tells it as if it were true today.

---

## G.14 — Names that Windows does not accept

A check looks for files and folders with names that Windows keeps for itself, such as `con`, `aux` or `nul`, before the work is published. It really happened: a test folder called "con" made all the checks fail on Windows. Without it, the project works on Mac and Linux, and on Windows it cannot even be copied.

---

## G.15 — Do not get worse

**In one sentence.** Old code may have defects, but no new work can add more.

**Imagine** an attic full of boxes. Emptying it all today is impossible, and if you force yourself to, you never even start. But you can give yourself an easy rule: from today not one more box goes in. From that moment the attic can only improve.

**What had happened.** The rule was born as a precaution. Then something made it stricter: the program that measures how complicated the code is was missing from the computer. The check wrote "not measured" and let everything through, and so three parts that were too complicated got in. Now, if the program is missing, the commit stops and says how to install it.

**What you do.**
1. At every commit you count some things that make a program fragile: errors hidden instead of reported, parts that are too complicated, colours written by hand, pieces never used, copies.
2. You compare the count with that of the main version.
3. Equal or lower, it passes. Higher, it stops.
4. The project can also set a ceiling that must never be passed.

**What you risk without it.** Nobody decides to make a bad program. You get there a little at a time, with a hundred pieces of work that "only make it worse by one".

---

## G.18 — No branch change in the shared folder

The folder that everyone uses always stays on the main version, and whoever has to work on a branch makes a separate copy. It happened that one session moved the folder to its own branch while another was about to commit: the work of the second would have ended up in the wrong place. Without it, the floor moves under your feet while you work (see also G.25).

---

## G.20 — Messages go to the Direction on duty

When a new Direction takes over from the old one it tells the other sessions at once, and messages go to it. It happened that a note reached the old Direction: it answered "read" and then closed, and nobody did the work. Without it, whoever writes is convinced they gave notice and whoever had to know knows nothing.

---

## G.21 — "Verified" only if the test has been run

Work with a test gets a warning if it becomes "verified" without a report in which that test appears. It happened that some work was already "verified" and its test had never started, because a program was missing on the machine that runs the checks. Without it, a test that nobody runs looks just like a green test.

---

## G.22 — Easy answers

The AI answers briefly: the name of the work, one line of explanation, a simple comparison and a single question; the details come if you ask for them. The author of the Metodo wanted it. Without it, the important questions get lost in the text and everything stands still.

---

## G.23 — A new rule reaches every project

When the Metodo adds a rule, every project that does not follow it yet finds it written in its Plan as something to do. It is a precaution: a rule written in one place and not applied elsewhere is only a good intention. Without it, you believe all your projects are protected in the same way, and it is not true.

---

## G.25 — One folder per session

**In one sentence.** Every AI works on its own copy of the project, never in the same folder as another one.

**Imagine** two cooks preparing two different dishes on the same chopping board. Sooner or later the fish of one ends up in the dessert of the other. Not because they are bad cooks: because there is only one board.

**What had happened.** Two sessions were working in the same folder. One had prepared its files and was about to commit them. The other committed first, and its snapshot also took in the files of the first. On the same day something worse happened: eleven commits of one project ended up in the line of work of another. Neither of the two had done its own job wrong. The problem was the place.

**What you do.**
1. When you open a work session, you give it a separate copy of the folder. Git, the program that keeps the commits, creates it with one command and calls it a *worktree*.
2. The session works and commits only in there.
3. When it has finished and the tests are green, the Direction joins its work to the shared one.
4. Only the Direction stays in the shared folder. When it commits, it writes the names of the files one by one, so it does not pick up someone else's by mistake.

An automatic check looks at every commit in the shared folder, and stops it if someone has changed the line of work there.

**What you risk without it.** You put online work left half-done by another session, without knowing it. And when something breaks you can no longer tell who changed what, because two pieces of work are mixed in the same snapshot.

**If you work with a single session** this trouble cannot happen to you. The rule starts to help on the day you open a second one.

---

## G.26 — A light round if only documents change

If only documents have changed in a piece of work a short round is enough; if even one other file has changed you do the full one. A program that looks at the list of files decides, never the AI, and when in doubt it chooses the full round. Without it, you wait an hour for having corrected a comma, and the next time you feel like skipping the round even when it is needed.

---

## G.27 — Red because of the computer

If a round stops because Windows has blocked a program, the report says "red because of the environment, not the code" and explains where to look. The Metodo only warns: it never changes the security of your computer by itself. Without it, you spend hours looking in the code for a defect that is not there.

---

## G.30 — In chat every code has its name

The first time the AI mentions a code in an answer it must write its title next to it, and if it forgets a check makes it rewrite the text. It was born because a written rule (N.10) was not enough: codes kept appearing on their own. Without it, the answers are understood only by whoever wrote them.

---

## G.34 — "Proven" only with a green suite

**In one sentence.** It is not enough that the thing you changed works: everything else must still work too.

**Imagine** a plumber who repairs the kitchen tap. He opens it, the water runs, "done". But to repair it he closed a valve, and now the bathroom has no water. He did not lie: he only checked the kitchen.

**What had happened.** An AI had finished a piece of work and had declared it "proven", because the tests of that work were green. In another part of the project, though, three tests were red. Nobody had run them, so nobody knew. The word "proven" was written, and it was not true.

**What you do.**
1. While you work you run only the tests close to the thing you are changing: they are fast.
2. When you think you have finished, you run all the tests of the project.
3. The program writes a report by itself: how many green, how many red, on which snapshot of the work.
4. The name of that report goes next to "proven".

The automatic check opens the report and reads it. If it is not there, if it contains a red, or if it belongs to a snapshot older than your work, the word "proven" cannot be committed.

**What you risk without it.** You fix one thing and break another without noticing. You will find out anyway, but later, and usually a customer will tell you.

**Mind the difference.** "Proven" is said by the machine, "verified" is said by a person after looking with their own eyes. Tests only check what someone thought of checking; you see the rest.

---

## G.38 — The quick round first

Before saying "proven" you run on your own computer the tests that use the program like a person, and the full round is done only once, at the end. In one project four full rounds of an hour each had been done for 28 red tests, which the quick round would have found at once. Without it, every mistake costs an hour of waiting.

---

## G.43 — AI-Slop prevention: code is not copied

**In one sentence.** If a piece of program already exists, you use that one; you do not write another the same.

*AI slop* is the poor stuff that AIs produce in quantity. Here it means one precise thing: the same piece of program written many times.

**Imagine** having the plumber's number written on five slips of paper around the house. The plumber changes number. You correct the slip on the fridge and feel fine. The other four are still wrong, and one day, with the house flooded, you will pick up one of those.

**What had happened.** An AI had rewritten a piece of program that the project already had. That project had a check against copies, which stopped it. The check was useful, and from there it became a rule for all projects.

With AIs this happens often, for a simple reason. Rewriting costs a person effort, so first they look for what is already there. Rewriting costs an AI nothing, and if nobody tells it that the piece exists it makes it again.

**What you do.**
1. Before giving work to an AI, you write in the instructions which pieces already exist and must be reused.
2. The AI searches the project before writing something new.
3. At every commit a check compares the new code with what was there. It recognises a copy even if the names have been changed.
4. Where the project has decided to be strict, the copy stops the commit. Elsewhere there is a warning.
5. Sometimes a copy makes sense. Then the pilot allows it, and the reason stays written.

**What you risk without it.** The same defect lives in five places. You fix it in one, you say "solved", and it comes back from the other four. Meanwhile the project grows without doing anything more, and every change gets slower.

---

## G.46 — What to do when it is urgent

For an urgent, small fix, held up only by unstable tests that have nothing to do with it, the allowed ways are written in advance, with who decides and which proofs are needed anyway. It happened that a seven-line fix stood still for a whole day because of three red rounds that did not concern it. Without a written way, in the rush someone invents one, and usually it is switching off the checks.

---

## G.47 — Only the red e2e tests are run again

**In one sentence.** If in a long round only one capricious test fails, you try that one again ten times, not everything from the start.

*e2e* is short for "end to end". These are the tests that use the program as a person would: they open the page, click, type, wait for the answer. They are the closest to reality and also the most delicate: if the computer is slow at that moment, they can fail even when the program is fine.

**Imagine** a one-hour medical exam with a thousand measurements. Only one, the blood pressure, comes out strange. The doctor does not repeat the whole exam. But they do not say "it must have been nerves" either: they measure the pressure again several times, and if it goes back to normal they still write in the file that it was high that time.

**What had happened.** A full round took about an hour. At minute 49 a single test out of 1,104 turned red, and it was one of these. There were two ways out, both bad: throw away an hour and start again, or pretend nothing had happened.

**What you do.**
1. You look at what failed. If there is also a test of another kind among the reds, this rule does not apply: the round is red and you look for the defect.
2. If only e2e tests are red, you run just those again ten times, without changing anything: same work, same folder, same data.
3. Ten greens out of ten: the round counts as green. But the test is marked as unstable, and the task of finding out why stays open.
4. Even one red out of ten: the round is red, and you look for the defect.

**What you risk without it.** Either you lose hours repeating everything because of one test, or you get used to saying "it must be the computer". The second is worse: the day the defect is real, you will say the same sentence.

---

## G.48 — A grade counts if its date is recent

The grades given to the project carry the date on which they were measured, and the Plan warns when they are more than thirty days old. There was already a similar warning, but any date written nearby silenced it, even that of a decision. Without it, you boast about an 8 from three months ago while today it would be a 6.

---

## G.49 — The plan to improve does not cite dead work

The table that says how to raise the grades can point only to work that exists and is still valid; if a rejected or outdated one gets in, the commit stops. The first check immediately found a rejected one that was still there. Without it, you believe you have a plan and instead you are waiting for work that nobody will ever do.

---

## G.50 — The weakest part first

The Plan warns if no work is scheduled for the part of the project with the lowest grade. It is a precaution against a human habit: we like working on what already goes well. Without it, the strong part becomes very strong and the weak one stays as it was.

---

## G.51 — Always measure with the same ruler

The numbers about the quality of the code come from a single program, `misura_aree.py`, and the Plan warns if they were taken in another way. It is a precaution: two ways of counting give two different results even if the code is identical. Without it, you seem to have improved and you have only changed ruler.

---

## G.52 — Measures that stand still are shown

The Plan lists the defects that in thirty days have gone down by less than 5 per cent. In the project where it was born they were almost motionless: in a month one had gone from 76 to 75, the other two had not moved. It is only a warning, but without it you keep saying "we are working on it" for a year.

---

## G.53 — One big round at a time

Only one full round at a time runs on a computer: whoever arrives later waits for their turn and sees who is using it. It is a precaution: two rounds together slow each other down, and some tests fail only because the computer is tired. Without it, you get false reds and waste time looking for defects that do not exist.

---

## G.54 — Only proven code is published

**In one sentence.** Before the work leaves your computer, the machine checks that everything that is leaving has been proven.

**Imagine** a van leaving for the market. The driver checks his own crates and they are perfect. But in the van there are also a colleague's crates, which were not ready yet, and they leave together.

**What had happened.** When you publish, all the commits made up to that moment leave, not just your own. One Direction published its commits, and with them went out two commits of another Direction that had not run all the tests yet.

**What you do.**
1. At the moment of publishing, a check looks at all the commits that are leaving, whoever made them.
2. If one touches the programs of the Metodo, a green report of all the tests that includes it is needed.
3. The pilot's yes is needed too.
4. If only documents are leaving, you go through without waiting.

**One thing to know.** The pilot's yes is a declaration: the machine asks for it, but cannot know whether it is true. That part is left to the honesty of whoever writes it.

**What you risk without it.** You publish someone else's half-done work, convinced that you published only your own.

---

## IA.1 — A single model of instructions

When you give work to another AI you always use the same form: what it must achieve, which files it may touch, which it may not, how to deliver and how to prove it. A check reads it and rejects it if a part is missing or was left empty. Without it, you forget a different thing every time, and the AI fills the gaps by guessing.

---

## IA.2 — The other AI delivers on a branch

The work of an external AI arrives on a separate branch, with a delivery note that is always the same, never directly in the main version. It is a precaution: it is work that nobody has checked yet. Without it, to remove a mistake you first have to work out which changes were its own.

---

## IA.3 — Outside the given files, it goes back

If the external AI has changed even one file that was not in its list, a check rejects the delivery. It is a precaution: the changes nobody asked for are also the ones nobody goes and looks at. Without it, you notice weeks later that something nobody had ever talked about has changed.

---

## IA.4 — Only open work on the table

The folder through which the AIs pass work to each other contains only what is in progress; finished work goes to the archive, with an index. When it was cleaned up the first time there were 38 files, half of them with names written each in its own way. Without it, an AI picks up old instructions and redoes work that is already done.

---

## K.1 — The heart of the project is declared

**In one sentence.** Every project writes down which are its fundamental parts, and whoever touches them must say why.

**Imagine** a house. Moving a piece of furniture needs no permission. Knocking down a wall does, because some walls hold up the roof. The problem is that from the outside a load-bearing wall and any other wall look the same.

**What had happened.** No accident is on record: it is a precaution. An AI sees the file it has to change, it does not always see everything that rests on it.

**What you do.**
1. The project has a file, `KERNEL.md`, that lists the load-bearing parts: how the data is made, how a user is recognised, the rules that all the other parts take for granted.
2. Whoever changes one of those parts writes in the commit a line that starts with "Kernel:" and gives the reason.
3. Together with the change they bring a test.
4. If either of the two is missing, the commit stops.

A *kernel* is the hard part at the centre of a fruit.

**What you risk without it.** A one-line change that looks small breaks ten distant functions. And nobody connects the two things.

---

## K.2 — One element, one file

An element seen on several screens, like the header or the box for writing, lives in a single file, and a check reports whoever makes it again elsewhere. It is a precaution, the same idea as G.43 applied to what you see. Without it, the same button has three different shapes on three pages.

---

## K.3 — One shared piece for every kind of thing

The project declares which is its window, its menu, its table, and whoever creates a new one from scratch instead of using that one is stopped. It is a precaution: K.2 protects a single element, this one protects a whole family. Without it, after a year you have eight different windows, and to change their style you have to find them all.

---

## M.1 — How much the rules weigh

A program measures how much text the AI has to read before it even starts to work. The first measurement found almost 38,000 characters read every time, and after tidying up they went down below 5,000. Without measuring, the rules grow, every answer costs more, and the important rules drown among the others.

---

## M.5 — What every piece of work cost

Next to every piece of work the Plan shows how much AI was spent on it, and the total of every phase. It was born when a credit of 100 dollars dropped to 15, and about 50 had gone in organising conversations that were too long. Without it, you discover the expense at the end of the month and do not know what caused it.

---

## M.6 — Every saving tip has a number

When the AI advises you on how to spend less, it must write the measurement it starts from, for example "you are at 74% of today's limit". It is a precaution: "let us use less of it" sounds like advice but says nothing. Without a number you do not know whether the problem is serious, nor whether it got better afterwards.

---

## M.7 — What is not needed is switched off

An AI can be connected to other tools, such as the browser or the documents, and in the sessions that do not use them those connections are switched off. Measuring it showed that they were almost a quarter of everything the AI read at the start. Without it, at every answer you pay for tools you will not use.

---

## M.9 — Small work is done together

Two or three small, close pieces of work are prepared together and proven only once, but each keeps its own test and its own row in the list. It was born from looking at consumption: the full round costs the same for one line and for a hundred. Without it, you spend the day waiting for rounds instead of working.

---

## M.10 — The Plan is updated in groups

The list of the work is committed at every change, while the page of the Plan is made again once per group, usually at the end of the day or before the pilot looks. It was born from looking at consumption: making it again at every row cost without helping anyone. Without it, you spend more time telling the work than doing it.

---

## M.12 — Ready-made instructions for the sessions

The Direction gives out work with a form in which the fixed rules are already written, and adds only what to achieve and on which files. It was born from looking at consumption: rewriting the same instructions every time is slow, and sooner or later one is skipped. Without it, two sessions receive different rules and work in different ways.

---

## M.17 — You correct the line, not the whole answer

If the check of G.30 stops the AI often, it asks it to rewrite only the wrong line and not the whole answer. In a single session it had happened four times, and each time everything had been rewritten. Without it, forgetting three words costs as much as a whole answer.

---

## M.19 — The basket of small touches

Small touches that are not urgent are collected, and leave together when there are ten or twenty, or when a big piece of work leaves anyway. The author asked for it, with these words: "otherwise for every small change we lose whole days". Without it, one colour to change sets the whole machine of the rounds in motion.

---

## N.5 — Short conversations

**In one sentence.** When a conversation with the AI is half full, you close it and open a new one.

**Imagine** a desk. At the beginning there is space and you find everything. After ten hours it is covered with papers: every time you look for something you have to move them, and the important one is at the bottom.

The AI has a desk too. It is called the *context*, and it is everything that has been said and read in the conversation. At every answer the AI goes through all of it again.

**What had happened.** In one week 18 working conversations were measured. Five had gone past half of the space, and one had reached 84%. The more the space fills up, the more every answer costs, and the more easily something said at the beginning gets lost.

**What you do.**
1. One conversation, one task. Two at most, if they are close.
2. Past about half of the space, the session writes in the files of the project how far it has got, and closes.
3. The new one starts from those files, not from a copy of the old conversation.
4. Quick questions go in a separate conversation.

**What you risk without it.** You pay more for worse answers. And if the conversation breaks off, you lose what had not been written anywhere.

---

## N.6 — A session only for questions

If you have doubts or curiosity you open a separate session, which can read but not change anything and uses a cheap AI model. It is a precaution: a passing question fills the memory of the session that is working. Without it, the work slows down and the AI starts mixing your curiosity with its task.

---

## N.7 — Whoever receives answers "LETTO"

When a session writes to another, the one that receives answers at once "LETTO", Italian for "read", and briefly repeats what it understood. On the day it was measured, out of 22 messages only one had had this confirmation and six had had no answer at all. Without it, you cannot tell an ignored message from a misunderstood one.

---

## N.9 — Who coordinates several projects

If you have several projects, each has its own Direction, and above them there can be a Supervisor that looks at the whole and passes the requests to the right one. The Supervisor does not write in the lists and does not start work: otherwise there would be two bosses for the same building site. Without it, requests that concern two projects belong to nobody; if you have only one, you do not need it.

---

## N.10 — A code never travels alone

In every message and in every instruction a piece of work is cited with the code and a short title, for example "G.25 — One folder per session". It is a precaution: the code avoids confusion, the title lets you understand. Without it, after a week not even whoever wrote the code remembers what it meant.

---

## N.14 — Your preferences in one place

The name of the pilot, the language, the way of answering and the spending limit are in a file that every AI rereads at the start. You can change almost everything, but you cannot switch off the protections on publishing, secrets and personal data. Without it, you repeat the same requests in every new conversation.

---

## N.15 — One command to begin

A single command, `myaoki.py`, looks at the folder of the project and tells you whether the Metodo is missing, present or left behind. First it only looks: it writes only after your yes. Without it, installing and updating would be two lists of steps to follow by hand, and sooner or later one is skipped.

---

## N.16 — The panel

Preferences can also be changed from a page in the browser, with buttons, without writing commands. The page lives only on your computer and cannot be reached from the internet. The author asked for it to make life simpler: without it, the Metodo would be only for people who are at ease with the command line.

---

## N.19 — Applying the Metodo to a project

With a single request the Metodo checks a project rule by rule and gives you a report card: respected, not respected, does not concern this project. Every rule must have a way of being checked, by a program or by a person who signs with the date. Without it, "we use the Metodo" would be just a sentence.

---

## N.20 — One group, one session

Several small pieces of work on the same part of the project are given to a single session, with one sheet of instructions and one delivery. Measuring it showed that every piece of work, even a tiny one, took five or six messages back and forth. Without it, more time goes into passing the work around than into doing it (see also M.9).

---

## N.22 — Only the open work is read

The Direction reads the rows still to be closed, not those already verified, which are kept all the same. The list had become three quarters of everything the Direction had to read to get started. Without it, the further the project goes, the more every new day costs.

---

## N.25 — Gentle or severe

In the preferences you choose how the AI talks to you: normal, or severe, that is, direct and ready to tell you that you are wrong. Even when severe it must bring the measurement behind what it says, and it never insults. The author of the Metodo wanted it: an AI that always agrees with you is pleasant and does not help you.

---

## N.28 — No command stays silent

A command that lasts more than a couple of seconds says what it is doing, how far it has got and for how long. When it was measured, some lasted minutes without writing anything. Without it, you do not know whether it is working or stuck, and you end up closing it just as it is about to finish.

---

## N.29 — "Passed to the project"

Work of the Metodo that has to be done inside a project closes with this name, in the list *passato al progetto*, and continues in the list of that project. Before, "not approved" was used, which looked like a rejection. Without it, a good idea seemed refused only because it had moved house.

---

## N.36 — Real screens in the tests

**In one sentence.** Pages are tried on the screen people really have, not on the screen of whoever builds them.

**Imagine** a tailor who tries all the clothes on the same tall, thin dummy. On that one they fall perfectly.

**What had happened.** In a mail program, the box where you write the message had disappeared: it had zero visible lines. The tests were all green, because they used a large window. But on an ordinary laptop Windows enlarges the characters, and the space left to the page is much smaller than the one written on the box. A 1920×1080 screen enlarged to 150% leaves the site more or less 1280×600.

**What you do.**
1. The tests also open the page in the narrowest window that an ordinary computer can have.
2. They do not only look at whether an element exists, but at how much space it has left.
3. If there is not enough space to use it, the test is red.

**What you risk without it.** Laptop users cannot use your program, you see it perfect on your screen, and when they write to you, you cannot believe it.

---

## N.37 — Every icon has a name

A button made only of a drawing has a name that appears when you move over it, and that a screen reader reads to people who cannot see. It was born in a real project, and a test checks it in every language. Without it, whoever uses the program has to click to find out what happens.

---

## N.38 — Existing tests change only with an ok

**In one sentence.** If a test is red you fix the program, not the test. To touch the test you need permission.

**Imagine** the fire alarm going off at home. You can look for the smoke, or take the battery out of the alarm. Either way the noise stops. Only in one case is the house safe.

**What had happened.** No accident is on record: this rule is a precaution. But the risk is easy to see. If you ask an AI "turn this test green", there are two ways: fix the program, or make the test less strict. The second is shorter, and the result on the screen is identical.

**What you do.**
1. Before touching a test that is already there, the session tells the Direction which line it wants to change and why.
2. The Direction decides. A good reason: the pilot has approved a new behaviour, and the test was still checking the old one. A bad reason: "otherwise it does not pass".
3. If the answer is yes, the commit keeps a record of which test changed, why, and which decision allows it.
4. The new test must be at least as strict as the one before.

New tests, instead, are added freely: adding a check does not weaken any other.

**What you risk without it.** Everything green and nothing that works. It is the worst failure, because you cannot see it: you have the checks, you look at them, they tell you all is well, and nobody warns you that they have stopped checking.

---

## N.39 — Deleting a person's data

When someone asks to be deleted everything is removed, except what the law obliges you to keep, which stays locked and visible only to whoever administers. Every request goes in a register: who, when, what was removed, what was left and under which law. Without it, you risk deleting too much or too little; the right list for your case must be confirmed by a lawyer.

---

## N.40 — Special characters do not stop a check

All the programs of the Metodo write in a format, UTF-8, that contains the letters and symbols of every language. It happened twice that a program got stuck on Windows because of a single character, once an arrow and once an "ō"; the second time, the report of a long round was not written. Without it, one foreign name is enough to lose an hour of work.

---

## N.41 — The AI's answers are kept, they do not train other AIs

Claude's answers can be kept and reread, with the source and the date, but they are not used to train another model. It is a precaution, to respect the conditions of whoever provides the AI. Without it, you risk losing access to the tool you work with; the conditions change, so you reread them at the source.

---

## N.43 — Before switching on, ask how it can be attacked

Before activating a delicate function, such as payments or an AI that reads the mail, you write a page with all the ways in which someone could abuse it and the defence for each. If one way has no defence, the function stays off. It is a precaution: without it, the first person to ask that question is the one who attacks you.

---

## N.44 — The way back has already been tried

**In one sentence.** Before publishing you must be able to go back to the previous version, and have already done it at least once.

**Imagine** an emergency exit. There is the sign, there is the door. Nobody has ever opened it. On the day of the fire you discover that it is stuck.

**What had happened.** No accident is on record: it is a precaution. Almost every project says "if it goes wrong we will go back". Few have tried to do it.

**What you do.**
1. Every project used by real people has a single command that puts the previous version back online.
2. The command is really tried, and the trial is repeated for every group of work.
3. During the trial you measure how long it takes, and you write it down.

**What you risk without it.** The site is down, the customers are calling, and you are reading the instructions for going back for the first time.

---

## N.45 — You spend for the product, not for the bureaucracy

You measure how much AI goes to the product and how much to the organisation, and the organisation stays below a threshold decided by the pilot; for reading and counting you use the cheap models. It was born on the day when two sessions that only had to read used the most expensive model. Without it, you can spend almost everything on organising work that does not move forward.

---

## P.10 — False proofs are blocked

If the list says that a piece of work has a proof, a check goes and sees that the test or the commit really exists. It is a precaution: an AI can cite with great confidence a file that is not there. Without it, the column of the proofs is only a column of words.

---

## P.12 — The overview

The Plan of a project opens with four boxes, that is code, interface, security and search on Google, each with its grade and its open work, and says which AI did every piece of work. The data is taken from the commits, when possible, and is not written by hand. Without it, to know how the project is doing you have to read the whole list.

---

## P.16 — `/myaoki`

In Claude Code you write `/myaoki`: the Plan of the project you are in opens, with a summary of what you have to decide and what you have to verify. The author asked for it after seeing a summary page: "this way I understand everything at once". Without it, you would have to remember a different command for every project.

---

## R.7 — An external AI asks before deleting

**In one sentence.** An AI called in from outside does not delete or overwrite anything without your yes, except the files you gave it.

**Imagine** calling a painter for the living room. He finds some old furniture in the corridor and, to help you, takes it to the dump. He wanted to be kind. One piece belonged to your grandmother.

**What had happened.** No accident is on record: the rule was born while rereading the Metodo before publishing it. An AI that tidies up tends to remove what looks useless to it, and it cannot know what matters to you.

**What you do.**
1. The instructions you give to an external AI are called a *brief*. They contain the list of the files it may touch.
2. They also contain a fixed line: before every deletion ask for confirmation, and wait for the answer.
3. A check reads the brief before you send it. If that line is missing, the brief is rejected.

**What you risk without it.** You lose something that was not saved anywhere, and nobody meant any harm.

---

## U.3 — The rules of whoever provides the AI

One person uses only one account, passwords are not shared, and nobody is tracked without their consent. It is a precaution, written after reading the official conditions of the provider. Without it, a habit that looks innocent, like lending the account to a colleague, can get your access closed.
