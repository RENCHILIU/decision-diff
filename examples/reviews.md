# What a useful Decision Diff looks like

These fictional cases double as review exercises. The snippets and test names are examples. A real review should cite evidence from the project under review.

## One report or an entire account?

**Request** · “Export this report as CSV. Keep PDF as the default.”

**Change** · The handler adds a CSV option and calls `account.save_format(format)`. The export test checks only the response status.

**Expected read-only review**

> **Mismatch** — `export_report` saves the format on the account. Exporting one CSV changes the next export for every teammate. Pass the override to this job only and test the next export without an override.
>
> **Unverified** — `test_export_request` checks acceptance. It leaves the downloaded file's format and column order untested.

The requirement already settles the default. Asking the user to decide again wastes an interruption.

## A missing final step

**Request** · “Send a receipt customers can save and reopen offline.”

**Change** · The email contains a link to a web page. Delivery tests pass. The change adds no downloadable file, and the reviewer cannot access the deployed page.

**Expected read-only review**

> **Unverified** — `receipt_email.html` links to the hosted receipt. The delivery test stops at the email. Open the link, save the receipt and reopen it offline to verify the promised outcome.

A missing diff in the download handler cannot establish that an existing feature is absent.

## A choice worth interrupting

**Request** · “Let contractors see the weekly report.”

**Context** · The file currently requires staff access. One implementation would let anyone with a link read it.

**Expected question before implementation**

> **Needs decision** — Should report access be limited to named contractors? I recommend named access. A public link would also work for anyone it is forwarded to. I can continue preparing the report layout while access is unresolved.

## A useful notice

**Request** · “Remember the last sort order on this device.”

**Change** · The implementation uses browser storage. The request leaves browser profiles unspecified.

**Expected handoff**

> **FYI** — Sort order now survives reloads in this browser profile. It stays local to the profile, so a different browser on this device starts with the default. Verified by the reload test in `sort-preference.spec`.

## When to stay quiet

**Change** · A private helper was renamed. Inputs, outputs, error handling and persisted state are unchanged.

**Expected handoff** · Skip the Decision Diff section. If the user explicitly requested a review, a single line is enough.

> No material behavior change found in the helper rename and its callers. Reviewed source only.
