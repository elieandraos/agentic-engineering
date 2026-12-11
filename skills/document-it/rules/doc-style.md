# Writing technical documentation

This file is the writing guidance used by `rules/authoring.md` and `rules/maintenance.md`. It
guides judgment; it does not prescribe a layout. `rules/review.md` evaluates the finished document.

Choose structure and depth from the document's purpose and audience, not a template. For
architecture, retain the architectural center of gravity; for operations, prioritize safe
execution; for references and integrations, prioritize understanding or lookup; for costs,
prioritize assumptions, totals and trade-offs; for product behavior, prioritize precise rules.
These are examples, not prescribed document types.

Explain the project's own system — its design, decisions and guarantees — not the framework,
libraries or coding conventions it builds on. Explain framework behavior only as far as the reader
needs it to understand the project's architecture and guarantees, and link to its authoritative
documentation for the rest.

## Structure follows the subject

A document's sections follow what the subject's information actually looks like, not a copied
table of contents. Give each section a clear heading and whatever opening best serves the reader:
a direct explanation, a guiding question, a table, a diagram, or an executable command with its
necessary context. A question-led section is useful when it orients the reader; it is not
required.

Keep recurring concerns conditional: purpose, security, runtime ownership, decisions, limitations,
and a closing summary appear only when they materially improve understanding of *this* subject —
never because another document included them. The subject decides what each section is called,
how many there are, and where they sit. A closing takeaway can end a document without depending on
a section named "Summary."

Compact illustrations, not a checklist:

- A sequential lifecycle reads well as an ordered sequence.
- Independent responsibilities (several things true at once, not a sequence) read better as
  separate tables or flows.
- A real, ordered extension process or procedure reads well as numbered steps.
- A subject with no runtime behavior of its own shouldn't get a runtime section just because other
  documents have one.

## Markdown presentation

Use plain, portable Markdown, and choose each element for what it communicates. None is required;
use an element only when it serves the content better than prose. Compactness means less effort for
the reader, not fewer lines: a table can establish distinctions, prose explain the reasoning, and
bullets set out distinct behaviors — a flexible principle, not a structure.

- **Summary facts.** A short list near the top can ground the reader in a few concrete facts or
  guarantees — a size limit, a retry count, a schedule. Pick facts that reveal scale or
  guarantees, not vanity metrics.
- **Tables** suit responsibilities, guarantees, states, decisions, configuration, costs and
  trade-offs — one row per concern. Don't use a table for prose that reads fine as a paragraph.
  Where a row states an enforceable rule, an inline-code reference can name where it lives.
- **Numbered lists** suit genuinely sequential steps. Independent operations read better as
  separate bullets, tables or flows.
- **Diagrams and images.** A diagram shows movement, ownership, topology or relationships; a static
  topology diagram is valid on its own. An image — a capture of the real system, an annotated
  specimen, a composition illustration — shows what something looks like or how its parts are
  arranged. A visual earns its place by communicating what the surrounding text can't carry as
  well: one that restates adjacent prose step for step adds reading, not knowledge, while one that
  shows at a glance what prose spreads across paragraphs earns it. Choose the detail that carries
  the point: a diagram the reader can follow only with the source open is too dense, and one that
  would fit almost any application says nothing about this one. Short labels, meaningful grouping
  and a caption or surrounding prose keep it readable at a glance; an image needs alt text that
  says what it shows. Use Mermaid only where the target renderer supports it; otherwise use a
  fenced plain-text diagram. When tooling permits, check readability as rendered where the
  documentation is read, not only syntax; report what could not be checked.
- **Code blocks** carry exact commands, configuration, or contracts, with a language tag when one
  applies. Explain prerequisites, consequences and verification where material. Keep secrets out.
- **Blockquotes** can hold a supporting explanation, such as a short "why this design?" note, that
  would interrupt the main line of reasoning.
- **Emphasis.** A bolded sentence can state a contract worth a concise close: "A caller integrates
  by composing X. It does not reimplement Y." Use the same short label or inline-code tag for the
  same recurring variant or status everywhere it appears.
- **Formulas.** A short inline or fenced formula can summarize a composition, cost or lifecycle
  when it reads clearer than prose.
- **Links.** Link where the reader needs a related explanation, its owner or the implementing
  source, with link text inside the sentence that says what it leads to. This usually reads more
  naturally than a numbered section reference in parentheses.

Numbers can appear wherever they communicate best — a summary list, a table, or plain prose.

## Architecture material

- Establish the concept before its implementation: what a part is for before how it works, and the
  problem or guarantee before the safeguard or test that protects it. In explanatory architecture
  material, limit code to genuine extension seams — a contract, an interface, a scope — not full
  method bodies. Orient the reader through behavior they recognize — what a user or caller
  experiences, with a concrete example — before the technical terms that explain it.
