<div align="center">

# Astra OS

**A desktop AI companion: local models, voice, persistent personality and deterministic computer actions.**

[![Linux](https://img.shields.io/badge/Linux-1.1.0%20RC14-2ea44f)](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14) [![Windows](https://img.shields.io/badge/Windows-1.1.0%20beta-0078D4)](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-windows-beta) [![Status](https://img.shields.io/badge/status-experimental-orange)](docs/testing.md)

[Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) · [Downloads and setup](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/#help) · [Русский](README.ru.md) · [Terms and privacy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html)

<img alt="Astra OS Linux 1.1.0 RC8 chat — real execution" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/b32afec8d6dc09ceb2931f42333313a36070d517/astra-os/rc8-chat.png" width="920">

</div>

> Astra OS is an experimental desktop application, not an operating-system distribution. It is not affiliated with Astra Linux or the model vendors.

## What makes Astra different?

- Personality and local memory belong to the application, not to an individual language model.
- Local GGUF inference with llama.cpp; optional connections to compatible local services, or supported cloud APIs when the user explicitly selects that mode.
- Deterministic calculations, time and narrowly defined commands; the language model does not directly execute arbitrary OS commands.
- Animated desktop character, chat interface, local speech recognition and conversation mode.
- The Linux application uses a GTK/WebKit user interface with a separate browser window.
- Profiles and remembered data stay local in local mode, with an explicit choice of cloud or hybrid mode when necessary.

## Download

The official [GitHub Releases](https://github.com/Nikolay123d/astra-os/releases) contain verified mirrors of the original publication. Historical release integrity and migration are documented in the [original import run](https://github.com/Nikolay123d/astra-os/actions/runs/52436235269) and the [RC6 import run](https://github.com/Nikolay123d/astra-os/actions/runs/52437233503). Before downloading, review the [terms and privacy policy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html). The website provides an explicit acceptance checkbox; optional download statistics are separate.

| Platform | Channel | Download |
| --- | --- | --- |
| Ubuntu 24.04 amd64 | 1.1.0 RC14, experimental | [Linux release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.0 beta, experimental | [Windows release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-windows-beta) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |

[Windows 1.1.1 RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) is a separate unsigned noncommercial test build; not the primary beta download or a stable release. Physical microphone, clean Windows install, long-session stability and full model switching remain unverified. The release pages contain checksums; see [installation](docs/installation.md) for verification. Linux model weights are downloaded separately on request. The Windows installer is approximately 102.6 MB. The Linux model is downloaded separately; RC14 package is approximately 64.4 MB. [Previous RC13](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13) remains available. [Previous RC8](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8) remains available. [Previous RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6) remains available.

## Inside Astra

<p align="center">
<img alt="Astra desktop avatar" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-desktop.png" width="470">
<img alt="Astra model manager" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-manager.png" width="470">
</p>

<p align="center">
<img alt="Astra persona settings" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-persona.png" width="470">
<img alt="Astra browser" src="https://raw.githubusercontent.com/Nikolay123d/nikolaj-dev-landing/98a61dc1c8f0345fc54171449b52dded21c84f25/astra-os/rc4-browser.png" width="470">
</p>

Screenshots above are genuine public RC4 Linux test captures. They are not conceptual renders. For RC6, see the [real browser](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc6/Qwen3-1.7B-Q8_0-browser.png) and [full-screen playback](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc6/Qwen3-1.7B-Q8_0-fullscreen.png) screenshots from the native test.

## Hardware guidance

| Configuration | Planning minimum | Comfortable target |
| --- | --- | --- |
| Linux + Qwen3 1.7B Q8 | 8 GB RAM | 12–16 GB RAM |
| Linux + Qwen3 8B Q4_K_M | 16 GB RAM | 24–32 GB RAM |

Use a modern 64-bit CPU; four or more CPU threads are a reasonable starting point for 1.7B, and eight or more for 8B. Allow at least 6 GB / 12 GB of free storage respectively, as conservative planning estimates. GPU acceleration may help with a supported inference backend; exact GPU requirements and VRAM compatibility have not been independently verified. These are planning estimates, not certified minimums. RC6 measured RSS of 4209.9 / 9477.0 MiB in the two native runs, respectively. Leave headroom for the operating system, browser tabs and other processes. Comparable Windows requirements remain unverified.

## Evidence, not promises

**RC14 (current Linux prerelease):** 14/14 installed native command-mode checks and 7/7 unit tests, including no-model commands, microphone permission/revocation, explicitly confirmed built-in WebKit opening/search, and actual local eSpeak WAV speed/pitch tests. Retested 48/48 expected WebKit outcomes (42 actions, six safe refusals), 42/42 synthetic voice cases, 31 handoff checks, and 5/5 display-only catalogue checks. Two actual local targeted dialogue/memory retests 7/7 each; 1.7B still produced contradictory self-identification, so general quality is not certified. Physical microphones, third-party accounts, ordinary Chrome/Opera, desktop automation, Wayland and Windows are not certified by RC14. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967).

**RC13 (historical Linux prerelease):** 48/48 expected native WebKit outcomes (42 actions, six safe refusals), 42/42 synthetic voice cases (median 3799 ms), 31 local manual-handoff checks. Verified public Python, ECB and NASA/MediaWiki source paths; five opt-in display-only catalog checks. Separate narrow dialogue/memory retest 7/7 per model. The wider dialogue suite was 16/17 objective passes for 1.7B; the 8B run ended after 7/17 cases (4 passes, 3 fails, 10 untested). Subjective persona quality remains limited; physical microphones, ordinary Chrome/Opera, desktop window automation, and Windows are not certified by RC13. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52515021173) · [Targeted test](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52519448340) · [Verified mirror](https://github.com/Nikolay123d/astra-os/actions/runs/52521103071).

**RC8 (historical):** 48/48 expected native WebKit outcomes (42 actions, six refusals) on real Qwen3 1.7B/8B; zero LLM calls for browser actions. 31 safe handoff checks on a synthetic account; local session only, manual resume. A direct, explicitly approved official Python index read matched an independent live read, and a real city-based Open-Meteo forecast succeeded. Actual five UI sections and five window sizes, real 3D model, voice synthesis and opt-in X11 cursor movement were checked. Voice: 42/42 synthetic virtual-microphone outcomes, 3/3 wakes, median 3821 ms. Physical microphone, arbitrary external browsers and sites, actual accounts, Wayland and Windows 11 have not been independently certified by RC8. [Release evidence](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8) · [CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52504713266) · [Verified import](https://github.com/Nikolay123d/astra-os/actions/runs/52507641183).


RC6 passed **46/46 expected native WebKit outcomes** (42 successful actions and four safe refusals), using real Qwen3 1.7B / 8B configurations. Browser actions invoked the language model **zero times**. Median core command time was **5 ms** and median complete command time **82 ms** in the fixture.

Virtual-microphone A/B testing on identical synthetic voice prompts improved from **36/42 (RC5) to 42/42 (RC6)**, including all 33 positives, all nine negative cases, and wake recognition 3/3 versus 1/3. Median voice path: 3790 ms versus 3879 ms. This was not a physical microphone test.

[RC6 release evidence](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6) · [Test notes and limitations](docs/testing.md). Real third-party sites, physical microphones and Groq API have not been independently verified by these suites. Historical RC4 scored 88/100 in a separate strict 100-request local benchmark; the browser and voice outcomes are different tests, not equivalent language-model accuracy.

## Start here

- [Installation and safe update](docs/installation.md)
- [Design and trust boundaries](docs/architecture.md)
- [Release and test policy](docs/testing.md)
- [Contributing and issue reporting](CONTRIBUTING.md)
- [Security and private reports](SECURITY.md)
- [Copyright and third-party notices](NOTICE.md)

## License and attribution

© 2026 Nikolaj Yurchik — original Astra OS application and materials. Third-party components retain their own licenses. This repository does **not** declare an MIT or other blanket open-source license over the original application. See [NOTICE.md](NOTICE.md) and the [published terms](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

If Astra is useful, you can star the repository to follow future releases. Stars do not unlock features and no purchase is required.

