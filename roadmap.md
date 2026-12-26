# Roadmap

**Where could Agentic Engineering go next?**

These are directions worth exploring, not commitments or approved designs. An idea becomes work when evidence shows the need and a
person decides.

## 1. Skills that ask better questions, and see what users see

**Sharper investigation.** Everything after `lab-it` builds on what it finds. Could it see sooner which architectural questions matter,
and uncover the decisions nobody realized they were making?

**The right skill, still there an hour later.** Version 3 already works from everyday sentences: they load the right skill, or
none, and Sage tests it. A few still miss in some runs, and the harder cases remain: long sessions, where a skill is needed late or its text has been lost; requests that could mean two things;
work that needs several skills together; and opening the right guidance inside a skill, not only the skill. The way forward is clearer
descriptions and better evidence, not another layer that chooses for the agent.

**Checking the product in a real browser.** Tests can pass while a page is confusing or broken. A possible skill, with the working
name `click-it`, could:

- turn a change into a short, practical acceptance checklist;
- go through it in a browser, where you authorize it;
- report what it saw, not what it expected to see.

It could be called alone, help `implement-it` while a page is being built, or give `ship-it` a checklist for a pull request.

The first question is whether it should exist. Today `implement-it` verifies the code, and `ship-it` asks you to confirm that you tried
the finished work. What is missing between the two, should an existing skill own it, and what must stay with you?

## 2. The right intelligence for each piece of work

Renaming a field and untangling a race condition don't need the same reasoning. Could each piece of work get the model and the effort it
deserves, where the agent's runtime allows switching?

A cheaper model isn't cheaper if someone has to redo its work. So the measure is the whole result: is it correct, how much checking
and rework did it take, how long, and at what cost?

No skill would get a fixed model, because one skill can hold both routine work and hard judgment. And nothing shows yet that this
needs a separate orchestrator. It starts from the [first research](docs/research.md#model-routing).

## 3. Sage, beyond today's experiments

- **Keep the evidence, lose the weight.** Clean up old experiments safely, without losing what a recorded result depends on.
- **Compare models.** Do the same promises hold with another model? Today's results belong to one.
- **Check every change automatically.** Run the checks that need no AI in CI, on each pull request.
- **Test more than skills.** A project's own agent instructions and workflows make promises too. Could Sage show whether they are kept?

## 4. An agent that carries lessons home

Real projects are where the skills surprise us, and a surprise nobody writes down is lost.

An agent living beside a project could notice a finding that looks reusable, investigate it, and work out where it belongs: in the
project, in a stack skill, in the general method, or nowhere. If you approve, it could prepare the change here, see it through validation
and release, and then refresh the project that taught the lesson.

It would never promote a finding, merge, publish or refresh by itself. It also has its own place:

| | Its question |
|---|---|
| Project-policy discovery | What has this project decided? |
| `steward-it` | Why did this session go badly? |
| Choosing models, or coordinating agents | Who should do this work, and how? |
| **This agent** | Does what we learned here belong to everyone? |

The next step is to find its smallest useful version, starting from the [research so far](docs/research.md#consumer-side-agent).

## Where is the rest?

Smaller unresolved points are kept with the [research](docs/research.md#unresolved-findings). What has already been built is in the
[history](docs/history.md).
