<div align="center">

# Astra OS

**A desktop AI companion: local models, voice, persistent personality and deterministic computer actions.**

[![Linux](https://img.shields.io/badge/Linux-1.1.0%20RC19-2ea44f)](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19) [![Windows RC7 experimental](https://img.shields.io/badge/Windows-1.1.1%20RC7%20experimental-0078D4)](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) [![Status](https://img.shields.io/badge/status-experimental-orange)](docs/testing.md)

[Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) · [Downloads and setup](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/#download) · [Русский](README.ru.md) · [Terms and privacy](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html)

<img alt="Astra OS Linux 1.1.0 RC19 Aurora chat — real installed test" src="https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/aurora-chat.png" width="920">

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
| Ubuntu 24.04 amd64 | 1.1.0 RC19, experimental | [Linux release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.1 RC7, latest experimental | [Windows RC7 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.1 RC6, experimental rollback | [Windows RC6 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.1 RC5, experimental rollback | [Windows RC5 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |
| Windows x64 | 1.1.0 beta, rollback | [Windows release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-windows-beta) · [Official website](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) |

[Windows 1.1.1 RC7](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) is the latest **experimental**, unsigned noncommercial preview, not a stable release. Publisher-reported GigaAM v3 int8: 16/20 exact synthetic noisy Russian phrases, WER 6/67 (~8.96%), median 1.222 s, warmup 5.847 s; after tuning, 20/20 expected routes on the same transcripts (not independent STT accuracy). Synthetic microphone device 39/39; research 70/70 (60 local + 10 network/clarification), links checked separately from model conclusions. Real WebView2 and Chrome headless on local pages each 29/29 expected outcomes: 27 verified actions, one clarification, one expected missing-element failure. The actual Opera window was NOT TESTED in RC7, only routing. Synthetic local manual login/handoff 19/19, not remote cloud browsing or actual account. Qwen3 1.7B Q8_0 CPU two correct answers to one question about Prague: startup 36.002 s, first 28.874 s, repeat 2.359 s (53/54 input tokens cached), working set 1756/1761 MiB. GPT-OSS 120B through Groq one correct answer 0.784 s HTTP 200. No Qwen3 8B test, no general 100-case result. Chess controller 22/22 offline, no live moves; DOCX/TXT 9+5 checks, XML-only large text, not opened in Word. EXE `--verify` 110.04 s/code 0 isolated extraction; 4732 core + 588 chess SHA/CRC/manifest checks. Not a clean install or full profile upgrade. Physical microphone, ordinary Opera/browser sessions, real accounts, remote session, clean other PC, full RC6→RC7 user profile, Word, Linux and general dialogue remain NOT TESTED. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs, 276 source Git blobs + NOTICE and unsigned PE32+; EXE not executed on Linux. Silero TTS remains noncommercial (bundled CC BY-NC 4.0, historical upstream BY-NC-SA wording needs review). [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-Evidence.zip).

[Windows 1.1.1 RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6) remains an earlier **experimental**, unsigned noncommercial rollback, not a stable release. Publisher-reported Windows 11 / 8 GB checks: 22/22 synthetic Russian GigaAM scenarios (four noise signals suppressed), Vosk 45/45, pace/level/pause 37/37; actual listener fed synthetic PCM instead of WinMM. Local pages: 18/18 expected outcomes each for WebView2 159, Chrome 159 headless, Opera 142 in a separate dedicated window (14 verified actions, three clarifications, one unsupported). Opera measured 528 ms for a new tab and 11 ms for select-by-name, excluding speech and external page load. Public research 25/25 scoped fixture/rule/request checks including real Open-Meteo and ECB. Installer `--verify` 96.35 s, code 0, isolated extraction (4727 core + 588 chess files): not clean installation or a real upgrade. One earlier high-load run produced an overly dark 3D avatar (FAIL); subsequent clean/restart captures were normal, cause unresolved. Earlier WebView2 and Opera cleanup timeouts observed; final fixtures completed. Physical microphone, ordinary browser sessions, arbitrary sites, real accounts, clean machine, full RC5→RC6 user-profile upgrade, OS DPI, cloud, general 100-case Qwen dialogue and Linux are not certified. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs and unsigned PE; EXE not executed on Linux. Silero voice remains noncommercial, see bundled CC BY-NC 4.0 notice and historical upstream BY-NC-SA licensing discrepancy; review required. [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/AstraOS-1.1.1-rc6-Windows-Evidence.zip).

[Windows 1.1.1 RC5](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) remains an earlier **experimental**, unsigned noncommercial rollback (Silero CC BY-NC 4.0 in the bundled notice; upstream historical BY-NC-SA wording requires licensing review). All 14 listed asset checksums and both ZIPs were independently verified; the EXE was not executed in Linux. Publisher-reported RC5 checks: Vosk synthetic WAV 45/45, pace/noise fixtures 37/37, GigaAM exact recognition 7/8 (one miss), median 798 ms with first 8556 ms; live listener accepted synthetic PCM instead of WinMM. The RC5 `--verify` run checked installer streams (77.09 s, exit 0), not clean installation. Physical microphone, ordinary browser control in RC5, actual clean Windows installation, OS DPI, cloud and long-session stability remain unverified. The Windows beta (102.6 MB) remains unchanged as a rollback option. Earlier unsigned noncommercial [RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) and [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) remain available for experimental rollback/archive. Their publisher-reported results are not independent Windows certification. RC4 was withdrawn; it is not a public offering. Linux RC19 package 65,304,336 bytes; model weights are downloaded separately. [Installation and exact checksums](docs/installation.md). Previous [RC18](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18), [RC14](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14), [RC13](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13), [RC8](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8) and [RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6) remain available.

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

**RC19 Aurora (current experimental Linux prerelease):** exact installed Ubuntu 24.04 GTK/WebKit, Aurora UI 20/20, core/global command and independent overlay 16/16, browser 22/22, updater preparation 8/8, interactive tour 44/44 and restart 4/4. Repeated startup 5/5, planner 11/11, old UI 12/12 and browser start 15/15. Browser outcomes 48/48 expected (42 actions, six safe refusals), median core 5 ms/complete 84 ms, zero LLM calls; handoff 31/31; synthetic Vosk voice 42/42 (3/3 wakes, median 3793 ms), final synthetic STOP 15/15. Both pinned local Qwen models passed 7/7 narrow objective and 7/7 global overlay/panel cases; three manual-review rows per model remain, and 1.7B called itself AI then human in the same response, whereas 8B explicitly said it was not human. Not general dialogue accuracy. The separate focused STOP diagnostic was 153/153 raw and 153/153 actual virtual microphone inputs, not physical hardware; earlier distinct builds missed two of 60 stop cases. Official Python, ECB, NASA and limited Wikipedia results independently matched; NASA confirmed both Voyager dates, Wikipedia corroborated only Voyager 1. The native browser is local WebKit, not a cloud service. The isolated Chromium adapter fixture passed 18 expected outcomes, but ordinary Chrome/Opera, physical toolbar grant, real accounts, physical microphone, DRM, Wayland, actual APT upgrade and OS-level fractional DPI remain unverified. Planner reminders while app runs, overdue on reopen. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52560284047) · [Full acceptance report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/AURORA-RC19-QA-RU.md) · [Scope and limitations](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/RELEASE-SCOPE.md).

**RC18 (historical experimental Linux prerelease):** actual installed GTK/WebKit on Ubuntu 24.04: dark 3D startup 5/5, optional tutorial 32/32 plus 3/3 after restart, local encrypted planner 11/11, UI 12/12, native local browser start 15/15. Confirmed cancellation of delayed microphone opt-in on close and termination of actual eSpeak playback to a virtual sink when a recognized stop was injected; no physical microphone. Retested command mode 14/14, browser 48/48 expected (42 actions, six safe refusals), handoff 31/31, Vosk 42/42 synthetic prompts (3/3 wakes, median 3806 ms), catalogue 5/5 without launching apps and research 12/12 fixture checks plus independently matched Python.org, ECB and MediaWiki/NASA live checks; live weather passed. Both actual local Qwen models passed 7/7 narrow objective checks, but 1.7B again claimed to be both AI and human; 8B clearly stated non-human AI. This is not a general model-quality score. The browser is a separate **local** WebKit window, not a remote cloud browser. External Chrome/Opera, private accounts, DRM, Wayland and physical microphones are not certified. Planner notifications operate while Astra runs; overdue items are handled when reopened. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52541298108) · [Exact evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc18/AstraOS-RC18-Native-Evidence.zip).

**RC14 (historical Linux prerelease):** 14/14 installed native command-mode checks and 7/7 unit tests, including no-model commands, microphone permission/revocation, explicitly confirmed built-in WebKit opening/search, and actual local eSpeak WAV speed/pitch tests. Retested 48/48 expected WebKit outcomes (42 actions, six safe refusals), 42/42 synthetic voice cases, 31 handoff checks, and 5/5 display-only catalogue checks. Two actual local targeted dialogue/memory retests 7/7 each; 1.7B still produced contradictory self-identification, so general quality is not certified. Physical microphones, third-party accounts, ordinary Chrome/Opera, desktop automation, Wayland and Windows are not certified by RC14. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967).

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

