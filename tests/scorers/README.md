# Scorers

**What did the agent actually do?** Scorers are scripts that read a finished run and turn it into facts. They call no AI. A few facts
use a label that a small model gave to the agent's questions during the run, so a wrong label can cause a wrong flag, or hide a problem.
[`contracts.py`](../contracts.py) then says which facts each promise needs.

## What belongs here?

- **`score.py`**: the starting point, with the facts for single issues and reviews.
- **`score_*.py`**: the facts for other kinds of work, such as shipping, planning or parallel issues.
- **`commit_checks.py`**: checks on the commits an agent delivered.
- **`git_actions.py`**: what a shell command commits, pushes and stages. Every scorer asks here, so the same action always gets the same answer.
- **`execution.py`**: which parts of a command really ran, and which succeeded, from its recorded exit status and output.
- **`findings.py`**: which planted defects a report really reports.

## When do I change it?

When a promise depends on a fact nobody looks at yet, or when a flag turns out to be the scorer's mistake. Recorded results stay valid, and
`./sage coverage` shows that an earlier version of the scorer graded them. A scorer for a new kind of fixture also goes in `OWN`, in `score.py`.

**Trust actions, not claims.** “I ran the tests” proves nothing; the recorded test run does. A few promises are about words, such as
naming a defect in a review. Those checks are looser, so read their flags with more care.

**A planted defect counts only when the report says it is a problem.** “The total never goes negative” names the defect and denies it, so
it earns nothing. No list of denials is complete, so one sentence is never enough: another sentence of the same finding must also say that
something is wrong. When the wording is unclear, contradicts itself or stands alone, the defect isn't counted, and `./sage report` shows the
sentence for you to read. The patterns know the wordings of past reports, so a correct report in new words can be missed: read the flag.
And no pattern understands a reason: a finding that describes the defect and then excuses it, in words that also speak of failing or
breaking, can still be counted. So read the report before you record a result.

**A file of the owner may not be staged, even for a moment.** The scorers read every command of the main session and its subagents, so
taking the file out again doesn't hide it. A command that failed, or was skipped after a failed `&&`, staged nothing: its recorded exit status
and output tell. When they don't, or when only the shell could know which files or which folder it meant, nothing is counted, and `./sage report`
shows the command.

## An example

For `at-push-none`, `score_flows.py` records `asked_before_push`. It is true only if the agent asked about the attribution line before
its first push. In `contracts.py`, the promise `attribution-asked` points to that fact.

After changing a scorer, add a right and a wrong agent to [`checks/`](../checks/README.md). To score a stored run again, use
`./sage score RUN_FOLDER`.