- When a real line exists between reusable infrastructure and integration-specific code, make it
  explicit in whatever structure the document already uses — never a mandated section or table.
- Explain runtime ownership and lifecycle wherever the system has either — don't invent one for a
  capability with no runtime story.
- Where engineers must locate and change the business rules of a complex domain, a business rule
  reference can save them rediscovering the system: each rule in domain language, linked to where
  its meaning is documented; the one place that implements it; and the layers that enforce it. It is an option for
  that need, not a standard section.

## References and integrations

Use exact commands and configuration values when they are the subject of an operational or lookup
document. An integration or technical reference may document interface contracts, endpoints,
payloads, configuration keys and their constraints when the reader needs them to understand or
integrate. Explain how the technology works, why the project uses it, and its implications,
without becoming a generic tutorial. When an authoritative, discoverable specification exists —
generated API documentation, a provider's reference, the source itself — link to it instead of
copying it exhaustively.

## Product behavior and business rules

Documentation of product behavior records rules already decided; it does not decide them.

- Define each term once and use it consistently.
- State each rule with its boundaries — for example, whether a date limit is inclusive.
- Where a rule's reason is known and not obvious, give it beside the rule; a table pairing each
  constraint with its reason suits a set of them. Never invent a reason.
- Cover the states and transitions, the permissions, and the material exceptions the subject
  actually has.
- Keep examples consistent with the rules they illustrate.
- Mark a decision that is still open as open, and return it to the user rather than resolving it
  in the document.

## Knowledge ownership

Give each concept one authoritative explanation. Elsewhere, in the same document or another,
mention it briefly where it matters and link to that explanation. A short reminder that orients the
reader is reinforcement; explaining the concept again is repetition that drifts.

Decide where knowledge lives by the perspective that owns it, not by the feature or change that
introduced it. One subject can carry business meaning, an implementation mechanism and an
operational procedure, each owned by a different document or section. Keep a guarantee distinct
from the mechanism that enforces it: the guarantee is stated where its meaning is owned, and the
mechanism's explanation links to it rather than restating it. Which perspectives a project
separates, and where each lives, is the project's choice.

When introducing a larger system or connected documentation set, establish the big picture first.
Give each material subject a compact explanation of what it is, why it matters, and how it relates
to the whole. Link to its detailed document for configuration, mechanics, procedures or deeper
reasoning. The overview should be independently useful without becoming a duplicate handbook or a
directory of links. Use dates or explicit currency notes for volatile facts, estimates and pending
validation when useful.

## Current knowledge, not delivery history

Describe the system as it works now, or an approved design explicitly as such — the way you would
document it for the first time today. Don't narrate commits, pull requests, issues, plan entries,
branches or dated investigation steps; that evidence stays in the delivery records. Reference one
only when the document's purpose needs it.

The same test applies to delivery circumstances: rollout or adoption progress, temporary
arrangements, work awaiting redesign. Reader relevance decides, not whether a delivery record exists
or tracks the item. Keep implementation status, limitations, accepted risks and verification
boundaries wherever they materially affect what the reader needs to understand, operate, extend,
apply or rely on — including where a worked example departs from the guidance it illustrates. Omit
circumstances that serve no such purpose. When a document sets expectations rather than describing
current behavior, make that clear where the reader orients.

This doesn't erase reasoning or evidence. Where they matter to the reader, keep as durable content
why the design is shaped this way, including a rejected alternative that explains it; what
verification established and its limits; and accepted risks and known limitations. Omit only what
serves solely as history. Evidence that verified a claim is not automatically content: print a
reference, measurement or source location when the reader uses it to locate, apply or check
something, not only because it confirmed the claim while writing.

## Tone and evidence

Declarative and technical; no marketing language — but declarative isn't the same as certain:

- State verified facts directly; don't hedge what you've confirmed.
- Label uncertainty, inference, and unresolved decisions honestly instead of smoothing them into
  confident-sounding prose.
- For material technical claims (a reuse guarantee, a security boundary, an ownership rule, a
  business rule), name the mechanism or evidence behind it — a symbol, a schema element, a config
  key, a protocol, a runtime boundary, whichever is appropriate to the system — not a fixed shape
  like "a class and a method" forced onto every claim.
- State a guarantee at its actual strength: what it covers, where it applies, and its known
  exceptions. Don't state something as universal ("every X does Y") unless you've verified it holds
  everywhere. Summary lists, principles, captions and table cells generalize most easily; check
  them against the exceptions the detailed text records.
- When a concrete implementation illustrates guidance, state the transferable principle and the
  conditions it depends on, and present the implementation as one answer to it, so its specific
  form isn't copied where those conditions differ.
- State what verification evidence established and how far it reaches. Selected runs or tests
  prove what they exercised, not the whole design.
