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
