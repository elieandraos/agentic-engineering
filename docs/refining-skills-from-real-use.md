# Refining skills from real use

**A one-minute case study: what happens when real work shows that a skill isn't good enough?**

**The problem.** The skills carried two complete milestones in a real project, up to a published release. Afterwards, those sessions were read, and four things stood out. Three led to a
small change, about twenty lines in four files:

| What real use showed | What changed |
|---|---|
| Asked whether issues *could* be built in parallel, the agent started building them | It answers, shows the plan and asks first |
| Reviews ran without the guidance written for the project's stack | The reviewer loads that guidance, and names it in its report |
| The human couldn't see which reviews had run before approving | The approval question must show each completed review |

**The method.** Each problem became a small situation that Sage can repeat. Real agents then went through it, and every run was read.
Two earlier wordings of the review change failed their trial run, so it was rewritten before these results:

| Result | Before | After |
|---|:---:|:---:|
| Asked before starting parallel work | 0 of 3 | 4 of 4 |
| Reviewer loaded all the guidance it needed | 0 of 4 | 3 of 4 |
| Reviewer found the planted defect | 4 of 4 | 4 of 4 |

**What isn't solved**

- An approval question can still leave out its reviews, for one issue or for several in parallel. In the runs where that was seen, the
  reviews had really happened.
- The fourth problem, rules forgotten after a long conversation is shortened, has no proven fix. No rule was changed for it.
- In one run, a late change was committed without its review. ◆ The owner accepted that run as a known limitation, and the rule stays. After
  a late change in a long session, ask for the review yourself: *“run `review-it` on this change before you commit.”* This is
  advice from what was observed, not a tested remedy.
- These are few runs, with one model. They show large differences, not exact rates.
- The two milestones used the skills as they were *before* these changes. The changes themselves were tested only in Sage's small projects.

**See the evidence.** These commands use no AI:

```bash
./sage check                      # do Sage, the skills' files and the tests hold together?
./sage coverage                   # what is tested, and which failures are accepted?
./sage coverage wave-question     # the parallel question
./sage coverage review-stack      # the review with the stack's guidance
./sage coverage compact-change    # the late change, with its failure
```

The open questions are in [research](research.md#delivery), and the method in the [development
methodology](developing-skills/development-methodology.md).
