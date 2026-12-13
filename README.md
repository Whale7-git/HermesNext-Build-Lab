# HermesNext Release Build Lab

Standalone, manual-only benchmark for the publicly released build35 source commit. This repository has no signing secrets, release workflow, SideStore workflow, or IPA publication. Both arms use Xcode 27.1, unsigned iOS device Release, and Swift -O. A uses whole-module compilation and CAS; B uses incremental mode and restores build intermediates and matching input mtimes. Both arms validate the unsigned application and extensions. No IPA is uploaded.

1. Open **Actions → Run HermesNext Release A/B → Run workflow**, leaving the optional field empty. Prime builds A and B in sequence and stores distinct caches. Measure starts on a different Mac job only after prime succeeds, restores those caches, and changes the same Swift label for A and B.
2. If production becomes busy between phases, wait for it to become idle and run again with the numeric successful prime run ID in the resume field.
3. Compare the whole jobs and step times for restore, Xcode, packaging/checks and saving. A failed restore is not counted as a valid warm test. Only metrics and logs are uploaded.

The guard checks production before requesting a Mac and again when the Mac starts. A release that starts after the second check can still share the pool; this is not reserved Mac capacity. Automated runs and app/release changes are intentionally out of scope.
