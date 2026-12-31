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
