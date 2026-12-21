# CDC training examples - answer-key index

> **Trainers only.** This folder is the answer key. Don't hand it to trainees.

37 examples: 28 buggy, 9 clean, 44 planted issues in total.

"JG" counts are from the structural run with the reference constraints in `.doc/constraints/`. "+P" = extra violations found only with `PROTO=1`.

| Ex | Group | Verdict | Planted issue(s) | JG viol. (errors) | +P |
|---|---|---|---|---|---|
| [ex01](ex01.md) | A | BUGGY | Missing synchronizer (1-bit) | 7 (6) |  |
| [ex02](ex02.md) | A | BUGGY | Multi-bit bus with no synchronization | 4 (2) |  |
| [ex03](ex03.md) | A | BUGGY | Status bus read with no sync (per->cpu)<br>W1C clear pulse fast->slow with no sync (cpu->per) | 7 (6) |  |
| [ex04](ex04.md) | B | BUGGY | Single-flop synchronizer | 2 (2) |  |
| [ex05](ex05.md) | B | BUGGY | Combinational logic before synchronizer (glitch) | 1 (1) |  |
| [ex06](ex06.md) | B | BUGGY | Fanout from first synchronizer stage<br>Logic between synchronizer stages | 3 (3) |  |
| [ex07](ex07.md) | B | BUGGY | Synchronizer clocked by the source clock<br>Mixed-edge synchronizer (half-cycle MTBF) | 2 (2) |  |
| [ex08](ex08.md) | B | CLEAN | CLEAN: correct 2FF/3FF level synchronizers | 0 (0) |  |
| [ex09](ex09.md) | C | BUGGY | Multi-bit bus through per-bit 2FF (incoherent) | 1 (1) |  |
| [ex10](ex10.md) | C | BUGGY | Binary counter crossing through per-bit sync (needs Gray) | 1 (1) |  |
| [ex11](ex11.md) | C | BUGGY | Gray code generated combinationally (glitch) before sync | 3 (2) |  |
| [ex12](ex12.md) | C | BUGGY | Reconvergence of separately synchronized signals | 1 (1) |  |
| [ex13](ex13.md) | C | BUGGY | Divergence: one source synchronized twice in the same domain | 1 (0) |  |
| [ex14](ex14.md) | C | CLEAN | CLEAN: registered Gray counter + bus sync | 1 (1) |  |
| [ex15](ex15.md) | D | BUGGY | Fast->slow pulse through 2FF (pulse lost) | 0 (0) | 1 |
| [ex16](ex16.md) | D | CLEAN | CLEAN: toggle pulse synchronizer with legal spacing | 0 (0) | 0 |
| [ex17](ex17.md) | D | BUGGY | Pulse synchronizer overrun: back-to-back pulses merge/lost | 0 (0) | 3 |
| [ex18](ex18.md) | D | CLEAN | CLEAN: 4-phase req/ack handshake | 0 (0) | 0 |
| [ex19](ex19.md) | D | BUGGY | Data changes while handshake in flight<br>Handshake not closed (req re-raised before ack low) | 0 (0) | 3 |
| [ex20](ex20.md) | D | BUGGY | No data-hold window: qualified data overwritten before capture<br>Toggle merge on back-to-back writes | 0 (0) | 2 |
| [ex21](ex21.md) | D | CLEAN | CLEAN: MUX-recirculation with toggle req/ack | 0 (0) | 0 |
| [ex22](ex22.md) | D | BUGGY | MUX-recirculation with unsynchronized select | 3 (2) |  |
| [ex23](ex23.md) | E | CLEAN | CLEAN: Gray-pointer async FIFO | 0 (0) | 2 |
| [ex24](ex24.md) | E | BUGGY | Binary pointers synchronized as a bus | 0 (0) | 4 |
| [ex25](ex25.md) | E | BUGGY | Full flag computed from unsynchronized read pointer | 3 (3) | 2 |
| [ex26](ex26.md) | E | BUGGY | Read port of FIFO memory clocked by write clock<br>Read address (rclk) used in wclk | 2 (1) | 2 |
| [ex27](ex27.md) | F | CLEAN | CLEAN: per-domain reset synchronizers | 0 (0) |  |
| [ex28](ex28.md) | F | BUGGY | Async reset de-asserts directly into a domain (no reset sync)<br>Reset synchronized to the wrong clock | 3 (3) |  |
| [ex29](ex29.md) | F | BUGGY | Combinational (glitchy) asynchronous reset<br>Reset sourced from another clock domain, de-asserted asynchronously | 4 (4) |  |
| [ex30](ex30.md) | F | BUGGY | Reset-domain crossing (RDC): async reset assertion in source corrupts running destination | 2 (2) |  |
| [ex31](ex31.md) | F | BUGGY | Synchronizer reset by the source-domain reset<br>Single-flop reset synchronizer | 6 (6) |  |
| [ex32](ex32.md) | G | BUGGY | Glitchy combinational clock mux<br>Clock select driven from an unrelated domain | 1 (1) |  |
| [ex33](ex33.md) | G | CLEAN | CLEAN (with justified waivers): cross-coupled glitch-free clock switch | 9 (9) |  |
| [ex34](ex34.md) | G | BUGGY | AND-gate clock gating without latch (glitch)<br>ICG enable from an asynchronous domain | 1 (1) |  |
| [ex35](ex35.md) | H | CLEAN | CLEAN with constraint: quasi-static config registers | 0 (0) |  |
| [ex36](ex36.md) | H | BUGGY | Combinational output of B feeds C synchronizer (glitch)<br>Misleadingly named port carries an unsynchronized signal | 8 (7) |  |
| [ex37](ex37.md) | H | BUGGY | Multi-bit baud divisor with no sync (cpu->io)<br>Single-flop sync on tx_done (io->cpu)<br>IO-domain reset synchronized on CPU clock<br>Fast->slow pulse lost (wake_arm cpu->aon)<br>Encoded 2-bit state synced bit-wise (aon->cpu) | 19 (19) | 5 |

