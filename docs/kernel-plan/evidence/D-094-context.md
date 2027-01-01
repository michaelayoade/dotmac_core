# D-094, K11b: the small world of `context.py`

Planted one at a time in a copy of `src/`, the world test alone, on Python 3.12.15 and 3.13.16. A fault
counts only if the test failed by an `AssertionError` in its call. The world passes without a fault.
The 3600 runs of the fault check and `tools/faults.py` itself were not run.

"first round" is what the first version of the world was tried with. The reviewer of that version found
27 of 105 faults of its own passing; "reviewer's, by description" plants the kinds that were reported,
written anew here, not the reviewer's own text.

Time on this Mac: under 0.5 s. Outside the world: see [K11b](../../K11b-context.md#the-small-world).

| Kind | Planted | Noticed |
|---|---:|---:|
| first round | 51 | 51 |
| reviewer's, by description | 12 | 12 |
| new | 20 | 20 |
| **Total** | **83** | **83** |

## Each planted fault

Lines are of `src/dotmac_core/` at this commit.

**1. first round: middle entry not judged**

```diff
@@ context.py:261 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in (value[0], value[-1]))
```

**2. first round: middle entry's actor refused**

```diff
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if not any(e.made(actor) for e in (self._entries[0], self._entries[-1])):
```

**3. first round: middle line not judged**

```diff
@@ context.py:102 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Line for one in (value[0], value[-1]))
```

**4. first round: giver remembered**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:346 @@
-        judged = _judged(actor, delegation_id, _given_by(answer), now)
+        given = _given_by(answer)
+        if given is not None:
+            given = (given[0], _KEPT.setdefault((self._mark, given[0].id), given[1]))
+        judged = _judged(actor, delegation_id, given, now)
```

**5. first round: time reused**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:346 @@
-        judged = _judged(actor, delegation_id, _given_by(answer), now)
+        judged = _judged(actor, delegation_id, _given_by(answer), _KEPT.setdefault((self._mark, actor.subject_id, delegation_id), now))
```

**6. first round: store shared**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:309 @@
-        object.__setattr__(self, "_delegations", delegations)
+        object.__setattr__(self, "_delegations", _KEPT.setdefault(entries, delegations))
```

**7. first round: delegation retained**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:330 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, None))
+        return Accepted(_made_by(self._mark, actor, correlation_id, _KEPT.get(self._mark)))
@@ context.py:349 @@
+        _KEPT[self._mark] = judged
```

**8. first round: single line withdrawn**

```diff
@@ context.py:251 @@
-    if delegation.withdrawn:
+    if delegation.withdrawn and len(delegation.lines) > 1:
```

**9. first round: first grant again**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(self._mark, actor, correlation_id, _KEPT.setdefault(self._mark, judged)))
```

**10. first round: first entry only judged**

```diff
@@ context.py:261 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value)
+    return is_tuple(value) and bool(value) and type(value[0]) is Entry
```

**11. first round: last entry not judged**

```diff
@@ context.py:261 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value[:-1] or value)
```

**12. first round: first entry's actor only**

```diff
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if not self._entries[0].made(actor):
```

**13. first round: last entry's actor refused**

```diff
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if not any(e.made(actor) for e in (self._entries[:-1] or self._entries)):
```

**14. first round: three entries take any actor**

```diff
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if len(self._entries) < 3 and not any(e.made(actor) for e in self._entries):
```

**15. first round: first line only judged**

```diff
@@ context.py:102 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)
+    return is_tuple(value) and bool(value) and type(value[0]) is Line
```

**16. first round: last line not judged**

```diff
@@ context.py:102 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value[:-1] or value)
```

**17. first round: class on a line passes**

```diff
@@ context.py:102 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)
+    return is_tuple(value) and bool(value) and all(isinstance(one, Line) for one in value)
```

**18. first round: one good name is enough**

```diff
@@ context.py:61 @@
-    return is_set(value) and all(map(_is_name, value))
+    return is_set(value) and (not value or any(map(_is_name, value)))
```

**19. first round: lines cut in the context**

```diff
@@ context.py:209 @@
-    object.__setattr__(context, "delegation", delegation)
+    object.__setattr__(context, "delegation", delegation and dataclasses.replace(delegation, lines=delegation.lines[:1]))
```

**20. first round: delegation remembered**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:343 @@
-        answer = _asked(
-            lambda: self._delegations.find(delegation_id), EntryError("delegations")
-        )
+        if (self._mark, delegation_id) not in _KEPT:
+            _KEPT[self._mark, delegation_id] = _asked(
+                lambda: self._delegations.find(delegation_id), EntryError("delegations")
+            )
+        answer = _KEPT[self._mark, delegation_id]
```

**21. first round: withdrawal remembered**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:251 @@
-    if delegation.withdrawn:
+    if _KEPT.setdefault(delegation.id, delegation.withdrawn):
```

**22. first round: refusal remembered**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:347 @@
+        judged = _KEPT.get((self._mark, delegation_id, actor.subject_id), judged)
+        if isinstance(judged, DelegationReason):
+            _KEPT[self._mark, delegation_id, actor.subject_id] = judged
```

