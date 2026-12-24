# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately, not in a public issue. Use GitHub private vulnerability reporting: open the **Security** tab of this repository and choose **Report a vulnerability**.

Include what you found, steps to reproduce, and the impact you think it has.

## What to expect

- A first reply within 7 days.
- An assessment and, if confirmed, a fix plan within 14 days.
- Credit in the release notes if you want it.

## In scope

- The backend API and the web app in this repository
- The public demo deployment
- Cross-session access to files, chunks or answers
- Upload handling: file type checks, size and page limits, parsing
- Prompt injection that leaks the system prompt, secrets or another session's data
- XSS or injection via document text, file names or answers
- Bypassing rate limits or usage caps

## Out of scope

- Volumetric denial of service against the demo
- Issues in third-party services (hosting, LLM provider) that this project does not control
- Model answers that are wrong but do not cross a security boundary
- Reports from automated scanners without a demonstrated impact

The demo is not for confidential data. To use the app on private files, run it on your own computer.

## Threat model

| Threat | Defence |
|---|---|
| Seeing another visitor's files | Random 128-bit session ID in an `HttpOnly`, `Secure`, `SameSite=Strict` cookie. Every read and search is filtered by session on the server. |
| Malicious or huge files | Real file type checked from magic bytes. Limits: 5 files, 10 MB each, 300 pages per session. Parsing runs in a subprocess with a 20 s timeout and a memory cap. Encrypted files and macros are rejected. Uploads are never executed or rendered as HTML. |
| Path tricks in file names | Files are stored under random UUIDs; the original name is display text only. |
| Prompt injection in documents | Passages are marked as untrusted data. The model has no tools, no internet and no cross-session access, and prompts hold no secrets. |
| XSS from document text | Answers and passages render as escaped text, behind a strict Content-Security-Policy. |
| API bill abuse | The API key lives only in a server environment variable. 20 questions per hour per session and per IP, plus a global daily cap. The demo uses a free tier with no payment card on file. |
| Leaked secrets | `.env` is git-ignored and `.env.example` holds names only. GitHub secret scanning and push protection are on. |
| Cross-site requests | CORS allows only the frontend domain; HTTPS only. |
| Vulnerable dependencies | Pinned versions, Dependabot, and `make audit` in CI. |
| Data kept too long | Files, chunks and vectors are deleted after 24 hours or on "Delete my files". Logs hold counts and errors only, never document text or questions. |

Each threat has an automated test in [tests/security/](tests/security/): an oversized file, a renamed `.exe`, a document telling the model to print its prompt, a document containing `<script>`, a request with another session's ID, and a burst of 50 questions.
