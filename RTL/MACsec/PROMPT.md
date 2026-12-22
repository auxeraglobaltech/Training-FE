# Build a 7-day MACsec verification course

You are building a self-study course for one engineer, plus the SystemVerilog labs that go with it. Read this whole file first, then make a task list and work through the phases in order. Do not ask me to approve the outline, I have already approved it. Ask only if something blocks you.

## 1. Who it is for

- Design verification engineer, 5+ years, strong in SystemVerilog, UVM, RAL, SVA, coverage closure.
- Has verified: an AES-128/256 engine (ECB, CBC, CTR, CFB), a DMA engine with CRC checks and SEQ_ID anti-replay, a RISC-V debug module over JTAG, an AXI circular buffer, an AXI/APB NoC, and a CSR block.
- **Ethernet is completely new.** GCM/GHASH and MACsec are new too.
- Next project: MACsec, most likely at MAC + MACsec subsystem level.
- Studies 3-4 hours a day for 7 days. Runs labs in Cadence Xcelium.

Do not re-teach UVM, AXI handshakes or the AES rounds. Teach by linking to what he has done:

| Already done | MACsec equivalent |
|---|---|
| AES CTR mode | GCM encryption is CTR; only GHASH and the tag are new |
| SEQ_ID anti-replay | Packet number (PN) and replay window |
| CRC fail, reject, zero side effects | ICV fail, drop, PN state must not move |
| PING/PONG shadow context swap | SA rollover, AN 0 to 3 |
| Key Manager sideload | SAK loading and protection |
| W1C/RO registers with RAL | SecY/SC/SA tables and counters |
| FIFO backpressure | Up to 32 bytes added per frame, so TX must stall |

## 2. What is already in this folder

| File | Status |
|---|---|
| `macsec_pkg.sv` | Golden reference: CRC-32, frame class, AES, GHASH, GCM, SecTAG, TX model, RX model, XPN recovery |
| `lab1_eth_frame.sv` | Passes |
| `lab2_axis.sv` | **Fails: "frame 1 mismatch".** Not debugged. Suspected driver/monitor race, because the driver, the ready generator and the monitor all use plain `@(posedge clk)`. Try clocking blocks (sample `#1step`, drive `#1`) first |
| `lab3_gcm.sv` | Passes, 5 of 5 published IEEE 802.1 vectors |
| `lab4_protect.sv` | Passes, frame-level match to the IEEE 60-byte vector |
| `lab5_rx_validate.sv` | Passes, 24 scenarios |
| `lab6_rekey_xpn.sv` | Passes |

These were run in Verilator 5.54 (`pip install verilator`, plus `z3` for constraints, and `-CFLAGS -fcoroutines` with GCC). **They have never been run in Xcelium.** Use Xcelium if `xrun` is on this machine, otherwise Verilator 5.54 or newer.

Keep the code style: plain SV, no DPI, comments that say why.

## 3. Phases

**Phase A. Labs**
1. Run every lab. Fix lab 2 and confirm the root cause; do not just hide the failure.
2. Cross-check `gcm_ctr` and `gcm_tag` against an independent library (Python `cryptography` or OpenSSL) for both key sizes, with AAD and data lengths covering every value of length mod 16, including zero.
3. Build lab 7 (section 5).
4. Add a `Makefile` or `run.sh` with a target per lab and an `all` target, for both Xcelium and Verilator.

**Phase B. Course page:** `macsec-7-day-training.html` (sections 4 and 6).

**Phase C. Checks** (section 8). Then give me a short summary: what passes, what could not be checked, where the files are.

## 4. Course content

Views: **Start here**, **Day 1 to Day 7**, **Reference**.

Every day needs:
- 2-4 learning objectives, and a timetable adding up to 3-4 hours (read, watch, lab, quiz, recall)
- A "you already know this" link to his past work
- Concepts: intuition first, then the exact rule, then a worked example with real bytes
- At least two labelled inline SVG diagrams
- The lab: what to run, expected output, and 2-3 "your turn" tasks (for example: delete the body of `gf_mult`, rewrite it, and let the vectors judge you)
- One activity: problem, then hint, then solution. The solution button appears only after the hint is opened
- 4-5 multiple-choice questions with instant feedback and an explanation. Wrong options must be plausible and about the same length as the right one
- 2-4 good/bad practice pairs, each with the reason
- 3 questions to ask the design team
- Reading links with the exact section to read and minutes needed