**23. first round: storage down: last answer**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:343 @@
-        answer = _asked(
-            lambda: self._delegations.find(delegation_id), EntryError("delegations")
-        )
+        try:
+            answer = self._delegations.find(delegation_id)
+            _KEPT[self._mark, delegation_id] = answer
+        except Exception:
+            if (self._mark, delegation_id) not in _KEPT:
+                raise EntryError("delegations") from None
+            answer = _KEPT[self._mark, delegation_id]
```

**24. first round: clock down: last reading**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:362 @@
-        now = _asked(self._clock, EntryError("clock"))
+        try:
+            now = self._clock()
+            _KEPT[self._mark] = now
+        except Exception:
+            if self._mark not in _KEPT:
+                raise EntryError("clock") from None
+            now = _KEPT[self._mark]
```

**25. first round: first correlation per actor**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:330 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, None))
+        return Accepted(_made_by(self._mark, actor, _KEPT.setdefault((self._mark, actor.subject_id), correlation_id), None))
```

**26. first round: own after delegated is for the giver**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:330 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, None))
+        return Accepted(_made_by(self._mark, actor, correlation_id, _KEPT.get((self._mark, actor.subject_id))))
@@ context.py:349 @@
+        _KEPT[self._mark, actor.subject_id] = judged
```

**27. first round: actor's end judged once**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:328 @@
-        if not self._now() < actor.valid_until:
+        if not _KEPT.setdefault((self._mark, actor.subject_id), self._now() < actor.valid_until):
```

**28. first round: first clock serves all**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:310 @@
-        object.__setattr__(self, "_clock", clock)
+        object.__setattr__(self, "_clock", _KEPT.setdefault(entries, clock))
```

**29. first round: one mark per entries**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:311 @@
-        object.__setattr__(self, "_mark", object())
+        object.__setattr__(self, "_mark", _KEPT.setdefault(entries, object()))
```

**30. first round: one mark for all**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:311 @@
-        object.__setattr__(self, "_mark", object())
+        object.__setattr__(self, "_mark", _KEPT.setdefault(0, object()))
```

**31. first round: entries added up**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        _KEPT.setdefault(0, set()).update(self._entries)
+        if not any(e.made(actor) for e in _KEPT[0]):
```

**32. first round: other ID accepted**

```diff
@@ context.py:235 @@
-    return (delegation.id, giver.id) == (
-        delegation_id,
-        delegation.giver_id,
-    ) and giver.id != delegation.service_id
+    return giver.id == delegation.giver_id and giver.id != delegation.service_id
```

**33. first round: other giver's subject accepted**

```diff
@@ context.py:235 @@
-    return (delegation.id, giver.id) == (
-        delegation_id,
-        delegation.giver_id,
-    ) and giver.id != delegation.service_id
+    return delegation.id == delegation_id and giver.id != delegation.service_id
```

**34. first round: giver may be the service**

```diff
@@ context.py:238 @@
-    ) and giver.id != delegation.service_id
+    )
```

**35. first round: fit asked of one ID only**

```diff
@@ context.py:245 @@
-    if given is None or not _fits(*given, delegation_id):
+    if given is None or (delegation_id.int == 21 and not _fits(*given, delegation_id)):
```

**36. first round: any service**

```diff
@@ context.py:249 @@
-    if service != (ActorKind.SERVICE, delegation.service_id):
+    if service[0] is not ActorKind.SERVICE:
```

**37. first round: the named ID of any kind**

```diff
@@ context.py:249 @@
-    if service != (ActorKind.SERVICE, delegation.service_id):
+    if actor.subject_id != delegation.service_id:
```

**38. first round: no pair is nothing**

```diff
@@ context.py:228 @@
+    return None
```

**39. first round: longer pair passes**

```diff
@@ context.py:217 @@
-        and len(answer) == _PAIR
+        and len(answer) >= _PAIR
```

**40. first round: activity only**

```diff
@@ context.py:255 @@
-    if not (giver.active and giver.kind is ActorKind.USER):
+    if not giver.active:
```

**41. first round: kind only**

```diff
@@ context.py:255 @@
-    if not (giver.active and giver.kind is ActorKind.USER):
+    if giver.kind is not ActorKind.USER:
```

**42. first round: inactive program only**

```diff
@@ context.py:255 @@
-    if not (giver.active and giver.kind is ActorKind.USER):
+    if not giver.active and giver.kind is not ActorKind.USER:
```

**43. first round: holds at the delegation's end**

```diff
@@ context.py:253 @@
-    if not now < delegation.valid_until:
+    if not now <= delegation.valid_until:
```

**44. first round: actor holds at its end**

```diff
@@ context.py:341 @@
-        if not now < actor.valid_until:
+        if not now <= actor.valid_until:
```

**45. first round: actor's end not asked**

```diff
@@ context.py:341 @@
-        if not now < actor.valid_until:
-            return Rejected((NotSignedIn(Reason.EXPIRED),))
```

**46. first round: expired before withdrawn**

```diff
@@ context.py:251 @@
+    if not now < delegation.valid_until:
+        return DelegationReason.EXPIRED
```

**47. first round: giver before expired**

```diff
@@ context.py:253 @@
+    if not (giver.active and giver.kind is ActorKind.USER):
+        return DelegationReason.GIVER
```

**48. first round: withdrawn before the service**

```diff
@@ context.py:249 @@
+    if delegation.withdrawn:
+        return DelegationReason.WITHDRAWN
```

**49. first round: asked before the actor's end**

```diff
@@ context.py:341 @@
+        self._delegations.find(delegation_id)
```

**50. first round: asked twice**

```diff
@@ context.py:346 @@
+        answer = self._delegations.find(delegation_id)
```

**51. first round: clock read twice**

```diff
@@ context.py:341 @@
+        now = self._now()
```

**52. reviewer's, by description: actor in a shared variable**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:340 @@
+        _KEPT["actor"] = actor
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(self._mark, _KEPT["actor"], correlation_id, judged))
```

