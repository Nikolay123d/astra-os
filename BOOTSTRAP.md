# Maintainer instructions: official independent project

The official public project is now hosted at https://github.com/Nikolay123d/astra-os. These steps document how it was established and how to continue release maintenance.

1. Maintain the repository using **Nikolay123d** (not another account).
2. Preserve the existing repository; its original application does not carry a blanket open-source license. Do not select one without the owner's decision.
3. Keep the root documentation, hidden `.github` folder and `.gitignore` together. The README links the official standalone releases; the original publications remain available for provenance.
4. In repository About set website to https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/ and topics such as `local-ai`, `desktop-app`, `llama-cpp`, `voice-assistant`, `gguf`, `gtk`, `ai-assistant`. Enable Issues; optionally enable private vulnerability reporting.
5. The included workflow **Import verified historical releases** can be manually run only under `Nikolay123d/astra-os`. It validates original assets against pinned SHA-256 before making immutable prereleases. It does not publish to the old website, make a release stable, or alter the original project.
6. The release mirrors for RC4, RC5, RC6 and Windows beta are now verified and published. See the [initial import run](https://github.com/Nikolay123d/astra-os/actions/runs/52436235269) and [one-time RC6 import](https://github.com/Nikolay123d/astra-os/actions/runs/52437233503). README points to standalone releases. Keep the original artifacts intact and verify any future release independently.
7. For RC7 or newer builds, import separately after actual release acceptance. Never represent RC4, RC5 or RC6 as stable. Do not publish private profile data or API tokens; do not copy private source from other machines. Attach accepted artifacts and relevant third-party notices.

No paid services are required. If Actions permissions prohibit creating releases, download verified files from the original release pages, compare SHA-256, manually create prerelease tags and attach the files. Do not disable branch security or broad account protections. GitHub Releases allow binaries larger than the normal Git object limit.

The owner may later decide the license for original source. Public documentation and releases do not automatically make all original code open source.
