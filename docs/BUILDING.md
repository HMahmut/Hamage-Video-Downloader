# Build information

No build is needed to use the Windows release. This release preparation did not rebuild or change application code/binaries.

## Extension

extension/ is plain Manifest V3 source. Load it unpacked; there is no Node/bundler runtime requirement.

## Native helper

The retained native/build.ps1 route requires the audited **CPython 3.14.10**, its Tcl/Tk resources and **PyInstaller 6.19.0**. Do not accidentally rebuild with an older Python runtime. For the tool input, extract the verified release and copy its native/_internal/tools directory into the matching source location before building. Review the script first; it writes a temporary build and copies output files.

## Minimal FFmpeg

The complete release contains ffmpeg-source-build/ with full sources, locks, notices and Rebuild-Minimal.ps1. The repository's third_party/ffmpeg/ contains the same recipe/lock/notices; source archives are distributed in the release asset to avoid large vendor blobs in Git history.

The recipe uses a documented generic scratch root **C:\HamageFFBuild**, fixed inputs and two jobs. That path is part of the reproducible build configuration, not a user's private profile or a runtime dependency. A pre-existing build root is not silently deleted. The normal application does not depend on it.

Read BUILD-README.md and the source/toolchain locks before reproducing. No independent second complete byte-for-byte build comparison is claimed. Source archives and binary hashes must remain paired.