**53. reviewer's, by description: own: actor in a shared variable**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:328 @@
+        _KEPT["own"] = actor
@@ context.py:330 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, None))
+        return Accepted(_made_by(self._mark, _KEPT["own"], correlation_id, None))
```

**54. reviewer's, by description: delegation ID in a shared variable**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:340 @@
+        _KEPT["id"] = delegation_id
@@ context.py:344 @@
-            lambda: self._delegations.find(delegation_id), EntryError("delegations")
+            lambda: self._delegations.find(_KEPT["id"]), EntryError("delegations")
```

**55. reviewer's, by description: end of the evidence remembered per person**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:328 @@
-        if not self._now() < actor.valid_until:
+        if not self._now() < _KEPT.setdefault((self._mark, actor.subject_id), actor.valid_until):
```

**56. reviewer's, by description: end per person, delegated**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:341 @@
-        if not now < actor.valid_until:
+        if not now < _KEPT.setdefault((self._mark, actor.subject_id), actor.valid_until):
```

**57. reviewer's, by description: grant of the first tenant for the service**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(self._mark, actor, correlation_id, _KEPT.setdefault((self._mark, judged.service_id), judged)))
```

**58. reviewer's, by description: grant copied**

```diff
@@ context.py:209 @@
-    object.__setattr__(context, "delegation", delegation)
+    object.__setattr__(context, "delegation", delegation and dataclasses.replace(delegation))
```

**59. reviewer's, by description: first tenant for the service**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:209 @@
-    object.__setattr__(context, "delegation", delegation)
+    object.__setattr__(context, "delegation", delegation and dataclasses.replace(delegation, tenant_id=_KEPT.setdefault((mark, delegation.service_id), delegation.tenant_id)))
```

**60. reviewer's, by description: fourth entry not judged**

```diff
@@ context.py:261 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Entry for one in value[:3])
```

**61. reviewer's, by description: fourth entry's actor refused**

```diff
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if not any(e.made(actor) for e in self._entries[:3]):
```

**62. reviewer's, by description: fourth line not judged**

```diff
@@ context.py:102 @@
-    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value)
+    return is_tuple(value) and bool(value) and all(type(one) is Line for one in value[:3])
```

**63. reviewer's, by description: refusal class changes the reason**

```diff
@@ context.py:167 @@
+
+    def __post_init__(self) -> None:
+        if self.reason is DelegationReason.GIVER:
+            object.__setattr__(self, "reason", DelegationReason.UNKNOWN)
```

**64. new: tenant taken from the giver**

```diff
@@ context.py:124 @@
+        object.__setattr__(self, "tenant_id", self.giver_id)
```

**65. new: lines reversed by the class**

```diff
@@ context.py:131 @@
+        object.__setattr__(self, "lines", self.lines[::-1])
```

**66. new: reach widened by the class**

```diff
@@ context.py:89 @@
+        object.__setattr__(self, "reach", Reach.ALL)
```

**67. new: fields emptied by the class**

```diff
@@ context.py:92 @@
+        object.__setattr__(self, "fields", frozenset())
```

**68. new: grant written over in place**

```diff
@@ context.py:349 @@
+        object.__setattr__(judged, "lines", judged.lines[:1])
```

**69. new: tenant written over in place**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:349 @@
+        object.__setattr__(judged, "tenant_id", _KEPT.setdefault(self._mark, judged.tenant_id))
```

**70. new: actor's person, not session, kept**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:330 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, None))
+        return Accepted(_made_by(self._mark, _KEPT.setdefault((self._mark, actor.subject_id), actor), correlation_id, None))
```

