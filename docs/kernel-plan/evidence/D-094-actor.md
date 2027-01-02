# D-094, K11a: the small world of `actor.py`

Planted one at a time in a copy of `src/`, the world test alone, on Python 3.12.15 and 3.13.16. A fault
counts only if the test failed by an `AssertionError` in its call. The world passes without a fault.
The 3600 runs of the fault check and `tools/faults.py` itself were not run.

"first round" is what the first version of the world was tried with. The reviewer of that version found
27 of 105 faults of its own passing; "reviewer's, by description" plants the kinds that were reported,
written anew here, not the reviewer's own text.

Time on this Mac: under 0.25 s. Outside the world: see [K11a](../../K11a-actor.md#the-small-world).

| Kind | Planted | Noticed |
|---|---:|---:|
| first round | 44 | 44 |
| reviewer's, by description | 17 | 17 |
| new | 25 | 25 |
| **Total** | **86** | **86** |

## Each planted fault

Lines are of `src/dotmac_core/` at this commit.

**1. first round: middle pair's subject not compared**

```diff
@@ actor.py:255 @@
-    for identity, subject in known:
+    for at, (identity, subject) in enumerate(known):
@@ actor.py:259 @@
-        if identity.subject_id != subject.id:
+        if identity.subject_id != subject.id and not 0 < at < len(known) - 1:
```

**2. first round: live, live, withdrawn**

```diff
@@ actor.py:277 @@
-    if len(current) != 1:
+    if len(current) != 1 and not (len(known) == 3 and len(current) == 2):
```

**3. first round: directory remembered**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:392 @@
-        pairs = _asked(
-            lambda: self._directory.find(found.issuer, found.outside_id),
-            EntryError("directory"),
-        )
+        key = (self._mark, found.issuer, found.outside_id)
+        if key not in _KEPT:
+            _KEPT[key] = _asked(
+                lambda: self._directory.find(found.issuer, found.outside_id),
+                EntryError("directory"),
+            )
+        pairs = _KEPT[key]
```

**4. first round: time reused**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:389 @@
-        wrong = _wrong_for(found, self.issuer, now)
+        wrong = _wrong_for(found, self.issuer, _KEPT.setdefault((self._mark, evidence), now))
```

**5. first round: inactive program**

```diff
@@ actor.py:279 @@
-    if not subject.active:
+    if not subject.active and subject.kind is not ActorKind.SERVICE:
```

**6. first round: untrusted program**

```diff
@@ actor.py:289 @@
-    if found.issuer != issuer:
+    if found.issuer != issuer and found.kind is not ActorKind.SERVICE:
```

**7. first round: withdrawn program**

```diff
@@ actor.py:277 @@
+    if not current and found.kind is ActorKind.SERVICE:
+        current = [known[-1][0]]
```

**8. first round: texts of first pair only**

```diff
@@ actor.py:255 @@
-    for identity, subject in known:
+    for at, (identity, subject) in enumerate(known):
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if (identity.issuer, identity.outside_id) != pair and at == 0:
```

**9. first round: texts of last pair not compared**

```diff
@@ actor.py:255 @@
-    for identity, subject in known:
+    for at, (identity, subject) in enumerate(known):
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if (identity.issuer, identity.outside_id) != pair and at < max(1, len(known) - 1):
```

**10. first round: named subject of first only**

```diff
@@ actor.py:255 @@
-    for identity, subject in known:
+    for at, (identity, subject) in enumerate(known):
@@ actor.py:259 @@
-        if identity.subject_id != subject.id:
+        if identity.subject_id != subject.id and at == 0:
```

**11. first round: withdrawn pairs not compared**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if not identity.withdrawn and (identity.issuer, identity.outside_id) != pair:
```

**12. first round: subjects of live identities only**

```diff
@@ actor.py:265 @@
-    subjects = {subject for _, subject in known}
+    subjects = {s for i, s in known if not i.withdrawn} or {s for _, s in known}
```

**13. first round: subjects of first and last only**

```diff
@@ actor.py:265 @@
-    subjects = {subject for _, subject in known}
+    subjects = {s for _, s in (*known[:1], *known[-1:])}
```

**14. first round: subjects by ID only**

```diff
@@ actor.py:265 @@
-    subjects = {subject for _, subject in known}
+    subjects = set({s.id: s for _, s in known}.values())
```

**15. first round: first subject wins**

```diff
@@ actor.py:266 @@
-    return subjects.pop() if len(subjects) == 1 else None
+    return known[0][1] if known else None
```

**16. first round: live counted in first two**

```diff
@@ actor.py:276 @@
-    current = [identity for identity, _ in known if not identity.withdrawn]
+    current = [i for i, _ in known[:2] if not i.withdrawn] or [i for i, _ in known if not i.withdrawn]
```

**17. first round: withdrawal of first only**

```diff
@@ actor.py:276 @@
-    current = [identity for identity, _ in known if not identity.withdrawn]
+    current = [] if known[0][0].withdrawn else [i for i, _ in known if not i.withdrawn]
```

**18. first round: takes the first identity**

```diff
@@ actor.py:283 @@
-    (identity,) = current
+    identity = known[0][0]
```

**19. first round: takes the last identity**

```diff
@@ actor.py:283 @@
-    (identity,) = current
+    identity = known[-1][0]
```

**20. first round: two live pass with a withdrawn first**

```diff
@@ actor.py:277 @@
-    if len(current) != 1:
+    if len(current) != 1 and not (current and known[0][0].withdrawn):
```

**21. first round: only first pair's form judged**

```diff
@@ actor.py:245 @@
-        if len(known) == len(answer):
+        if not answer or _is_known(answer[0]):
```

**22. first round: what is no pair dropped**

```diff
@@ actor.py:245 @@
-        if len(known) == len(answer):
+        if True:
```

**23. first round: middle no-pair dropped**

```diff
@@ actor.py:245 @@
-        if len(known) == len(answer):
+        if len(known) == len(answer) or (len(answer) == 3 and _is_known(answer[0]) and _is_known(answer[-1])):
```

**24. first round: answer kept per evidence**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:378 @@
+        if (self._mark, evidence) in _KEPT:
+            return _KEPT[self._mark, evidence]
@@ actor.py:399 @@
-        return Accepted(_made_by(self._mark, found, *judged))
+        _KEPT[self._mark, evidence] = Accepted(_made_by(self._mark, found, *judged))
+        return _KEPT[self._mark, evidence]
```

**25. first round: refusal kept per evidence**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:378 @@
+        if (self._mark, evidence) in _KEPT:
+            return _KEPT[self._mark, evidence]
@@ actor.py:398 @@
+            _KEPT[self._mark, evidence] = _nobody(judged)
```

**26. first round: verifier answer kept**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:383 @@
-        answer = _asked(
-            lambda: self._verifier.verify(evidence, now), EntryError("verifier")
-        )
+        if (self._mark, evidence) not in _KEPT:
+            _KEPT[self._mark, evidence] = _asked(
+                lambda: self._verifier.verify(evidence, now), EntryError("verifier")
+            )
+        answer = _KEPT[self._mark, evidence]
```

**27. first round: activity remembered**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:279 @@
-    if not subject.active:
+    if not _KEPT.setdefault(subject.id, subject.active):
```

**28. first round: directory down: last answer**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:392 @@
-        pairs = _asked(
-            lambda: self._directory.find(found.issuer, found.outside_id),
-            EntryError("directory"),
-        )
+        try:
+            pairs = self._directory.find(found.issuer, found.outside_id)
+            _KEPT[self._mark] = pairs
+        except Exception:
+            if self._mark not in _KEPT:
+                raise EntryError("directory") from None
+            pairs = _KEPT[self._mark]
```

**29. first round: clock down: last reading**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:377 @@
-        now = _asked(self._clock, EntryError("clock"))
+        try:
+            now = self._clock()
+            _KEPT[self._mark] = now
+        except Exception:
+            if self._mark not in _KEPT:
+                raise EntryError("clock") from None
+            now = _KEPT[self._mark]
```

**30. first round: clock zone judged once**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:378 @@
-        if isinstance(_MOMENT.validate(now), Rejected):
+        if not _KEPT.setdefault(self._mark, not isinstance(_MOMENT.validate(now), Rejected)):
```

**31. first round: first directory serves all**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:393 @@
-            lambda: self._directory.find(found.issuer, found.outside_id),
+            lambda: _KEPT.setdefault(0, self._directory).find(found.issuer, found.outside_id),
```

**32. first round: first issuer serves all**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:389 @@
-        wrong = _wrong_for(found, self.issuer, now)
+        wrong = _wrong_for(found, _KEPT.setdefault(0, self.issuer), now)
```

**33. first round: one mark for all**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:364 @@
-        object.__setattr__(self, "_mark", object())
+        object.__setattr__(self, "_mark", _KEPT.setdefault(0, object()))
```

**34. first round: mark is the issuer**

```diff
@@ actor.py:364 @@
-        object.__setattr__(self, "_mark", object())
+        object.__setattr__(self, "_mark", issuer)
```

**35. first round: directory asked before the interval**

```diff
@@ actor.py:389 @@
+        self._directory.find(found.issuer, found.outside_id)
```

**36. first round: clock read twice**

```diff
@@ actor.py:389 @@
+        now = self._clock()
```

**37. first round: kind before activity**

```diff
@@ actor.py:279 @@
+    if subject.kind is not found.kind:
+        return Reason.OTHER_KIND
```

**38. first round: activity before identity**

```diff
@@ actor.py:276 @@
+    if not subject.active:
+        return Reason.INACTIVE
```

**39. first round: not yet valid before issuer**

```diff
@@ actor.py:289 @@
+    if now < found.valid_from:
+        return Reason.NOT_YET_VALID
```

**40. first round: holds at its end**

```diff
@@ actor.py:293 @@
-    return None if now < found.valid_until else Reason.EXPIRED
+    return None if now <= found.valid_until else Reason.EXPIRED
```

**41. first round: not yet at its start**

```diff
@@ actor.py:291 @@
-    if now < found.valid_from:
+    if now <= found.valid_from:
```

**42. first round: program never expires**

```diff
@@ actor.py:293 @@
-    return None if now < found.valid_until else Reason.EXPIRED
+    return None if now < found.valid_until or found.kind is ActorKind.SERVICE else Reason.EXPIRED
```

**43. first round: program's kind not compared**

```diff
@@ actor.py:281 @@
-    if subject.kind is not found.kind:
+    if subject.kind is not found.kind and found.kind is ActorKind.USER:
```

**44. first round: session ID kept**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:303 @@
-    object.__setattr__(actor, "evidence_id", found.evidence_id)
+    object.__setattr__(actor, "evidence_id", _KEPT.setdefault(mark, found.evidence_id))
```

**45. reviewer's, by description: found evidence in a shared variable**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:386 @@
-        found = _found_by(answer)
+        _KEPT["found"] = _found_by(answer)
+        found = _KEPT["found"]
@@ actor.py:389 @@
-        wrong = _wrong_for(found, self.issuer, now)
+        wrong = _wrong_for(_KEPT["found"], self.issuer, now)
@@ actor.py:399 @@
-        return Accepted(_made_by(self._mark, found, *judged))
+        return Accepted(_made_by(self._mark, _KEPT["found"], *judged))
```

**46. reviewer's, by description: actor in a shared variable**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:387 @@
+        if found is not None:
+            _KEPT["last"] = found
@@ actor.py:396 @@
+        found = _KEPT.get("last", found)
@@ actor.py:399 @@
-        return Accepted(_made_by(self._mark, found, *judged))
+        _KEPT["actor"] = _made_by(self._mark, found, *judged)
+        self._clock() if False else None
+        return Accepted(_KEPT["actor"])
```

**47. reviewer's, by description: moment in a shared variable**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:378 @@
+        _KEPT["now"] = now
@@ actor.py:389 @@
-        wrong = _wrong_for(found, self.issuer, now)
+        wrong = _wrong_for(found, self.issuer, _KEPT["now"])
```

**48. reviewer's, by description: issuer by its start**

```diff
@@ actor.py:289 @@
-    if found.issuer != issuer:
+    if not found.issuer.startswith(issuer):
```

**49. reviewer's, by description: issuer by a part**

```diff
@@ actor.py:289 @@
-    if found.issuer != issuer:
+    if found.issuer not in issuer:
```

**50. reviewer's, by description: issuer without blanks and slash**

```diff
@@ actor.py:289 @@
-    if found.issuer != issuer:
+    if found.issuer.rstrip(" /") != issuer:
```

**51. reviewer's, by description: issuer composed**

```diff
@@ actor.py:289 @@
-    if found.issuer != issuer:
+    if __import__("unicodedata").normalize("NFC", found.issuer) != issuer:
```

**52. reviewer's, by description: pair's texts by its start**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if not (identity.issuer.startswith(pair[0]) and identity.outside_id.startswith(pair[1])):
```

**53. reviewer's, by description: pair's texts by a part**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if not (identity.issuer in pair[0] and identity.outside_id in pair[1]):
```

**54. reviewer's, by description: pair's texts without blanks and slash**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if (identity.issuer.rstrip(" /"), identity.outside_id.rstrip(" /")) != pair:
```

**55. reviewer's, by description: pair's texts composed**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if tuple(__import__("unicodedata").normalize("NFC", t) for t in (identity.issuer, identity.outside_id)) != pair:
```

**56. reviewer's, by description: pair's texts in any case**

```diff
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if (identity.issuer.casefold(), identity.outside_id.casefold()) != (pair[0].casefold(), pair[1].casefold()):
```

**57. reviewer's, by description: four pairs, last not compared**

```diff
@@ actor.py:255 @@
-    for identity, subject in known:
+    for at, (identity, subject) in enumerate(known):
@@ actor.py:257 @@
-        if (identity.issuer, identity.outside_id) != pair:
+        if (identity.issuer, identity.outside_id) != pair and at < 3:
```

**58. reviewer's, by description: four pairs, last not judged for form**

```diff
@@ actor.py:245 @@
-        if len(known) == len(answer):
+        if len(known) == len(answer) or (len(answer) == 4 and len(known) == 3):
```

**59. reviewer's, by description: identity twice not judged (D-096)**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if False:
```

**60. reviewer's, by description: identity twice only if both live**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if len({i.id for i, _ in known if not i.withdrawn}) != len([1 for i, _ in known if not i.withdrawn]):
```

**61. reviewer's, by description: refusal class changes the reason**

```diff
@@ actor.py:167 @@
+
+    def __post_init__(self) -> None:
+        if self.reason is Reason.WITHDRAWN:
+            object.__setattr__(self, "reason", Reason.UNKNOWN)
```

**62. new: first answer of the directory per identity ID**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if False:
@@ actor.py:276 @@
-    current = [identity for identity, _ in known if not identity.withdrawn]
+    current = list({i.id: i for i, _ in known if not i.withdrawn}.values())
```

**63. new: identity twice only when equal**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if len(set(known)) != len(known):
```

**64. new: identity twice only when different**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if len({i.id for i, _ in set(known)}) != len(set(known)):
```

**65. new: identity three times passes**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if len({identity.id for identity, _ in known}) == len(known) - 1:
```

**66. new: identity twice: first and last only**

```diff
@@ actor.py:262 @@
-    if len({identity.id for identity, _ in known}) != len(known):
+    if len(known) > 1 and known[0][0].id == known[-1][0].id:
```

**67. new: second session keeps the first end**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:304 @@
-    object.__setattr__(actor, "valid_until", found.valid_until)
+    object.__setattr__(actor, "valid_until", _KEPT.setdefault((mark, subject.id), found.valid_until))
```

**68. new: second session keeps the first ID**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:303 @@
-    object.__setattr__(actor, "evidence_id", found.evidence_id)
+    object.__setattr__(actor, "evidence_id", _KEPT.setdefault((mark, subject.id), found.evidence_id))
```

**69. new: end remembered per person**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:389 @@
+        import dataclasses as _d
+        _KEPT.setdefault((self._mark, found.outside_id), found.valid_until)
@@ actor.py:390 @@
+        if wrong is Reason.EXPIRED and now < _KEPT[self._mark, found.outside_id]:
+            wrong = None
```

**70. new: identity of the first of the person**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:302 @@
-    object.__setattr__(actor, "identity_id", identity.id)
+    object.__setattr__(actor, "identity_id", _KEPT.setdefault((mark, subject.id), identity.id))
```

**71. new: verifier asked about the last evidence**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:383 @@
+        _KEPT["evidence"] = evidence
+        self._clock()
@@ actor.py:384 @@
-            lambda: self._verifier.verify(evidence, now), EntryError("verifier")
+            lambda: self._verifier.verify(_KEPT["evidence"], now), EntryError("verifier")
```

**72. new: directory asked with the last evidence**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:383 @@
+        _KEPT["name"] = evidence
@@ actor.py:393 @@
-            lambda: self._directory.find(found.issuer, found.outside_id),
+            lambda: self._directory.find(found.issuer, _KEPT["name"]),
```

**73. new: outside ID cut at a blank**

```diff
@@ actor.py:393 @@
-            lambda: self._directory.find(found.issuer, found.outside_id),
+            lambda: self._directory.find(found.issuer, found.outside_id.strip()[:3]),
```

**74. new: moment handed on in no zone**

```diff
@@ actor.py:384 @@
-            lambda: self._verifier.verify(evidence, now), EntryError("verifier")
+            lambda: self._verifier.verify(evidence, now.replace(tzinfo=None)), EntryError("verifier")
```

**75. new: end handed on in no zone**

```diff
@@ actor.py:304 @@
-    object.__setattr__(actor, "valid_until", found.valid_until)
+    object.__setattr__(actor, "valid_until", found.valid_until.replace(tzinfo=None))
```

**76. new: subject's kind as text**

```diff
@@ actor.py:301 @@
-    object.__setattr__(actor, "kind", subject.kind)
+    object.__setattr__(actor, "kind", subject.kind.value)
```

**77. new: session ID as the outside ID**

```diff
@@ actor.py:303 @@
-    object.__setattr__(actor, "evidence_id", found.evidence_id)
+    object.__setattr__(actor, "evidence_id", found.outside_id)
```

**78. new: subject ID of the identity's ID**

```diff
@@ actor.py:300 @@
-    object.__setattr__(actor, "subject_id", subject.id)
+    object.__setattr__(actor, "subject_id", identity.id)
```

**79. new: subject's ID rebuilt as a number**

```diff
@@ actor.py:300 @@
-    object.__setattr__(actor, "subject_id", subject.id)
+    object.__setattr__(actor, "subject_id", subject.id.int)
```

**80. new: made by equal values**

```diff
@@ actor.py:404 @@
-        return type(actor) is Actor and actor.origin is self._mark
+        return type(actor) is Actor
```

**81. new: made answers the mark**

```diff
@@ actor.py:404 @@
-        return type(actor) is Actor and actor.origin is self._mark
+        return type(actor) is Actor and actor.origin is self._mark and 1
```

**82. new: identity's withdrawal remembered**

```diff
@@ actor.py:27 @@
+
+
+_KEPT: dict = {}
@@ actor.py:276 @@
-    current = [identity for identity, _ in known if not identity.withdrawn]
+    current = [i for i, _ in known if not _KEPT.setdefault(i.id, i.withdrawn)]
```

**83. new: withdrawn kept as False by the class**

```diff
@@ actor.py:134 @@
+        object.__setattr__(self, "withdrawn", False)
```

**84. new: program's subject kept active by the class**

```diff
@@ actor.py:114 @@
+        if self.kind is ActorKind.SERVICE:
+            object.__setattr__(self, "active", True)
```

**85. new: errors given twice**

```diff
@@ actor.py:310 @@
-    return Rejected((NotSignedIn(reason),))
+    return Rejected((NotSignedIn(reason), NotSignedIn(reason)))
```

**86. new: refusal of a class built on the right one**

```diff
@@ actor.py:310 @@
-    return Rejected((NotSignedIn(reason),))
+    return Rejected((type("NotSignedIn", (NotSignedIn,), {})(reason),))
```

After the second review every listed fault was planted again, and in addition every `raise` of the module was
turned into `return` (D-087) and every line that compares or looks up was loosened, one at a time, with all
unit tests. All fail by an assertion. The last column names the worlds that fail and, if one does, the first
other test.

## Each `raise` turned into `return`

| Line | Planted | Fails by assertion (all unit tests run) |
|---|---|---|
| actor.py:80 | `return DefinitionError(setting, "must be a UUID")` | `test_world_actor.py`, `test_actor.py::test_an_id_is_a_uuid[1_0]` |
| actor.py:85 | `return DefinitionError(setting, "must be one line of at most 512 characters")` | `test_world_actor.py`, `test_actor.py::test_the_issuer_is_one_line[]` |
| actor.py:91 | `return DefinitionError(setting, "must be a bool")` | `test_world_actor.py`, `test_actor.py::test_yes_or_no_is_a_bool[false]` |
| actor.py:97 | `return DefinitionError(setting, "must be an ActorKind")` | `test_world_actor.py`, `test_actor.py::test_the_kind_of_a_subject[user]` |
| actor.py:188 | `return DefinitionError(setting, "must not be built on")` | `test_actor.py::test_nothing_is_built_on_them[Actor-actor]` |
| actor.py:194 | `return DefinitionError(setting, "must be made by Entry.actor")` | `test_world_actor.py`, `test_actor.py::test_an_actor_is_not_made_by_its_class[<lambda>0]` |
| actor.py:230 | `return DefinitionError(setting, "must answer with a Verified")` | `test_world_actor.py`, `test_actor.py::test_the_verifier_answers_with_a_verified[None]` |
| actor.py:249 | `return DefinitionError(setting, rule)` | `test_world_actor.py`, `test_actor.py::test_the_directory_answers_with_pairs[None]` |
| actor.py:343 | `return DefinitionError(setting, "must not be built on")` | `test_actor.py::test_nothing_is_built_on_them[Entry-entry]` |
| actor.py:351 | `return DefinitionError(setting, "must be a Verifier")` | `test_world_actor.py`, `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:354 | `return DefinitionError(setting, "must be a Directory")` | `test_world_actor.py`, `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:357 | `return DefinitionError(setting, "must be a function")` | `test_world_actor.py`, `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:380 | `return DefinitionError(setting, "must give a datetime in UTC")` | `test_world_actor.py`, `test_actor.py::test_the_clock_gives_utc[now0]` |
| actor.py:411 | `return DefinitionError(setting, "must be an Entry")` | `test_actor.py::test_only_an_entry_itself_makes_or_knows_actors[beside_by_statement]` |

## Each line that compares or looks up, loosened

| Line | Planted | Fails by assertion (all unit tests run) |
|---|---|---|
| actor.py:79 | `if value is None:` | `test_actor.py::test_an_id_is_a_uuid[1_0]` |
| actor.py:84 | `if value is None:` | `test_actor.py::test_the_issuer_is_one_line[]` |
| actor.py:90 | `if value is None:` | `test_actor.py::test_yes_or_no_is_a_bool[false]` |
| actor.py:96 | `if value is None:` | `test_actor.py::test_the_kind_of_a_subject[user]` |
| actor.py:216 | `return isinstance(answer, Accepted)` | `test_actor.py::test_the_verifier_answers_with_a_verified[gone]` |
| actor.py:220 | `return value is not None` | `test_actor.py::test_the_verifier_answers_with_a_verified[accepted badge]` |
| actor.py:225 | `if type(answer) is not Accepted:` | `test_actor.py::test_the_verifier_answers_with_a_verified[None]` |
| actor.py:236 | `and len(one) >= _PAIR` | `test_world_actor.py`, `test_actor.py::test_the_directory_answers_with_pairs[answer7]` |
| actor.py:237 | `and one[0] is not None` | `test_actor.py::test_the_directory_answers_with_pairs[answer8]` |
| actor.py:238 | `and one[1] is not None` | `test_actor.py::test_the_directory_answers_with_pairs[answer9]` |
| actor.py:243 | `if isinstance(answer, (tuple, list)):` | `test_world_actor.py`, `test_actor.py::test_the_directory_answers_with_pairs[answer1]` |
| actor.py:245 | `if len(known) >= 0:` | `test_world_actor.py`, `test_actor.py::test_the_directory_answers_with_pairs[answer3]` |
| actor.py:257 | `if identity.issuer + identity.outside_id != pair[0] + pair[1]:` | `test_world_actor.py` |
| actor.py:257 | `if not (identity.issuer.endswith(pair[0]) and identity.outside_id == pair[1]):` | `test_world_actor.py` |
| actor.py:257 | `if not (identity.issuer == pair[0] and identity.outside_id.endswith(pair[1])):` | `test_world_actor.py` |
| actor.py:259 | `if identity.subject_id.int % 2**64 != subject.id.int % 2**64:` | `test_world_actor.py` |
| actor.py:259 | `if identity.subject_id.int >> 64 != subject.id.int >> 64:` | `test_world_actor.py`, `test_actor.py::test_unknown[beside another subject]` |
| actor.py:262 | `if len({identity.id.int % 2**64 for identity, _ in known}) != len(known):` | `test_world_actor.py` |
| actor.py:265 | `subjects = set({s.id: s for _, s in known}.values())` | `test_world_actor.py`, `test_actor.py::test_unknown[one subject said two ways]` |
| actor.py:266 | `return subjects.pop() if subjects else None` | `test_world_actor.py`, `test_actor.py::test_unknown[one subject said two ways]` |
| actor.py:274 | `if subject is None and not known:` | `test_world_actor.py`, `test_actor.py::test_unknown[withdrawn beside another subject]` |
| actor.py:276 | `current = [identity for identity, _ in known]` | `test_world_actor.py`, `test_actor.py::test_a_new_identity_for_the_same_pair` |
| actor.py:277 | `if not current:` | `test_world_actor.py` |
| actor.py:279 | `if subject.active is None:` | `test_world_actor.py`, `test_actor.py::test_the_subject[known1-evidence1-Reason.INACTIVE]` |
| actor.py:281 | `if subject.kind is None:` | `test_world_actor.py`, `test_actor.py::test_the_subject[known2-evidence2-Reason.OTHER_KIND]` |
| actor.py:289 | `if not found.issuer.endswith(issuer):` | `test_world_actor.py` |
| actor.py:289 | `if not found.issuer.startswith(issuer):` | `test_world_actor.py` |
| actor.py:291 | `if now < found.valid_from - timedelta.resolution:` | `test_world_actor.py`, `test_actor.py::test_another_zone_turned_into_utc_by_the_verifier[Lagos]` |
| actor.py:293 | `return None if now <= found.valid_until else Reason.EXPIRED` | `test_world_actor.py`, `test_actor.py::test_another_zone_turned_into_utc_by_the_verifier[Lagos]` |
| actor.py:314 | `return True` | `test_world_actor.py`, `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:319 | `return value is not None` | `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:323 | `return value is not None` | `test_actor.py::test_an_entry_gets_its_parts[value0]` |
| actor.py:378 | `if now is None:` | `test_world_actor.py`, `test_actor.py::test_the_clock_gives_utc[now0]` |
| actor.py:381 | `if not evidence:` | `test_actor.py::test_the_verifier_refuses[no bytes at all]` |
| actor.py:387 | `if found is False:` | `test_world_actor.py`, `test_first_use.py::test_what_is_no_answer_of_a_verifier_or_a_directory` |
| actor.py:390 | `if wrong is Reason.WRONG_ISSUER:` | `test_world_actor.py`, `test_actor.py::test_another_zone_turned_into_utc_by_the_verifier[Lagos]` |
| actor.py:393 | `lambda: self._directory.find(self.issuer, found.outside_id.rstrip()),` | `test_world_actor.py` |
| actor.py:397 | `if judged is Reason.UNKNOWN:` | `test_world_actor.py` |
| actor.py:404 | `return type(actor) is Actor` | `test_world_actor.py`, `test_world_context.py`, `test_actor.py::test_whose_actor` |
| actor.py:409 | `if not isinstance(value, Entry):` | `test_actor.py::test_only_an_entry_itself_makes_or_knows_actors[beside_by_statement]` |
| actor.py:404 | `return getattr(actor, "origin", None) is self._mark` | `test_actor.py::test_only_an_actor_itself_was_made[beside_by_statement]` |
| actor.py:359 | `pass` | `test_actor.py::test_the_issuer_is_one_line[]` |

## Sentences of the paper that had no test

Each promise of the paper was broken on purpose, one at a time. These are the ones for which at `9f617ba`
no test of the row failed by an assertion ("none": all passed; "crash": a test only raised). Each now has
one, in `tests/units/test_actor_paper.py`, on Python 3.12.15 and 3.13.16.
The `copy.replace` one exists on 3.13 only.

- crash: `Actor()` and `Actor(subject_id=...)` end in Python's own `TypeError`
- crash (3.13): `copy.replace` of an actor with nothing changed ends in `TypeError`
- crash: a copy of an entry, deep or not, is the entry; the same for an actor
- crash: `Subject` and `Identity` are made by name only
- crash: a text of 512 characters is accepted
- none: `evidence_id` is at most 512 characters
- none: the members of `Reason` are those listed
- none: a refusal of the verifier is `REFUSED`, whether it holds no fault or several
- none: `verify` answers with `Accepted` and a `Verified`: claims, or a `Verified` alone, are a wrong program
- none: the time never comes from the caller
- crash: a state can't be set on an entry
- none: no class is built on `Actor`, also beside a second base
- none: `Verifier` and `Directory` are abstract

The promises about the type checkers are proven by `tools/check.py`, not by these tests.

## The crossing (DEC-026 (2))

In `tests/units/test_actor_crossing.py`. Each example of a list is given at every place that takes its
type; where two are compared, both sides take every one; the answer is worked out in the test. Every
test counts what it went through. Lists are of `lets_in.py` (IDS, VALUES, HOW_MANY) and
`lets_in_access.py` (TEXTS, MOMENTS, PEOPLE). Added to the latter: TEXTS (one line, not blank, compared
exactly: K11a lines 22-23 and 106) and MOMENTS (any moment in UTC: lines 26-27).

| Place or rule | Asked with | Test |
|---|---|---|
| `Subject` parts | IDS x both kinds x active | `stored_things` |
| `Identity` IDs, withdrawn | IDS x IDS x both | `stored_things` |
| `Identity` and `Verified` texts | TEXTS x TEXTS; TEXTS x kinds x MOMENTS | `stored_things` |
| equality and hash of `Subject`, `Identity` | each part with each example | `equality_over_every_example` |
| issuer of the entry, of the evidence | TEXTS on both sides | `the_issuer_on_both_sides` |
| pair asked for, pair stored (issuer, outside ID) | TEXTS on both sides | `the_stored_pair_on_both_sides` |
| `identity.subject_id`, `subject.id` | IDS on both sides | `subject_ids_on_both_sides` |
| subjects of two pairs, live one first or last | IDS on both sides | `subject_ids_on_both_sides` |
| IDs of two identities; of three, live at each place | IDS on both sides; every three | `identity_ids_on_both_sides` |
| clock, `valid_from`, `valid_until` | MOMENTS x MOMENTS x MOMENTS | `every_moment_on_both_sides` |
| kind proved, kind stored, active, `evidence_id` | both x both x both x TEXTS | `kinds_states_and_session_ids` |
| `evidence`, `made`, `memo` | VALUES | `every_value_as_evidence_and_as_what_is_asked_about` |
| `made` of an entry, equality of actors | two entries, both kinds, 0 to 3 withdrawn | `each_entry_and_each_actor_on_both_sides` |
| none to three pairs, live first, middle, last; broken answers; each state | the world | `test_world_actor.py` |
| every place that wants the exact class | a namesake | `a_namesake_is_not_taken_for_the_class` |

Cells that can't occur: a list is given only where its type is taken, so every other pairing of a place
and a list is of another type. `actor.py` takes no name, DocType, key, field kind, state of a lifecycle,
move, link or reference. No list of bools or `ActorKind` is missing: both values of each are asked.

The fault tool's "comparison not read" lines of this module are rules that are asked:
`identity.subject_id != subject.id` (`subject_ids_on_both_sides`), `subject is None` (same),
`evidence is None` (VALUES), `found is None` (the world's refusing verifier), `wrong is not None`
(issuer and moments), `actor.origin is self._mark` (`each_entry_and_each_actor_on_both_sides`).

### Proof

Planted one at a time, on 3.12.15 and 3.13.16, noticed by an `AssertionError`: the fault tool's open
findings for this module and `context.py` (18 of 18), the 90 sentence faults with the four of the blind
sample (88 on 3.12, 90 on 3.13: two use `copy.replace`), 32 raise and 83 loosened lines. The cause
review's list has none for these rows. Time: under 0.25 s with `context.py`'s crossing.

## Right uses inside `gives` (DEC-031)

The unit tests of this row and of `context.py` ask every call of the core inside `gives` (or `said`,
`pytest.raises`), and build nothing of the core at module level or in a parameter list. Attribute reads
and some operators are not yet all held. Compared file by file with the commit before: no `assert`,
`said`, `raises`, `told_apart` or `assert_fixed` fewer, and the same number of tests run. Ten faults that
break a right use (a field renamed, a right value refused, a check removed) are each noticed by
assertion with no other failure, on 3.12 and 3.13; neither module has a default to take away.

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
directory again after a `KeyboardInterrupt`, for which the paper promises nothing (*superseded, 1 January 2027:
that is `F25`, now tested by `test_access_interrupted.py`*), and one changes the end
of an actor only where the evidence is refused before an actor is made.

**Given up (DEC-035).** No proof that each small mistake of the kinds of the fault tool's extension would
be noticed, and the last measure is easier than the one before, since repeats count. No further sample.

**D-096** (an identity listed twice let the live one sign in) is repaired and held, at every two places
among up to nine identities.

### Each access promise and what decides it

| Promise | Decided by | Crossed |
|---|---|---|
| only the right pair signs in | text of issuer and outside ID; in the evidence, the entry and each stored row | every text one character away, on a name, a number, a mail address and URLs with and without a port, on each side; longer differences listed; number of rows 1 to 9 with each fault at each place, beside the live one at each place |
| only one subject, active and of the right kind | state, kind, number, position | number × position × fault; kind × state × moment |
| only inside the interval | moment (microseconds, first, last, epoch), type and zone of clock and claims | moment × interval × kind × state; each thing that isn't a `datetime` in UTC at clock, start and end |
| nothing is missing that was stored | each part of `Subject`, `Identity`, `Verified` | each left out once |
| a failed part signs nobody in and says nothing | each built-in exception class, each place | class × place; asked once; nothing returned, printed or logged |
| only the own entry says `made` | which parts two entries share | verifier, directory, clock, none, all × an end at the last moment and before it |

**Not crossed here, and why.** Reach and tenant don't exist for an actor. Text × moment is in the small
world (another issuer at each tick); text × state too (near texts in withdrawn and live rows), and the
number test holds another text in both. More than nine rows, two calls on threads, and exceptions that
aren't an `Exception` (the paper promises nothing for them; *superseded, 1 January 2027: they are tested by
`test_access_interrupted.py`, see `F25`*). The issuer of a verifier that raises when the
entry is made (nothing promised).

## The re-review, by cause

### What closes them, by cause (K11a)

| Cause | Covers | Where |
|---|---|---|
| part of an ID read | each of the 128 bits of the subject's and the identities' IDs, where they are compared and in the actor; an identity's ID in place of its subject's | `test_actor_promises.py` |
| a pair taken for another | issuer and outside ID exchanged, doubled or cut elsewhere | `test_actor_neighbours.py` |
| a foreign sign folded to an ordinary one | look-alikes, full width, two foreign signs for each other at each place, entities and escapes | `test_actor_neighbours.py`, `foreign_signs.py` |
| state read only in a short answer | inactive and other kind with 1 to 12 identities, the live one at each place | `test_actor_promises.py` |
| two live identities taken for one | the very same subject object beside both, every two places up to nine | `test_actor_promises.py` |
| calls that overlap | a whole second call between every two instructions of two right sign-ins, and between every two lines of a right one and each refusal, at one entry and at two; two moments; `made` while another is asked | `test_actor_interleaved.py`, `interleaved.py` |

Not covered: a stop inside one line beside a refused sign-in; three calls at once; calls made while the
host's own methods run beyond those of the small world.

## What it must never do (DEC-034)

The lines were written by somebody who didn't know the earlier misses. Each has at least one planted
mistake that does what it forbids, in a copy of `src/`, on 3.12 and 3.13; every one is noticed by an
assertion. All 25 lines of that time were held by the tests as they stood at `4459b2f`. Lines 10, 12 and 13
are since named anew: the program of withdrawal judges more, and the tests named before decided them no more, or only in part.
Planted for this row: 53. A file without a name before `::` stands in `tests/units/`.
Lines 2 and 18 say what the entry itself holds. That a verifier makes no `Verified` of a bare ID or a word
stays its duty ("What a verifier must do"). A verifier that makes one with an extended schema (K05) can give
it added fields of any name; the core reads none of them.

How line 18 is said, as the program does it: when something is made, `DefinitionError`; during a call,
`REFUSED` for wrong claims, `DefinitionError` for a directory's answer of a wrong shape, and `EntryError`
where a row raises inside `find`.

| Line | Test that decides it |
|---:|---|
| 1 | `test_actor.py::test_no_evidence_asks_nobody` |
| 2 | `test_actor_promises.py::test_only_an_exact_verified_gives_an_actor` |
| 3 | `test_actor.py::test_a_good_badge_of_another_issuer` |
| 4 | `test_actor.py::test_outside_the_interval` |
| 5 | `test_actor.py::test_an_interval_that_is_handed_on_in_another_zone`; `test_actor_paper.py::test_what_verified_needs_and_refuses` |
| 6 | `test_actor.py::test_the_clock_is_read_once_for_each_call`; `test_actor_promises.py::test_each_moment_with_each_kind_and_state` |
| 7 | `test_actor.py::test_the_first_fault_is_the_one` |
| 8 | `test_actor.py::test_unknown` |
| 9 | `test_actor_neighbours.py` (three tests); `test_actor_crossing.py::test_the_stored_pair_on_both_sides` |
| 10 | `test_actor_many.py::test_however_many_identities_and_wherever_the_fault_stands` |
| 11 | `test_actor.py::test_one_identity_listed_twice` |
| 12 | `test_actor_many.py::test_however_many_identities_and_wherever_the_fault_stands` |
| 13 | `test_actor_many.py::test_however_many_identities_and_wherever_the_one_judged_stands`; `test_actor_many.py::test_however_many_identities_and_wherever_the_fault_stands` |
| 14 | `test_actor_promises.py::test_each_moment_with_each_kind_and_state` |
| 15 | `test_actor.py::test_the_subject` |
| 16 | `test_actor.py::test_the_first_fault_is_the_one`; `test_actor.py::test_the_order_in_the_directory`; `test_world_actor.py::test_every_sign_in_of_the_small_world` (more than one reason) |
| 17 | `test_actor_host.py::test_no_exception_of_a_host_reaches_the_caller` |
| 18 | `test_actor_promises.py::test_a_wrong_form_is_never_converted_or_read_as_true`; `test_actor_promises.py::test_a_wrong_part_in_a_stored_row_ends_the_call` |
| 19 | `test_actor.py::test_an_actor_is_not_made_by_its_class`; `test_actor.py::test_r9e_no_road_of_pickle`; `test_actor.py::test_a_copy_of_an_actor_is_the_actor`; `test_actor.py::test_nothing_else_fits` |
| 20 | `test_actor.py::test_whose_actor` |
| 21 | `test_actor.py::test_only_an_entry_itself_makes_or_knows_actors`; `test_actor.py::test_only_an_actor_itself_was_made` |
| 22 | `test_actor.py::test_no_repr_shows_evidence` |
| 23 | `test_actor.py::test_the_entry_keeps_the_issuer_that_it_read` |
| 24 | `test_actor_crossing.py::test_subject_ids_on_both_sides`; `test_actor_withdrawal.py::test_the_moment_is_asked_of_each_call_and_the_ending_each_time`; `test_world_actor.py::test_every_sign_in_of_the_small_world` |
| 25 | `test_world_actor.py::test_every_sign_in_of_the_small_world`; `test_actor_interleaved.py`; `test_actor_two_issuers.py`; `test_actor_two_directories.py`; `test_actor_at_once.py` |
| 26 | `test_actor_withdrawal.py::test_proof_from_before_the_moment_is_too_old` |
| 27 | `test_actor_withdrawal.py::test_a_late_moment_of_a_withdrawn_identity_counts_for_nothing` |
| 28 | `test_actor_withdrawal.py::test_no_moment_beside_a_withdrawn_identity_is_unknown` |
| 29 | `test_actor_withdrawal.py::test_proof_later_than_now_is_not_yet_valid` |
| 30 | `test_actor_withdrawal.py::test_ended_evidence_signs_nobody_in` |
| 31 | `test_actor_withdrawal.py::test_an_answer_about_ending_is_a_bool` |
| 32 | `test_actor_withdrawal.py::test_the_first_reason_is_the_one_whatever_else_is_wrong` |
