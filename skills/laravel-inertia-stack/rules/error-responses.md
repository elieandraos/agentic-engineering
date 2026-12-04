# Error responses

How exceptions become responses for JSON callers and Inertia visits, and how tests prove them. Which
statuses render an error page or a toast, their copy, recovery flows, where the negotiation logic
lives, the suite's debug setting and how each client presents a failure stay with the project.

## Framework behavior

Confirm against the installed versions before relying on these.

- `shouldRenderJsonWhen()` replaces Laravel's `$request->expectsJson()` decision rather than adding to
  it. A callback written for `api/*` or Precognition turns other JSON requests' errors, a 422 included,
  into redirects and HTML.
- `$exceptions->respond()` and Inertia's `handleExceptionsUsing()` register the handler's single
  `respondUsing` callback; the later registration replaces the earlier. `render()` callbacks don't
  conflict with it. The callback receives JSON responses too unless it returns early for them.
- `assertInvalid()` passes for both a JSON 422 and session errors, so it can't show which one a client
  received.
- Inertia v3's `useHttp` calls `onError` only for a 422. Another HTTP error runs `onHttpException`, a
  network failure or a non-JSON successful response (such as a followed redirect landing on HTML) runs
  `onNetworkError`, and the promise then rejects. An awaited call resolves to `undefined` after a 422.
- By default, Laravel 13's `PreventRequestForgery` accepts a state-changing request whose
  `Sec-Fetch-Site` header is `same-origin` before comparing tokens; it can also be configured to accept
  `same-site`, or to require a valid origin outright. Browsers send that header only in a secure
  context (HTTPS or localhost), so there a stale token rarely produces a 419 and an expired session
  usually surfaces at authentication instead. Over plain HTTP, or from a client that omits the header,
  the default token comparison still applies. The middleware skips itself while running unit tests, so
  a 419 test must enable it.
- Error rendering depends on `APP_DEBUG`: debug mode adds exception details, and handlers that defer to
  it skip their own rendering. A test proves the rendering of the debug setting it runs with.

## Defaults

- Keep response negotiation and rendering consistent: every place that decides between a JSON error
  and the Inertia treatment applies the same rule, so a request is never negotiated one way and
  rendered the other. How that rule is shared is the project's choice.
- Answer a refusal produced by middleware with the same contract as a thrown exception.
- A failure-recovery redirect must not automatically repeat the failed operation or create a redirect
  loop — a throttled GET, for example, is answered in place rather than redirected back to itself.
- Assert the format the client receives: `assertUnprocessable()->assertJsonValidationErrors()` for a
  JSON caller, the redirect and session errors for a visit.