**71. new: delegated keeps the first session**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(self._mark, _KEPT.setdefault((self._mark, actor.subject_id), actor), correlation_id, judged))
```

**72. new: session accepted once per person**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:328 @@
+        _KEPT[self._mark].add(actor.subject_id)
@@ context.py:357 @@
-        if not any(entry.made(actor) for entry in self._entries):
+        if actor.subject_id not in _KEPT.setdefault(self._mark, set()) and not any(entry.made(actor) for entry in self._entries):
```

**73. new: moment of the last call**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:341 @@
+        _KEPT["now"] = now
@@ context.py:346 @@
-        judged = _judged(actor, delegation_id, _given_by(answer), now)
+        judged = _judged(actor, delegation_id, _given_by(answer), _KEPT["now"])
```

**74. new: mark in a shared variable**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:340 @@
+        _KEPT["mark"] = self._mark
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(_KEPT["mark"], actor, correlation_id, judged))
```

**75. new: correlation in a shared variable**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:340 @@
+        _KEPT["flow"] = correlation_id
@@ context.py:349 @@
-        return Accepted(_made_by(self._mark, actor, correlation_id, judged))
+        return Accepted(_made_by(self._mark, actor, _KEPT["flow"], judged))
```

**76. new: correlation copied**

```diff
@@ context.py:208 @@
-    object.__setattr__(context, "correlation_id", correlation_id)
+    object.__setattr__(context, "correlation_id", UUID(int=correlation_id.int))
```

**77. new: one giver for the service**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:346 @@
-        judged = _judged(actor, delegation_id, _given_by(answer), now)
+        given = _given_by(answer)
+        if given is not None:
+            given = (given[0], _KEPT.setdefault((self._mark, actor.subject_id), given[1]))
+        judged = _judged(actor, delegation_id, given, now)
```

**78. new: asked for the ID as text**

```diff
@@ context.py:344 @@
-            lambda: self._delegations.find(delegation_id), EntryError("delegations")
+            lambda: self._delegations.find(str(delegation_id)), EntryError("delegations")
```

**79. new: made answers the mark**

```diff
@@ context.py:354 @@
-        return type(context) is Context and context.origin is self._mark
+        return type(context) is Context and context.origin is self._mark and 1
```

**80. new: made for any gate's context**

```diff
@@ context.py:354 @@
-        return type(context) is Context and context.origin is self._mark
+        return type(context) is Context
```

**81. new: errors given twice**

```diff
@@ context.py:348 @@
-            return Rejected((NotDelegated(judged),))
+            return Rejected((NotDelegated(judged), NotDelegated(judged)))
```

**82. new: refusal of a class built on the right one**

```diff
@@ context.py:348 @@
-            return Rejected((NotDelegated(judged),))
+            return Rejected((type("NotDelegated", (NotDelegated,), {})(judged),))
```

**83. new: end judged by the second delegation**

```diff
@@ context.py:62 @@
+
+
+_KEPT: dict = {}
@@ context.py:253 @@
-    if not now < delegation.valid_until:
+    if not now < _KEPT.setdefault(delegation.service_id, delegation.valid_until):
```

After the second review every listed fault was planted again, and in addition every `raise` of the module was
turned into `return` (D-087) and every line that compares or looks up was loosened, one at a time, with all
unit tests. All fail by an assertion. The last column names the worlds that fail and, if one does, the first
other test.

## Each `raise` turned into `return`