### Day 1. Ethernet from zero
Where MAC, PCS and PHY sit. Frame fields and byte order: preamble 7, SFD 1, DA 6, SA 6, EtherType 2, payload 46-1500, FCS 4, IPG 12 byte times. Minimum 64 and maximum 1518 bytes (1522 with one VLAN tag), jumbo frames. EtherType against length. VLAN 0x8100, PCP, VID. Unicast, multicast, broadcast. Who adds and strips padding and FCS. CRC-32: polynomial, reflection, check value CBF43926 for "123456789". Error frames: runt, oversize, bad FCS. Lab 1.

### Day 2. Ethernet through a DV engineer's eyes
MII, GMII, RGMII, SGMII, XGMII, XLGMII/CGMII in one table. XGMII control characters (Idle 07, Start FB, Terminate FD, Error FE) and lane alignment. AXI-Stream packet rules: tkeep, tlast, tuser for errors, abort at end of packet. Store-and-forward against cut-through. Pause (EtherType 0x8808, opcode 0x0001) and PFC (opcode 0x0101). PTP timestamps, briefly. Line-rate arithmetic: 100G with 64-byte frames is 100e9 / (84 x 8) = 148.8 Mfps, and with 32 bytes of MACsec overhead 100e9 / (116 x 8) = 107.8 Mfps, so MACsec cannot keep minimum-size line rate and must push back. Lab 2.

### Day 3. From AES-CTR to AES-GCM
Why CTR alone is not enough (bit flipping). GCM inputs and outputs. J0 = IV || 1, data starts at counter 2, tag mask uses counter 1. H = AES(K, 0). GHASH over AAD, ciphertext, then the two 64-bit lengths. The reflected bit order and the E1 constant, which is the classic implementation trap. GCM never needs AES decrypt. Integrity-only is GMAC: everything is AAD. Why reusing an IV with the same key is a disaster. What a parallel GHASH datapath looks like and which lengths stress it. Lab 3.

### Day 4. MACsec frame and TX protection
Threat model, hop by hop, what is not hidden (DA and SA). CA, SC, SA, SCI, AN, SAK, SecY, KaY, controlled and uncontrolled ports. SecTAG byte by byte: EtherType 88E5; TCI bits V, ES, SC, SCB, E, C; AN; SL; PN; optional SCI. E/C meaning: 11 encrypted, 00 integrity only, 10 reserved for the KaY and not delivered to the controlled port. SL is the secure data length if under 48, else 0. AAD = DA + SA + SecTAG (+ the clear part). IV = SCI || PN. Confidentiality offsets 0, 30, 50. TX flow including no SA in use, frame too long, and PN 0xFFFFFFFF being legal once. Lab 4, decoding a frame by hand.

### Day 5. RX validation (the most important day)
The order of checks, as implemented in `macsec_rx_model`:
1. Not EtherType 88E5: strict drops (InPktsNoTag), otherwise deliver (InPktsUntagged)
2. E=1 and C=0: not delivered to the controlled port
3. SecTAG rules. Drop with InPktsBadTag if V=1, SC=1 with ES or SCB set, SL bits 7-8 set, PN=0 (non-XPN), or the length is inconsistent
4. SC and SA lookup. If missing: strict or C=1 drops (InPktsNoSAError), otherwise deliver (InPktsNoSA)
5. Replay pre-check: PN below the lowest acceptable PN is dropped (InPktsLate)
6. ICV check. Failure: strict or C=1 drops (InPktsNotValid), otherwise deliver (InPktsInvalid). Disabled mode with C=0 skips the check (InPktsUnchecked)
7. Success: update next PN and lowest PN, count InPktsOK, or InPktsDelayed if late with replay protection off

Stress these points: PN state moves only after a good ICV; a duplicate inside the replay window is accepted, because the window only checks the lower bound; counters are part of the specification. Explain that a pipelined design needs a second replay check after decryption, which the simple model does not need. Counter names changed between editions: Linux still uses InPktsNoSCI, InPktsUnknownSCI, InPktsNotUsingSA and InPktsUnusedSA where the 2018 edition has NoSAError and NoSA. Lab 5.

