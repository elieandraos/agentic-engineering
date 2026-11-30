# Custom Validation Rules

How a custom rule class or closure, and a cross-field rule, treat input whose shape or value is wrong.
Load this when writing or changing a custom rule or a cross-field rule — including native date
comparisons such as `after:other_field` — not for every Form Request.

## Custom rules receive unvalidated values

Without `bail`, validation still runs an attribute's remaining rules after a format rule fails. A custom
rule or closure must therefore run safely on any submitted shape or value, without relying on rule order
or `bail`. Return early from a value it can't read, such as an array, a non-numeric string, or an
unparsable date, and leave that error to the format rule, or fail with its own message when no format
rule covers the field. A rule that throws instead turns invalid input into a server error. Use `bail`
when it gives the error set you want, not as the guard: it stops only the current attribute's remaining
rules and does not guarantee that a referenced attribute passed its own validation.

## Judge "can't read" as strictly as the format rule

Judge "can't read" with the same strictness as the field's format rule. `date_format:Y-m-d` rejects
relative dates, overflowed dates such as `2024-02-30`, and non-canonical forms such as `2024-2-5`, all
of which `strtotime()` and `Carbon::parse()` accept. A looser check runs the business condition on
input the format rule already rejected and adds a second, misleading error. Mirror the rule's own check
— `createFromFormat('!Y-m-d', …)` and a round-trip comparison — and catch the `ValueError` that
`createFromFormat()` throws for a NUL byte, as Laravel's rule does.

## Cross-field rules

A cross-field rule must apply the same check to every value it reads from another field, which may be
malformed whatever that field's rules say. Native rules are not immune: when the field has
`date_format`, Laravel's date comparison rules (such as `after:other_field`) throw `ValueError` if the
referenced date contains a NUL byte, even with `bail` on both fields. Recheck that behavior against the
installed framework rather than treating it as fixed.

## Testing

For each field a custom rule reads, test each malformed shape and value that reaches it, and assert the
expected message. Where a rule is shared by several requests or Actions, `test-ownership.md` places its
direct tests.
