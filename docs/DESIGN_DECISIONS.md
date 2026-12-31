# Design decisions

<!-- VENDORED HEADER: START -->
Record each durable decision about how this code and repository are shaped, once it is settled, with
the reasoning a later reader needs. Guidance Neil Voss states belongs in
[HUMAN_GUIDANCE.md](HUMAN_GUIDANCE.md), dated history in `docs/CHANGELOG.md`, open discussion in
`docs/active_plans/decisions/`. [PROPAGATED HEADER - ENTRIES BELOW ARE YOURS]
<!-- VENDORED HEADER: END -->

Write each decision as a level-three heading with these four fields. `Owner` names the
authoritative code or contract document, rather than a person.

```markdown
### <decision title>

**Decision.** <the durable direction>

**Why.** <the reason it was chosen>

**Consequence.** <the constraint a future change preserves>

**Owner.** <the authoritative code or contract doc>
```

### Shared QR generation

**Decision.** The TypeScript page runs the Python design code in a Pyodide worker.

**Why.** A single packing algorithm keeps physical LEGO models and parts lists consistent.

**Consequence.** The first browser load includes a Python runtime. The CLI still uses
only Python dependencies. Canvas and resvg can produce small raster differences.

**Owner.** `response_code_lib/design.py` and `src/worker.ts`.
