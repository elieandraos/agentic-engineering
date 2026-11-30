# Support Classes

## What belongs in `app/Support`

`app/Support` holds focused behavior that is not a domain mutation, a model responsibility, request
validation, or a domain vocabulary such as an enum. For example:

- read-side domain rules and calculations that take their context explicitly;
- application context, such as an organization context holder;
- framework and infrastructure adapters;
- presenters with meaningful logic.

A Support class may be static or injectable, serve a single consumer, read from the database, and have
technical side effects. Domain mutations and the persistence orchestration around them stay in Actions.
Application context is not HTTP state: an Action may depend on an explicit application context holder,
but must not implicitly resolve business inputs from the HTTP request, session, or authenticated user
(see `actions.md`). Organize by actual responsibility; avoid forwarding wrappers and catch-all helpers.

Whether a calculation belongs on the model or in a Support class is decided in `models.md`.

## Testing

See `test-ownership.md`: a Support class's own tests cover behavior independent of its consumers that
their tests don't already prove adequately.
