# K08b · Independent prediction before code

Author: Codex, in a session that hadn't been given the draft. Delivered 31 December 2026, 04:41 WAT, together with a prediction for K10a, which isn't repeated here. A draft (`4801eca`, `work/specs`) existed already, no code did. The text below is unchanged; differences are settled in `docs/K08b-graph.md`.

> Based on `dotmac_core` main, 31 December 2026. Read-only review. Neither row was executed. **These predictions are not acceptance evidence.** K07b and K12a contribute only their queue descriptions.

## K08b — Two-pass reference resolution

**P1** Q1, Q2, Q4, S1, S2, A1, V1.

Use `sample.node` revision 1, class `Node`, and `sample.item` revision 1, class `Item`, with `Item.node` pointing to `sample.node`. Each declaration failure should raise `DefinitionError` identifying the offending setting, publish nothing and preserve the previous assembly.

| # | Input | Prediction and forbidden effects | Plausible surviving mistake | Source · CP |
|---|---|---|---|---|
| 1 | Supply `(ITEM,NODE)` and `(NODE,ITEM)`, with reciprocal ordinary links | Identical resolved graph. Neither direction disappears or triggers cycle rejection. | Resolve while registering, or reject every cycle. | WORK K07b/K08b, T02 · CP02, CP05 |
| 2 | Omit NODE. Repeat with `Nullable(Link("sample.node", Ref[Node]))`, default `None`, without optional-feature declaration. | Both fail. Nullability cannot excuse an unknown target. | Treat nullable as optional dependency. | K07a cardinality, ARCHITECTURE · CP02, CP05 |
| 3 | Explicitly optional `measure.point`, absent behaviour inactive. Omit `measure`, then supply `Owner("measure", ())`. | First inactive, second fails. No invented target or silent suppression of a broken provider. | Test only whether lookup succeeds. | K08a empty owner, WORK K08b · CP05 |
| 4 | Same absent feature, nullable link default `Ref(POINT, UUID(int=7))`. | Predict refusal. No dangling default or silent substitution of null. | Disable resolution but retain the usable default. | K07a, TRUST 2, T01 · CP02, CP07 |
| 5 | Require target revision exactly 2, supply NODE revision 1, then 2. | First fails, second resolves. No implicit upgrade or comparison against the source revision. | Check key alone. | WORK K08b, K06a · CP05, CP08 |
| 6 | Declare reverse path `sample.item.node`, rename that member to `parent` without changing the path. | Fail even though both DocTypes exist. No fabricated inverse. | Check only the endpoint key. | WORK K07b/K08b · CP02, CP03 |
| 7 | Supply `sample.node` revision 1 backed by another class also named `Node`, with identical fields. Link names original class directly. | Fail. No structural or name-based substitution. | Compare `__name__` instead of identity. | `doctype.py`, `registry.py`, K07a · CP02 |
| 8 | Write `Ref["Node"]` consistently for self and later class. Repeat with `"Nod"` targeting NODE. | First two resolve, typo fails. No evaluation or imports from spelling. | Ignore quoted names after key lookup. | K07a, `link.py` · CP02, CP04 |
| 9 | Assemble A and B with distinct classes under identical keys and matching local links. Rebuild B with a final broken reverse path. | A and original B remain intact. No candidate entries escape. | Global resolution cache updated incrementally. | T02, K08a G5 · CP06, CP10 |

## Questions for the designer

- **K08b** — Where are revision requirements and optional-feature rules declared? Must an inactive link have a null default? How are quoted names disambiguated across modules, and how does `Ref[Record]` resolve? Which fault wins when several paths fail?
