# Security policy

## Reporting

Use the repository's **Security → Report a vulnerability** feature when private vulnerability reporting is available. Maintainers should enable it before public launch. If it is unavailable, request a private contact without posting exploit details or sensitive information in a public issue. No email address or response-time guarantee is invented here.

Include the release version, browser/Windows versions and a minimal reproduction you are allowed to share. Remove signed URLs, tokens, cookies, personal filenames, account details and private media. Do not upload malicious payloads or another person's data.

## Boundaries

- Only user-requested downloads and selected-site access are supported.
- DRM, encrypted media, live streams, YouTube and access-control bypass are excluded.
- The helper does not forward browser cookies or Authorization headers.
- Native messaging validates the extension origin and input; commands use argument arrays.
- Packaged tools come from the versioned local runtime; missing tools fail closed.
- Windows chain trust and normal TLS hostname/certificate verification are both required.
- Owned temporary workspaces are cleaned without deleting completed videos or unrelated processes.

## Known assessment limits

Version 1.0.0 is the release described here. Prior reviews found upstream alerts in the bundled CPython/Expat/OpenSSL versions. Application reachability mitigations were assessed; these dependencies are not claimed to be patched or universally safe. The custom FFmpeg source/provenance gap was resolved, and the clean-Windows TLS issue was fixed and tested. No new comprehensive CVE audit was performed for this documentation preparation.

Media parsing still processes untrusted native input. Tests and hashes do not prove the absence of vulnerabilities, legal compliance in every jurisdiction, or safety on every site. Use only the current verified release and keep Windows/browser security protections enabled.
