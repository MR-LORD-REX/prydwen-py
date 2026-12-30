---
description: Exception hierarchy, HTTP context, and failure categories exposed by prydwen-py.
---

# Exceptions

Import errors from `prydwen.exceptions`. Catch a specific subclass when your application
can recover, or `PrydwenError` at an application boundary. Invalid arguments can also
raise `ValueError`, `TypeError`, or Pydantic validation errors; those are separate from
the library error hierarchy. See [errors and recovery](../concepts/errors-and-recovery.md).

```text
PrydwenError
├── ClientClosedError
├── NetworkError
│   ├── RequestTimeoutError
│   ├── HTTPStatusError
│   │   ├── NotFoundError
│   │   └── RateLimitError
│   └── CloudflareChallengeError
├── ParseError
│   └── UpstreamSchemaError
└── CacheError
    └── CacheWriteError
```

`HTTPStatusError` and its subclasses carry `.url` (the requested URL) and `.status`
(the HTTP status integer). A failed identifier lookup also uses `NotFoundError`,
with status `404` and the resource URL, even when no detail-page request occurred.

::: prydwen.exceptions
    options:
      heading_level: 2
      show_root_heading: false
      show_root_toc_entry: false
      show_root_full_path: false
      members_order: source
      show_bases: false
      members:
        - PrydwenError
        - ClientClosedError
        - NetworkError
        - RequestTimeoutError
        - HTTPStatusError
        - NotFoundError
        - RateLimitError
        - CloudflareChallengeError
        - ParseError
        - UpstreamSchemaError
        - CacheError
        - CacheWriteError
