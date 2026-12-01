# Release validation scope

Existing evidence was reviewed, not rerun for documentation:

- Earlier minimal-tool integration: 16 host and 16 clean-Windows media cases, FFprobe/full decode, cancellation and owned-artifact cleanup.
- Final TLS code: five sequential real public-video downloads in a fresh Windows Sandbox without developer tools or prior OS HTTPS warm-up.
- Untrusted self-signed TLS rejection, helper install/unregister and installed-binary hash checks.
- Daily Windows setup: Stable installed with settings retained; Chrome native status checked through DevTools MCP; Edge connected state confirmed by the user and installation records; one real download fully decoded.

This does not mean every website, codec, browser version or Windows 10 build was tested. The original 53 tests, large-file/concurrency stress and long leak checks were not repeated in this preparation. No new comprehensive security audit or performance benchmark was run.

For GitHub preparation, only packaging/privacy/license integrity and real UI screenshot capture were performed. Unknown metadata remains unknown. The manager's legacy heading was corrected to v1.0 Stable as a text-only edit; no functional change or broad regression rerun was made.