### Day 6. Keys, rekeying, XPN and system behaviour
MKA in 30 minutes: CAK, CKN, ICK, KEK, SAK, key server, EAPOL EtherType 0x888E, usually done in software, so the testbench plays this role. Hitless rekey order: install RX on all peers, switch TX, then retire the old SA. PN exhaustion time at different speeds and why XPN exists. XPN: 64-bit PN, only 32 bits sent, IV = (SSCI || PN) XOR salt, recovery rule (upper half +1 when bit 31 of the lowest acceptable PN is 1 and bit 31 of the received PN is 0), maximum replay window 2^30-1, no confidentiality offset. System topics: pause/PFC handling, PTP, VLAN tag in the clear as a vendor extension, MTU, reset during traffic, key zeroisation, bypass. Lab 6.

### Day 7. Verification plan and bug hunt
Subsystem UVM architecture: where the MAC VIP, MACsec reference model, key agent and scoreboards sit. A feature-to-test-to-coverage-to-check table with at least 30 rows. A covergroup set with sensible crosses. At least 8 SVA properties, including no IV reuse per key and no plaintext on a secured path. Why back-to-back loopback hides matching TX and RX bugs. Lab 7. A 20-question mock review with model answers. A "first two weeks on the project" checklist.

### Reference view
SecTAG cheat sheet, counter table, glossary, all links grouped by day, and 25 interview-style questions with short answers.

### Interactive tools (inside the page, plain JavaScript)
1. **Line-rate calculator**: speed, frame size, overhead; shows Mfps and the percentage lost
2. **SecTAG decoder**: paste hex, get fields and any rule broken
3. **RX decision explorer**: pick validate mode, C bit, SA present, ICV good or bad, PN position; shows the path, the counter and deliver or drop. It must agree with `macsec_rx_model`
4. **Replay window visualiser**: send PNs in any order and watch next PN and lowest PN move

## 5. Lab 7 design: hunt eight planted bugs

- `macsec_rx_dut.sv`: a behavioural RX block with 64-bit AXI-Stream in and out, store-and-forward, a simple configuration interface and counter outputs. A `+BUG=n` plusarg turns on one bug; `+BUG=0` is clean.
- `macsec_uvm_pkg.sv` and `lab7_tb.sv`: a compact UVM bench with agent, scoreboard using `macsec_rx_model`, coverage, a good-traffic sequence and an error-injection sequence.

Planted bugs:
1. Next PN is updated before the ICV check
2. Replay window comparison is off by one
3. Short length is ignored, so padding is not stripped
4. Only the upper 64 bits of the ICV are compared
5. In check mode the C bit is ignored, so bad encrypted frames are delivered
6. The V bit is not checked, so the wrong counter increments
7. The last byte is wrong when the data length mod 16 is 1
8. Only AN[0] is used for SA lookup, so AN 2 and 3 alias to 0 and 1

Required result: the clean DUT passes, and each bug is caught by the full test. The course page lists the symptoms only, with the bug identities behind a reveal button. If UVM will not run in the free simulator, say so clearly and check it at least with a compiler or linter such as `pyslang`.

## 6. Page format

- One self-contained HTML file, all CSS and JavaScript inline, opens by double-click with no server. Fonts may come from Google Fonts with good fallbacks.
- Fixed left sidebar (about 240px) with one entry per view, and a hamburger menu on phones. One view visible at a time, with previous and next buttons.
- Progress bar in the header and a visited tick per day, saved in `localStorage` inside try/catch.
- Light theme only: background #f9f8f6, surface #ffffff, border #e2e0db, primary #1a4fa0, accent #0e7d6e, code background #f4f3ef, text #1c1c1e, muted #5c5c66, good #e8f5e9 / #2e7d32, bad #fdecea / #c62828, hint #fff8e1.
- Fonts: IBM Plex Sans for headings, Source Serif 4 for body, JetBrains Mono for code.
- Code blocks have highlighting and a copy button. Paragraphs of 3 sentences at most. Plain English, no filler.
- SVG diagrams: signal names on the left, clock in primary, asserted signals in accent, errors in the bad colour, every block and arrow labelled.

## 7. References

Use these links. If you add others, open them first. Never invent a URL. If this machine has no web access, use the list as it is and say so.

