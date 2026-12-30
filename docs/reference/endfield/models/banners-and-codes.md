---
description: Generated typed contracts for Endfield · Banners and codes.
---

# Endfield · Banners and codes

<!-- generated-model-reference -->

## Evaluating a captured schedule

`BannerSchedule.status(at)` accepts an explicit timezone-aware `datetime` and does
not perform I/O. It returns `upcoming` before a known start, `ended` at or after
a known end, and `current` within a valid bounded interval. Invalid or insufficiently
bounded schedules return `unknown`. A naive `at` raises `ValueError`.
This result is a time projection; it does not overwrite the banner's declared source section.

`RedeemCode.is_active(at)` accepts the same timezone-aware input. It returns `False`
for manual expiry, an elapsed known expiry, or a source state other than `active`.
An active listing with unknown expiry stays active according to the captured information.
A naive `at` raises `ValueError`. This method cannot verify whether a particular account
can redeem the code.