## Issue categories covered

| Category | Examples |
|---|---|
| Missing synchronizer (1-bit / bus / both directions) | ex01, ex02, ex03, ex36, ex37 |
| Single-flop / insufficient synchronizer | ex04, ex31, ex37 |
| Combinational logic before synchronizer (glitch) | ex05, ex11, ex36 |
| Logic between / fanout from synchronizer stages | ex06 |
| Synchronizer on wrong clock / mixed edges | ex07 |
| Multi-bit bus with per-bit sync (incoherency) | ex09, ex10, ex24, ex37 |
| Reconvergence / divergence | ex12, ex13 |
| Pulse loss (fast->slow), pulse merge | ex15, ex17, ex37 |
| Handshake / qualified-data protocol violations | ex19, ex20, ex22 |
| Async FIFO bugs | ex24, ex25, ex26 |
| Reset synchronization / RDC | ex28, ex29, ex30, ex31, ex37 |
| Clock mux / clock gating | ex32, ex34 |
| Clean references (and justified constraints/waivers) | ex08, ex14, ex16, ex18, ex21, ex23, ex27, ex33, ex35 |

## Notes for trainers

- Structural CDC can't see **protocol** bugs (pulse width, data stability, handshake closure). For ex15/17/19/20/37 the structural run is (partly) clean, and trainees should be pushed to `PROTO=1` and to reasoning about frequencies and traffic.
- With `PROTO=1`, JG drives primary inputs freely, so even clean 2FF level synchronizers can fail `data_stable` unless the environment is constrained (e.g. `assume -env`). Ask trainees to tell environment counterexamples apart from design bugs.
- Clean examples are not all "0 violations". ex33 needs written waivers. ex35 needs a static declaration. ex14/ex23 need Gray/FIFO declarations. That is intentional.
- Line references in each answer key are generated from the RTL, so they stay correct if the RTL is regenerated with the same generator.