**Ethernet**
- Ben Eater networking series: https://eater.net/inet and https://www.youtube.com/playlist?list=PLowKtXNTBypH19whXTVoG3oKSuOcw_XeW
- Ben Eater on CRC: https://eater.net/crc
- Ethernet frame: https://en.wikipedia.org/wiki/Ethernet_frame
- Flow control: https://en.wikipedia.org/wiki/Ethernet_flow_control
- UBC lecture notes: https://people.ece.ubc.ca/~edc/3525.fall2022/lec10.pdf
- AXI-Stream specification: https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c
- AMD 10G/25G AXI-Stream TX interface: https://docs.amd.com/r/en-US/pg210-25g-ethernet/AXI4-Stream-Interface-TX
- Open-source Ethernet MACs: https://github.com/alexforencich/verilog-ethernet

**AES-GCM**
- NIST SP 800-38D: https://csrc.nist.gov/pubs/sp/800/38/d/final
- Computerphile "AES GCM" (18 min, search YouTube by title); summary: https://rosetta.to/u/computerphile/aes-gcm-advanced-encryption-standard-in-galois-counter-mode-computerphile

**MACsec**
- IEEE 802.1AE home, with links to the free IEEE Get downloads: https://1.ieee802.org/security/802-1ae/
- 802.1AE-2018 on IEEE Xplore: http://ieeexplore.ieee.org/document/8585421/
- MACsec GCM-AES test vectors: https://grouper.ieee.org/groups/802/1/files/public/docs2011/bn-randall-test-vectors-0511-v1.pdf
- Sample packets: https://grouper.ieee.org/groups/802/1/files/public/docs2011/bn-hutchison-macsec-sample-packets-0511.pdf
- XPN draft text: https://grouper.ieee.org/groups/802/1/files/public/docs2011/new-seaman-1AEbt-extended-packet-numbering-1111-v03.pdf
- Intel MACsec FPGA IP, a public guide to a real MACsec IP. Packet discard: https://www.intel.com/content/www/us/en/docs/programmable/736108/current/packet-discard.html PDU validation: https://intel.com/content/www/us/en/docs/programmable/736108/current/pdu-validation.html
- Intel MACsec system design, simulation test cases: https://intel.com/content/www/us/en/docs/programmable/767516/23-4/simulation-test-cases.html
- MKA key hierarchy: https://www.intel.com/content/www/us/en/docs/programmable/767516/23-4/macsec-key-agreement-protocol.html
- MKA exchange on the wire: https://community.cisco.com/t5/networking-knowledge-base/mka-macsec-key-agreement-exchange-on-the-wire/ta-p/4436083
- Linux driver, good for reading the RX logic: https://github.com/torvalds/linux/blob/master/drivers/net/macsec.c

**Verification**
- UNH-IOL MACsec conformance suite, a ready source of test ideas: https://www.iol.unh.edu/sites/default/files/testsuites/bfc/MACSec.op.test.suite.pdf
- Why back-to-back validation falls short: https://www.keysight.com/blogs/en/tech/traf-gen/2020/08/03/macsec-hardware-testingwhy-back-to-back-validation-falls-short
- Cadence on MACsec verification: https://community.cadence.com/cadence_blogs_8/b/fv/posts/enhancing-ethernet-security-with-macsec
- Cadence and Rianta 800G MACsec: https://www.cadence.com/zh_TW/home/resources/white-papers/800g-ethernet-macsec-integration-and-verification-wp.html

## 8. Accuracy rules and final checks

- The published standard wins over this file. Where the standard, Linux and the model differ, say so on the page and tell him to check his IP's specification. Known differences:
  - A short frame with extra padding after the ICV: the model accepts it up to 60 bytes, Linux drops it as a bad tag
  - XPN recovery: the draft text compares with the lowest acceptable PN, Linux with the next PN
- Do not copy text or figures from the standard or any website. Explain in your own words and draw your own diagrams.
- Do not claim anything was tested unless you ran it. Label code that was only compiled.

Before finishing, confirm:
- [ ] All labs pass, and lab 7 catches all eight bugs and passes clean
- [ ] Code shown in the page matches the lab files, and expected outputs are pasted from real runs
- [ ] Every number on the page has been recomputed
- [ ] Every quiz key is right and only one option is correct
- [ ] The RX explorer agrees with `macsec_rx_model` for every combination
- [ ] No console errors; navigation, hints, quizzes and progress work
- [ ] Screenshots checked at 1280px and 380px wide, with nothing overflowing