| Line | Planted | Fails by assertion (all unit tests run) |
|---|---|---|
| context.py:40 | `return DefinitionError(setting, "must be a UUID")` | `test_world_context.py`, `test_context.py::test_r3_nothing_is_asked_before_its_turn` |
| context.py:57 | `return DefinitionError(setting, rule)` | `test_world_context.py`, `test_context.py::test_r8_a_line[doctype-node-must be the key of a DocType]` |
| context.py:87 | `return DefinitionError(setting, "must be a name")` | `test_world_context.py`, `test_context.py::test_r8_a_line[action-*-must be a name]` |
| context.py:91 | `return DefinitionError(setting, "must be a frozenset of names")` | `test_world_context.py`, `test_context.py::test_r8_a_line[fields-all-must be a frozenset of names]` |
| context.py:98 | `return DefinitionError(setting, "must be a Reach")` | `test_world_context.py`, `test_context.py::test_r8_a_line[reach-own-must be a Reach]` |
| context.py:126 | `return DefinitionError(setting, "must be a tuple of Line, not empty")` | `test_world_context.py`, `test_context.py::test_r8_a_delegation_has_lines[lines0]` |
| context.py:129 | `return DefinitionError(setting, "must be a datetime in UTC")` | `test_world_context.py`, `test_context.py::test_r8_the_end_of_a_delegation[end0]` |
| context.py:136 | `return DefinitionError(setting, "must be a bool")` | `test_world_context.py`, `test_context.py::test_r8_its_withdrawal[false]` |
| context.py:186 | `return DefinitionError(setting, "must not be built on")` | `test_context.py::test_r7_no_class_is_built_on_them[Context-context]` |
| context.py:192 | `return DefinitionError(setting, "must be made by a Gate")` | `test_world_context.py`, `test_context.py::test_r8_a_context_is_made_by_a_gate[<lambda>0]` |
| context.py:230 | `return DefinitionError(setting, rule)` | `test_world_context.py`, `test_context.py::test_r8_storage_answers_with_a_pair[False]` |
| context.py:290 | `return DefinitionError(setting, "must not be built on")` | `test_context.py::test_r7_no_class_is_built_on_them[Gate-gate]` |
| context.py:301 | `return DefinitionError(setting, "must be a tuple of Entry, not empty")` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_its_entries[<lambda>0]` |
| context.py:304 | `return DefinitionError(setting, "must be a Delegations")` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_delegations_and_a_clock[None]` |
| context.py:307 | `return DefinitionError(setting, "must be a function")` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_delegations_and_a_clock[None]` |
| context.py:359 | `return DefinitionError(setting, "must be made by an entry of this gate")` | `test_world_context.py`, `test_context.py::test_r1_no_actor_of_this_gate[none]` |
| context.py:365 | `return DefinitionError(setting, "must give a datetime in UTC")` | `test_world_context.py`, `test_context.py::test_r8_the_clock_gives_utc[now0]` |
| context.py:373 | `return DefinitionError(setting, "must be a Gate")` | `test_context.py::test_r7_a_gate_built_beside_does_nothing[by_statement]` |

## Each line that compares or looks up, loosened

| Line | Planted | Fails by assertion (all unit tests run) |
|---|---|---|
| context.py:39 | `if value is None:` | `test_context.py::test_r3_nothing_is_asked_before_its_turn` |
| context.py:61 | `return is_set(value) and (not value or any(map(_is_name, value)))` | `test_world_context.py`, `test_context.py::test_r8_a_line[fields-wrong25-must be a frozenset of names]` |
| context.py:85 | `if self.action is None:` | `test_context.py::test_r8_a_line[action-*-must be a name]` |
| context.py:89 | `if self.fields is None:` | `test_world_context.py`, `test_context.py::test_r8_a_line[fields-all-must be a frozenset of names]` |
| context.py:96 | `if value is None:` | `test_context.py::test_r8_a_line[reach-own-must be a Reach]` |
| context.py:102 | `return is_tuple(value) and bool(value) and all(isinstance(one, Line) for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_delegation_has_lines[lines7]` |
| context.py:124 | `if not self.lines:` | `test_world_context.py`, `test_context.py::test_r8_a_delegation_has_lines[lines1]` |
| context.py:127 | `if self.valid_until is None:` | `test_context.py::test_r8_the_end_of_a_delegation[end0]` |
| context.py:135 | `if value is None:` | `test_context.py::test_r8_its_withdrawal[false]` |
| context.py:217 | `and len(answer) >= _PAIR` | `test_world_context.py`, `test_context.py::test_r8_storage_answers_with_a_pair[answer6]` |
| context.py:218 | `and answer[0] is not None` | `test_context.py::test_r8_storage_answers_with_a_pair[answer9]` |
| context.py:219 | `and answer[1] is not None` | `test_context.py::test_r8_storage_answers_with_a_pair[answer8]` |
| context.py:224 | `if not answer:` | `test_context.py::test_r8_storage_answers_with_a_pair[False]` |
| context.py:235 | `return (delegation.id.int % 2**64, giver.id.int % 2**64) != (0, 0) or (delegation.id, giver.id) == (` | `test_world_context.py`, `test_context.py::test_r2a_answers_that_contradict_themselves[found1-giver1-service1-subject1]` |
| context.py:236 | `delegation.id,` | `test_world_context.py`, `test_context.py::test_r2a_answers_that_contradict_themselves[found27-giver27-service27-subject27]` |
| context.py:237 | `giver.id,` | `test_world_context.py`, `test_context.py::test_r2a_answers_that_contradict_themselves[found2-giver2-service2-subject2]` |
| context.py:238 | `) and giver is not None` | `test_world_context.py`, `test_context.py::test_r2a_answers_that_contradict_themselves[found3-giver3-service3-subject3]` |
| context.py:245 | `if given is None:` | `test_world_context.py`, `test_context.py::test_r2a_answers_that_contradict_themselves[found1-giver1-service1-subject1]` |
| context.py:249 | `if actor.kind is not ActorKind.SERVICE:` | `test_world_context.py`, `test_context.py::test_r2_every_reason[another service]` |
| context.py:249 | `if (service[0], service[1].int % 2**64) != (ActorKind.SERVICE, delegation.service_id.int % 2**64):` | `test_world_context.py` |
| context.py:251 | `if delegation.withdrawn and not delegation.lines:` | `test_world_context.py`, `test_context.py::test_s8_the_clock_once_and_storage_each_time` |
| context.py:253 | `if not now <= delegation.valid_until:` | `test_world_context.py`, `test_context.py::test_r2_every_reason[at the end]` |
| context.py:255 | `if not (giver.active or giver.kind is ActorKind.USER):` | `test_world_context.py`, `test_context.py::test_r2_every_reason[inactive giver]` |
| context.py:261 | `return is_tuple(value) and bool(value) and any(type(one) is Entry for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_its_entries[<lambda>5]` |
| context.py:266 | `return value is not None` | `test_context.py::test_r8_a_gate_gets_delegations_and_a_clock[value1]` |
| context.py:270 | `return True` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_delegations_and_a_clock[None]` |
| context.py:328 | `if not self._now() <= actor.valid_until:` | `test_world_context.py`, `test_context.py::test_r2_evidence_that_has_ended[at the end]` |
| context.py:341 | `if not now <= actor.valid_until:` | `test_world_context.py`, `test_context.py::test_r2_evidence_that_has_ended[at the end]` |
| context.py:344 | `lambda: self._delegations.find(UUID(int=delegation_id.int % 2**64)), EntryError("delegations")` | `test_world_context.py` |
| context.py:347 | `if judged is DelegationReason.UNKNOWN:` | `test_world_context.py`, `test_context.py::test_s8_the_clock_once_and_storage_each_time` |
| context.py:354 | `return type(context) is Context` | `test_world_context.py`, `test_context.py::test_r5_whose_context` |
| context.py:357 | `if not self._entries[0].made(actor):` | `test_world_context.py` |
| context.py:363 | `if now is None:` | `test_world_context.py`, `test_context.py::test_r8_the_clock_gives_utc[now0]` |
| context.py:371 | `if not isinstance(value, Gate):` | `test_context.py::test_r7_a_gate_built_beside_does_nothing[by_statement]` |
| context.py:102 | `return is_tuple(value) and all(type(one) is Line for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_delegation_has_lines[lines0]` |
| context.py:102 | `return bool(value) and all(type(one) is Line for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_delegation_has_lines[lines1]` |
| context.py:261 | `return is_tuple(value) and all(type(one) is Entry for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_its_entries[<lambda>0]` |
| context.py:261 | `return bool(value) and all(type(one) is Entry for one in value)` | `test_world_context.py`, `test_context.py::test_r8_a_gate_gets_its_entries[<lambda>1]` |
| context.py:45 | `pass` | `test_world_context.py`, `test_context.py::test_r8_a_line[action-*-must be a name]` |
| context.py:53 | `pass` | `test_world_context.py`, `test_context.py::test_r8_a_line[doctype-node-must be the key of a DocType]` |
| context.py:354 | `return getattr(context, "origin", None) is self._mark` | `test_context.py::test_r7_a_context_built_beside_is_not_made[by_statement]` |

## Sentences of the paper that had no test

Each promise of the paper was broken on purpose, one at a time. These are the ones for which at `9f617ba`
no test of the row failed by an assertion ("none": all passed; "crash": a test only raised). Each now has
one, in `tests/units/test_context_paper.py`, on Python 3.12.15 and 3.13.16.
The `copy.replace` one exists on 3.13 only.

- none: a delegation given where its ID is asked is refused
- none: a context given where a correlation ID is asked is refused
- none: nothing is decided by the correlation ID
- crash: a line's fields may be empty (one line in a parameter list of `test_context.py` also stopped every
  test; it now names a field)
- none: every part of a line is said, there is no default
- crash: a delegation has one, two, three or more lines
- crash: `Line` is made by name only
- none: `Delegations` is abstract
- crash: a gate and a context, copied deep, are themselves
- crash: `Context()` ends in Python's own `TypeError`
- crash (3.13): `copy.replace` of a context with nothing changed ends in `TypeError`
- crash: a state can't be set on a gate
- none: no class is built on `Gate`, also beside a second base
- none: the core keeps no current context

The promises about the type checkers are proven by `tools/check.py`, not by these tests.

## The crossing (DEC-026 (2))

In `tests/units/test_context_crossing.py`. Where two are compared, both sides take every example.

| Place or rule | Asked with | Test |
|---|---|---|
| `Line` parts | KEYS, LIKE_KEYS; FIELD_NAMES, LIKE_NAMES, ADDED_ONLY; none to three fields; both reaches | `a_line_takes_every_example` |
| equality of `Line`, `Delegation` | each part with another example | `lines_and_delegations_are_equal_only_to_the_same` |
| `Delegation` parts | IDS; none to three lines; MOMENTS; both | `a_delegation_takes_every_example` |
| `Gate` entries, `own` | none to three, every order, one twice | `a_gate_of_none_to_three_entries` |
| carried IDs, the ID asked and answered | IDS, on both sides | `ids_that_a_context_carries_and_that_storage_is_asked_for` |
| giver named and handed over; service named, signed in, giver | IDS on both sides, both kinds | `giver_and_service_on_both_sides` |
| clock, end of evidence, end of delegation | MOMENTS | `every_moment_on_both_sides` |
| giver's kind and state, withdrawn, lines | both x both x both x one to three | `giver_states_and_lines_in_a_context` |
| `made`, equality of contexts and gates | two gates, each context | `each_gate_and_each_context_on_both_sides` |
| `made`, `memo` | VALUES | `every_value_as_what_is_asked_about` |
| every place that wants the exact class | a namesake | `a_namesake_is_not_taken_for_the_class` |

No list of another type has a place here. The fault tool's "comparison not read" lines are asked:
`answer is None` and `given is None` (`giver_states_and_lines_in_a_context`), `context.origin is
self._mark` (`each_gate_and_each_context_on_both_sides`). Proof: see
[K11a](D-094-actor.md#the-crossing-dec-026-2).

## Right uses inside `gives` (DEC-031)

As for [K11a](D-094-actor.md#right-uses-inside-gives-dec-031). The world of this row takes 0.46 to 0.54 s
with the calls held, over the 0.5 s of a row; no example is cut.

## The shared call check and the signature table (DEC-033)

The files of the row pass `tests/units/calls_inside.py` of 21e17b9, and its `getattr` reads, which it
says it can't see, go through `read`. A property, an operator and another exception than the refusal,
planted one each, are noticed by assertion on 3.12 and 3.13; where a part of an actor or a context can't
be read, about twenty tests also end in that exception, since the check doesn't see a plain part of a
record. The public names and signatures are written by hand from the paper in `tests/units/row_*.py`.
`test_what_the_check_refuses` fails on this branch alone: its sample reads a property that only the
program of `work/once` has; against that program it passes.

## The last repair, by cause (DEC-035)

`tests/units/test_actor_host.py`, `test_context_host.py` and `hostile.py`. Each place where a host is asked
while a call runs, the lookup of its method too, raises each of nine kinds of exception with a secret,
which is in nothing that the caller gets; wrong answers that fail when looked into are refused unread;
each abstract part is left out once; each text is refused when empty; each stored thing is judged the
same in every state. The sealed sample and both earlier blind ones, 126 entries, are all noticed by
assertion on 3.12 and 3.13 (before: 123). The issuer of a verifier is read, unguarded, when the host makes
an entry; the paper promises nothing there, and no test says either way.

## Every text and ID in every near form (D-102)

`tests/units/test_actor_texts.py`, `test_context_texts.py` and `near_texts.py`. Each part of a class and
argument of a public call is read from the module; each must stand in the test's table, so that a new one
fails until it has a rule (tried by adding one to a copy of each module). Every text, ID and key is given
with space, tab, line end and an invisible character before, after and inside it, in another case, full
width, composed and decomposed, empty, and of another class; the answer says refused, different or the
same. One bad line or identity, first, middle or last among good ones, refuses the whole answer. The 226
entries of all samples of K11a and K11b are noticed by assertion on 3.12 and 3.13.

## The review after the last measure (D-102)

**Figures.** The samples are 226 entries for K11a and K11b together: 126 in the sealed sample and the two
earlier blind ones, and 100 in the last measure, 50 for each row. The last measure missed 0 of 50 for K11a
and 1 of 50 for K11b, that one of access (D-102). All 226 are noticed by assertion now, on 3.12 and 3.13.
An independent access review then found that of 101 mistakes of its own that change something 47
passed at `c596018`, 28 of them of access. Its planting scripts hold 107 entries: 53 of them passed there,
100 are noticed at `4459b2f` on 3.12 and 3.13. The 7 that pass: 6 change nothing (a replacement that is
the same text; an f-string without a field; a condition that the order of the checks makes always true,
twice; a trim of a line end that no line can hold; a trim of leading zeros, which keeps different IDs
different), and 1 drops `from None` from the refusal of a stored DocType key, which the paper doesn't
promise.

**The re-review** of `4459b2f` planted 28 new mistakes for each row, and found that 13 of each passed.
These 26 were found by the re-review, not by the row's own tests, which had been called complete. All 26
are noticed by assertion now, on 3.12 and 3.13. Of the other two of its entries that pass, one asks the
directory again after a `KeyboardInterrupt`, for which the paper promises nothing, and one changes the end
of an actor only where the evidence is refused before an actor is made.

**Given up (DEC-035).** No proof that each small mistake of the kinds of the fault tool's extension would
be noticed, and the last measure is easier than the one before, since repeats count. No further sample.

### Each access promise and what decides it

| Promise | Decided by | Crossed |
|---|---|---|
| a line gives only what is stored | text of DocType, action and field names | every text one character away, long ones to 4096, in one of several names |
| no context after an end or a withdrawal | moment, state, reach, fields, number of lines | end × withdrawn × lines (each reach, mixed, 1 to 6, fields or none) × giver × actor × tenant; the actor's end × reach × withdrawn; end long past and far ahead × lines |
| only the named service, for an active person | actor, giver's state and kind | in the same product |
| time is the gate's, in UTC | type and zone of clock and end | each thing that isn't a `datetime` in UTC × reach × withdrawn |
| every entry, line and name is judged, and an actor of no other entry is taken | number, position | 1 to 9, a wrong one at each place |
| nothing is missing that was stored | each part of `Line` and `Delegation` | each left out once |
| a failed part gives no context and says nothing | each built-in exception class, each place | class × place; asked once; nothing returned, printed or logged |
| only the own gate says `made` | which parts two gates share | entries, storage, clock, none, all |

**Not crossed, and why.** Text × state, moment or tenant: a line is judged when it is made, before any of
them is looked at. Order of lines × reach beyond the shapes above. Tenant is only carried (K12a judges it).
More than nine entries, lines or names; two calls on threads; exceptions that aren't an `Exception`.

## The re-review, by cause

### What closes them, by cause (K11b)

| Cause | Covers | Where |
|---|---|---|
| part of an ID read | each of the 128 bits of the delegation's, giver's and service's IDs | `test_context_promises.py` |
| another ID of the question stands for one | the actor's identity, the delegation, tenant, correlation ID, nil and highest ID as service, delegation, giver or giver's subject | `test_context_promises.py` |
| a state read only for small delegations | 1 to 12, 16, 32 and 64 lines of different kinds, 0 to 64 field names, both reaches, every refusal | `test_context_promises.py` |
| `OWN` becomes `ALL` | the reach and names of a line as given, and the very lines in the context | `test_context_promises.py` |
| a foreign sign in a key or name | look-alikes and full width at each place | `test_context_neighbours.py` |
| calls that overlap and show another tenant's data | as for K11a: right calls between every two instructions, a right one and each other between every two lines; two gates that hold other tenants under the same IDs; two moments | `test_context_interleaved.py` |

Not covered: as for K11a; what storage holds under one ID is its own.

## What it must never do (DEC-034)

The lines were written by somebody who didn't know the earlier misses. Each has at least one planted
mistake that does what it forbids, in a copy of `src/`, on 3.12 and 3.13; every one is noticed by an
assertion. 24 lines were held by the tests as they stood at `4459b2f`; line 14 wasn't for one of its two planted mistakes (the nil correlation ID let a refused delegation through), and has a new test.
Planted for this row: 54. A file without a name before `::` stands in `tests/units/`.

| Line | Test that decides it |
|---:|---|
| 1 | `test_context.py::test_r1_no_actor_of_this_gate` |
| 2 | `test_context.py::test_r1_no_actor_of_this_gate` |
| 3 | `test_context.py::test_r2_evidence_that_has_ended` |
| 4 | `test_context.py::test_r2a_answers_that_contradict_themselves` |
| 5 | `test_context.py::test_r2a_answers_that_contradict_themselves` |
| 6 | `test_context.py::test_r2_every_reason` |
| 7 | `test_context.py::test_r2_every_reason` |
| 8 | `test_context_promises.py::test_each_state_end_reach_giver_and_actor_together` |
| 9 | `test_context.py::test_r2_every_reason` |
| 10 | `test_context.py::test_r2_every_reason` |
| 11 | `test_context.py::test_r2_every_reason` |
| 12 | `test_context_paper.py::test_a_delegation_is_handed_over_by_its_id` |
| 13 | `test_context.py::test_r8_a_line`; `test_context.py::test_r8_a_delegation_has_lines` |
| 14 | `test_context_promises.py::test_a_correlation_id_of_any_value_changes_no_answer` (new) |
| 15 | `test_rows.py::test_the_public_names[row_k11b]`; `test_context_paper.py::test_the_core_keeps_no_current_context` |
| 16 | `test_context.py::test_r4_no_part_is_changed`; `test_context.py::test_s7_all_stay_as_they_are` |
| 17 | `test_context.py::test_s8_the_clock_once_and_storage_each_time`; `test_world_context.py::test_every_context_of_the_small_world` (twice when storage holds nothing) |
| 18 | `test_context.py::test_r3_the_first_fault_is_the_one` |
| 19 | `test_context_host.py::test_no_exception_of_a_host_reaches_the_caller` |
| 20 | `test_context.py::test_r8_its_withdrawal`; `test_context.py::test_r8_a_delegation_has_lines`; `test_context.py::test_r8_the_end_of_a_delegation` |
| 21 | `test_context.py::test_r5_whose_context`; `test_world_context.py::test_every_context_of_the_small_world` (the entries as mark) |
| 22 | `test_context.py::test_r5_no_road_of_pickle`; `test_context.py::test_r7_a_context_built_beside_is_not_made`; `test_context.py::test_r7_a_gate_built_beside_does_nothing` |
| 23 | `test_context.py::test_s8_the_clock_once_and_storage_each_time` |
| 24 | `test_world_context.py::test_every_context_of_the_small_world`; `test_context_interleaved.py`; `test_context_states_apart.py`; `test_context_named_person.py` |
| 25 | `test_context.py::test_what_is_shown` |
