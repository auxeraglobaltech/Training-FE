"""Course content, days 4-5."""
from svg import frame, wave, figure, svg, box, arrow, esc

DAY4 = dict(
    id="d4", title="Day 4. MACsec frame and TX protection",
    objectives=[
        "Explain what MACsec protects, hop by hop, and what stays visible.",
        "Decode a SecTAG byte by byte: TCI bits, AN, SL, PN, SCI.",
        "Build the AAD and IV for a frame and apply the confidentiality offset.",
        "Walk the TX flow, including no SA, frame too long and the last PN.",
    ],
    timetable=[("Read: concepts on this page", 70), ("Read: Hutchison sample packets", 30),
               ("Lab 4: decode frames by hand", 60), ("Activity, decoder tool, quiz", 30), ("Recall: draw the SecTAG", 15)],
    know="""<p>You built a Key Manager sideload: keys reach the engine without software reading them back. MACsec SAKs should travel the same way, and the per-SA key slot is the "context" that the frame's AN selects.</p>
<p>Your SEQ_ID logic numbered every DMA descriptor. The MACsec Packet Number (PN) does the same for frames, and it also feeds the IV, so it must never repeat under one key.</p>""",
    concepts=lambda: f"""
<h3>Threat model</h3>
<p>MACsec protects one link at a time. Each MACsec-capable bridge or end station removes protection on receive and adds it again on transmit, so a frame is in clear text inside every switch on the path.</p>
<p>It stops eavesdropping, tampering, replay and injection on the wire. It does not hide who talks to whom: DA and SA stay in clear, and the frame length is visible.</p>
{figure(svg(720, 150, box(20,50,120,44,'Host A','SecY') + arrow(140,72,270,72,'protected link 1') + box(270,40,160,64,'Bridge','decrypt, switch, re-encrypt','acc') + arrow(430,72,580,72,'protected link 2') + box(580,50,120,44,'Host B','SecY') + '<text x="350" y="128" class="ss" text-anchor="middle">Different SAK per link. Inside the bridge the frame is plain text.</text>', 'Hop-by-hop protection'),
 'Figure 4.1. Hop by hop. Each link has its own connectivity association and keys.')}

<h3>The vocabulary</h3>
<table class="t"><tr><th>Term</th><th>Meaning</th></tr>
<tr><td>CA</td><td>Connectivity association: the set of stations that share a key on one LAN.</td></tr>
<tr><td>SC</td><td>Secure channel: one direction from one transmitter. Each transmitter owns one TX SC; a receiver keeps one RX SC per peer.</td></tr>
<tr><td>SCI</td><td>64-bit SC identifier: the 48-bit MAC address plus a 16-bit port number.</td></tr>
<tr><td>SA, AN</td><td>Secure association: one key on one SC. The 2-bit AN in every frame picks one of up to four SAs.</td></tr>
<tr><td>SAK</td><td>Secure association key, 128 or 256 bits, used by GCM.</td></tr>
<tr><td>SecY</td><td>The data plane: protects and validates frames. This is what you will verify.</td></tr>
<tr><td>KaY</td><td>Key agreement entity: runs MKA and installs SAKs. Usually software.</td></tr>
<tr><td>Controlled / uncontrolled port</td><td>The client sees protected traffic on the controlled port. Key agreement (EAPOL) uses the uncontrolled port.</td></tr></table>

<h3>The MACsec frame</h3>
{figure(frame([("DA","6",6,"hdr"),("SA","6",6,"hdr"),("SecTAG","8 or 16",12,"sec"),("Secure data","user data from EtherType on",30,"data"),("ICV","16",10,"icv")], title="MACsec frame (no FCS shown)"),
 'Figure 4.2. The SecTAG goes between SA and the user data. The user EtherType becomes part of the secure data and is encrypted.')}
<p>Overhead per frame: 8 bytes of SecTAG without SCI, 16 with SCI, plus the 16-byte ICV. So 24 or 32 bytes.</p>

<h3>SecTAG byte by byte</h3>
{figure(svg(720, 170, ''.join(box(20+80*i, 30, 76, 40, t, s, k) for i,(t,s,k) in enumerate([("88","Ether","sec"),("E5","Type","sec"),("TCI/AN","1 B","acc"),("SL","1 B","sec"),("PN","4 B","sec"),("SCI","8 B opt.","dim")])) + ''.join(box(20+85*i, 105, 80, 34, t, '', k) for i,(t,k) in enumerate([("V  b7","err"),("ES b6","hdr"),("SC b5","hdr"),("SCB b4","hdr"),("E  b3","acc"),("C  b2","acc"),("AN b1:0","hdr")])) + '<text x="20" y="160" class="ss">TCI/AN byte, most significant bit first. V must be 0 (drawn in red).</text>', 'SecTAG layout'),
 'Figure 4.3. SecTAG layout and the TCI/AN byte.')}
<ul>
<li><b>V</b>: version, must be 0.</li>
<li><b>ES</b>: end station. The SCI is the source MAC plus port 0001, so it is not sent.</li>
<li><b>SC</b>: the 8-byte SCI is present. SC=1 with ES or SCB set is invalid.</li>
<li><b>SCB</b>: single copy broadcast (EPON). Port 0000, SCI not sent.</li>
<li><b>E, C</b>: 11 = encrypted. 00 = integrity only. 10 = reserved for the KaY and never delivered to the controlled port. The default cipher suite does not produce E=0, C=1; check your IP's specification for it.</li>
<li><b>AN</b>: which of the four SAs.</li>
<li><b>SL</b>: short length. The number of secure data bytes if fewer than 48, otherwise 0. The top two bits must be 0.</li>
<li><b>PN</b>: 32-bit packet number, big-endian. 0 is not a legal PN.</li>
</ul>
<p>SL exists because the MAC pads short frames after the ICV. Without SL, the receiver could not tell where the secure data ends.</p>

<h3>AAD, IV and the confidentiality offset</h3>
<p>The AAD is DA + SA + SecTAG, plus any secure data that is sent in clear. The IV is SCI || PN (64 + 32 bits). The SCI is used in the IV even when it is not in the frame.</p>
<p>The confidentiality offset (0, 30 or 50 bytes) leaves the first bytes of user data readable, for example so a switch can still see an IP header. Those clear bytes move into the AAD. Integrity-only is the extreme case: all user data is AAD.</p>

<h3>Worked example: decoding the IEEE 60-byte vector</h3>
<pre class="out">D609B1F056637A0D46DF998D  88E5 2E 00 B2C28465 12153524C0895E81  701AFA1C...713D  4F8D55E7...B880
DA          SA            EtherType  TCI/AN SL  PN       SCI                secure data(48)   ICV(16)</pre>
<p>2E = 0010 1110: V=0, ES=0, SC=1, SCB=0, E=1, C=1, AN=2. SL = 00 because the secure data is 48 bytes, not fewer.</p>
<p>PN = B2C28465 and SCI = 12153524C0895E81, so the IV is 12153524C0895E81 B2C28465. That is exactly the IV in lab 3.</p>
<div class="tool" id="tool-sectag"></div>

<h3>The TX flow</h3>
{figure(svg(720, 220, box(10,20,130,40,'Frame from client') + arrow(140,40,180,40,'') + box(180,20,130,40,'protect enabled?','') + arrow(245,60,245,95,'no') + box(185,95,120,36,'send untagged','OutPktsUntagged','dim') + arrow(310,40,350,40,'yes') + box(350,20,130,40,'SA in use?','') + arrow(415,60,415,95,'no') + box(355,95,120,36,'discard','never in clear','err') + arrow(480,40,520,40,'yes') + box(520,20,180,40,'too long with +32 B?','') + arrow(610,60,610,95,'yes') + box(550,95,120,36,'discard','OutPktsTooLong','err') + arrow(700,40,700,160,'no',lx=712,ly=105) + box(520,160,190,44,'add SecTAG, encrypt, ICV','next PN = PN + 1','acc') + box(250,160,220,44,'PN was FFFFFFFF?','then SA stops after this frame','icv') + arrow(520,182,470,182,''), 'TX flow'),
 'Figure 4.4. TX flow. A missing key never leads to clear-text transmission. The last PN is used once, then the SA stops.')}
<p>The frame-too-long check (OutPktsTooLong) is part of the standard's TX behaviour but is not in <code>macsec_tx_model</code>. Check how your IP measures the limit.</p>
<p>The last PN, FFFFFFFF, is legal and is used exactly once. After it the SA must stop, because the next frame would reuse an IV. Lab 4 checks both halves.</p>
""",
    lab_intro="""<p>Lab 4 protects the IEEE 60-byte frame with SCI and AN 2 and checks the ICV against the published value. It then prints the same frame as integrity only, with confidentiality offset 30, and short with ES=1. Read each printout and decode the TCI byte by hand before looking at the decoded line.</p>""",
    lab_run="make lab4",
    lab_out="lab4_protect",
    lab_note="",
    turns=[
        "Before running, predict the SL value for the 40-byte ES=1 frame. Check it against the printout.",
        "Set <code>conf_offset = 50</code> and show that bytes 0-49 of the user data are readable on the wire while the ICV still changes when you flip any of them.",
        "Make the TX model count OutPktsTooLong: discard when the protected frame exceeds 1518 bytes. Write a directed test for 1486 and 1487 bytes of DA-to-data input.",
    ],
    activity=dict(
        problem="Decode this SecTAG and say how long the secure data is if the whole frame (no FCS) is 64 bytes: 88E5 0C 24 00000017",
        hint="0C = 0000 1100. Check the SC bit first: is there an SCI? Then use SL.",
        solution="0C: V=0, ES=0, SC=0, SCB=0, E=1, C=1, AN=0. No SCI, so the SecTAG is 8 bytes. SL = 0x24 = 36, so there are 36 bytes of secure data.\n12 + 8 + 36 + 16 = 72 bytes, which is more than 64, so this frame is inconsistent: the length check fails and RX drops it as a bad tag. With SL=0x1C (28) it would be 12+8+28+16 = 64 exactly.",
    ),
    quiz=[
        ("A frame has TCI/AN = 0x2D. Which statement is right?",
         ["SC=1, E=1, C=1, AN=1: an encrypted frame with an SCI", "ES=1, E=1, C=0, AN=1: reserved for the KaY", "SC=1, E=0, C=1, AN=3: an integrity-only frame", "V=1: the frame has a bad version and is dropped"], 0,
         "0x2D = 0010 1101: SC=1, E=1, C=1, AN=01."),
        ("The secure data is 50 bytes long. What is SL?",
         ["0", "50", "48", "2"], 0,
         "SL carries the length only when it is below 48. For 48 or more it is 0."),
        ("What is the IV for a non-XPN frame?",
         ["SCI followed by the 32-bit PN", "The PN followed by the SCI and zeros", "SA MAC address followed by PN and AN", "The SAK salt XORed with the PN"], 0,
         "96 bits: 64-bit SCI, then the 32-bit PN. The salt is XPN only."),
        ("The TX SA has next PN = FFFFFFFF. What happens on the next two frames?",
         ["The first is sent with PN FFFFFFFF; the second is not sent", "Both are sent; the second wraps to PN 00000000", "Neither is sent, because FFFFFFFF is reserved", "The first is sent; the second goes out untagged"], 0,
         "FFFFFFFF is legal once. Wrapping would reuse an IV; sending in clear would defeat MACsec."),
        ("With confidentiality offset 30, which bytes are in the AAD?",
         ["DA, SA, SecTAG and the first 30 bytes of user data", "DA, SA and the SecTAG only, never any user data", "The first 30 bytes of user data and the ICV", "Everything after byte 30 of the secure data"], 0,
         "Bytes sent in clear must still be authenticated, so they join the AAD."),
    ],
    practices=[
        ("Check that a frame is never sent untagged when protection is on and the SA is missing or exhausted.",
         "Only check the encrypted output of frames that were sent.",
         "The dangerous failure is the frame you did not expect to see: clear text on a secured port."),
        ("Decode one frame of each TCI combination by hand once, and compare with the model.",
         "Trust the model's SecTAG builder without reading a frame.",
         "Bit order inside the TCI byte is easy to reverse in both the model and the RTL."),
        ("Test SL at secure data lengths 0, 1, 47 and 48.",
         "Use only frames of 64 bytes or more.",
         "The SL boundary is at 47/48 and the padding interaction only appears below 60 bytes."),
    ],
    ask=[
        "Which confidentiality offsets and cipher suites are supported, and per SC or per SecY?",
        "What does the TX path do when the SA is exhausted or missing: stall, drop, or raise an interrupt?",
        "How is OutPktsTooLong measured: against which maximum frame size, and is it configurable?",
    ],
    reading=[
        ("IEEE 802.1AE home (free IEEE Get downloads)", "https://1.ieee802.org/security/802-1ae/", "Get the 2018 edition; read the SecTAG and secure frame generation clauses", 40),
        ("802.1AE-2018 on IEEE Xplore", "http://ieeexplore.ieee.org/document/8585421/", "Same document, for reference", 0),
        ("MACsec sample packets (Hutchison)", "https://grouper.ieee.org/groups/802/1/files/public/docs2011/bn-hutchison-macsec-sample-packets-0511.pdf", "Decode two packets by hand", 30),
        ("Intel MACsec IP: PDU validation", "https://intel.com/content/www/us/en/docs/programmable/736108/current/pdu-validation.html", "How a real IP checks the SecTAG", 10),
    ],
)

DAY5 = dict(
    id="d5", title="Day 5. RX validation (the most important day)",
    objectives=[
        "Recite the RX check order and the counter each exit hits.",
        "Explain why PN state may only move after a good ICV.",
        "Predict replay-window behaviour, including accepted duplicates.",
        "Know where the model, Linux and the standard differ, and why a pipelined RX needs a second replay check.",
    ],
    timetable=[("Read: concepts on this page", 70), ("Explore: RX decision and replay tools", 30),
               ("Lab 5 and your-turn tasks", 70), ("Activity and quiz", 25), ("Recall: write the 7 steps", 15)],
    know="""<p>On the DMA engine a CRC failure dropped the descriptor with zero side effects: no write, no counter except the error counter, no SEQ_ID advance. An ICV failure is the same: drop, count, and the PN state must not move.</p>
<p>Your SEQ_ID anti-replay rejected old sequence numbers. The MACsec replay window is the same check with one twist: it only checks a lower bound.</p>""",
    concepts=lambda: f"""
<h3>The order of checks</h3>
<p>This is the order in <code>macsec_rx_model</code>. Each exit increments exactly one counter.</p>
<ol>
<li><b>Not EtherType 88E5.</b> Strict mode drops (InPktsNoTag); check and disabled modes deliver (InPktsUntagged).</li>
<li><b>E=1, C=0.</b> Reserved for the KaY, not delivered to the controlled port.</li>
<li><b>SecTAG rules.</b> Drop with InPktsBadTag if V=1, SC=1 with ES or SCB, SL top bits set, PN=0 (non-XPN), or the length is inconsistent.</li>
<li><b>SC and SA lookup.</b> If missing: strict or C=1 drops (InPktsNoSAError); otherwise deliver (InPktsNoSA).</li>
<li><b>Replay pre-check.</b> PN below the lowest acceptable PN, with replay protection on: drop (InPktsLate).</li>
<li><b>ICV check.</b> Failure: strict or C=1 drops (InPktsNotValid); otherwise deliver (InPktsInvalid). Disabled mode with C=0 skips the check (InPktsUnchecked).</li>
<li><b>Success.</b> Update next PN and lowest PN, then count InPktsOK, or InPktsDelayed if the frame was late and replay protection is off.</li>
</ol>
{figure(svg(720, 458, box(10,10,180,44,'EtherType 88E5?','') + arrow(190,32,260,32,'no') + box(260,10,440,44,'strict: NoTag, drop','else: Untagged, deliver','dim') + arrow(100,54,100,66,'') + '<text x="110" y="64" class="ss">yes</text>' + box(10,66,180,44,'E=1 and C=0?','') + arrow(190,88,260,88,'yes') + box(260,66,440,44,'KaY frame','not delivered to the controlled port','dim') + arrow(100,110,100,122,'') + '<text x="110" y="120" class="ss">no</text>' + box(10,122,180,44,'SecTAG valid?','') + arrow(190,144,260,144,'no') + box(260,122,440,44,'BadTag, drop','V, ES/SCB with SC, SL, PN=0, length','err') + arrow(100,166,100,178,'') + '<text x="110" y="176" class="ss">yes</text>' + box(10,178,180,44,'SC and SA found?','') + arrow(190,200,260,200,'no') + box(260,178,440,44,'strict or C=1: NoSAError, drop','else: NoSA, deliver','err') + arrow(100,222,100,234,'') + '<text x="110" y="232" class="ss">yes</text>' + box(10,234,180,44,'PN >= lowest PN?','') + arrow(190,256,260,256,'no') + box(260,234,440,44,'replay on: Late, drop','replay off: continue as late','err') + arrow(100,278,100,290,'') + '<text x="110" y="288" class="ss">yes</text>' + box(10,290,180,44,'disabled and C=0?','') + arrow(190,312,260,312,'yes') + box(260,290,440,44,'no ICV check: Unchecked, deliver','Delayed if late','dim') + arrow(100,334,100,346,'') + '<text x="110" y="344" class="ss">no</text>' + box(10,346,180,44,'ICV good?','') + arrow(190,368,260,368,'no') + box(260,346,440,44,'strict or C=1: NotValid, drop','else: Invalid, deliver (PN not moved)','err') + arrow(100,390,100,402,'') + '<text x="110" y="400" class="ss">yes</text>' + box(10,402,690,44,'update next PN and lowest PN','OK, or Delayed if late (replay off); deliver','acc'), 'RX decision flow'),
 'Figure 5.1. RX decision flow. Red exits drop the frame. Only the final success path may update the PN state.')}
<div class="tool" id="tool-rxexplorer"></div>

<h3>Three things to stress</h3>
<p><b>PN state moves only after a good ICV.</b> Otherwise an attacker sends one forged frame with PN = 2<sup>32</sup>-1, the receiver moves its window there, and every real frame after it is "late". One bad frame would kill the link.</p>
<p><b>A duplicate inside the window is accepted.</b> The window only checks a lower bound: PN &gt;= next PN - window. There is no bitmap of seen PNs as in IPsec, so a replayed frame inside the window passes.</p>
<p>Window 0 means strict ordering.</p>
<p><b>Counters are part of the specification.</b> Two designs that deliver and drop the same frames but count differently are not equivalent. Your scoreboard must compare counters per frame, not only data.</p>

<h3>The replay window</h3>
<p>After a good frame with PN p: next PN = max(next PN, p+1) and lowest PN = max(lowest PN, next PN - window). A frame is late if PN &lt; lowest PN.</p>
{figure(svg(720, 200, ''.join(f'<rect x="{40+60*i}" y="50" width="56" height="36" rx="4" fill="{"#fdecea" if i<4 else ("#e0f2ef" if i<6 else "#ffffff")}" stroke="#8a877f"/><text x="{68+60*i}" y="73" class="sl" text-anchor="middle">{i+1}</text>' for i in range(10)) + '<text x="40" y="40" class="st">Window 2, after PN 6 was accepted: next PN 7, lowest PN 5</text>' + arrow(308,124,308,90,'') + '<text x="308" y="140" class="ss" text-anchor="middle">lowest PN = 5</text>' + arrow(428,124,428,90,'') + '<text x="428" y="140" class="ss" text-anchor="middle">next PN = 7</text>' + '<text x="40" y="180" class="ss">PN 1-4 (red): late, dropped.   PN 5-6 (green): accepted again as duplicates.   PN 7 and up: new.</text>', 'Replay window'),
 'Figure 5.2. Window 2 after PN 6. PN 5 and PN 6 would be accepted again; PN 4 is late.')}
<p>Worked example, as in lab 5 with window 2: PN 6 arrives first, so next PN = 7 and lowest PN = 5. PN 5 is on the edge and accepted.</p>
<p>PN 4 is late. PN 5 again is accepted, because it is inside the window.</p>
<div class="tool" id="tool-replay"></div>

<h3>Counter names across editions and Linux</h3>
<table class="t"><tr><th>Event</th><th>802.1AE-2018 (this course)</th><th>Linux / older name</th></tr>
<tr><td>Unknown SC or SA, dropped</td><td>InPktsNoSAError</td><td>InPktsNoSCI / InPktsNotUsingSA</td></tr>
<tr><td>Unknown SC or SA, delivered</td><td>InPktsNoSA</td><td>InPktsUnknownSCI / InPktsUnusedSA</td></tr></table>
<p>Linux keeps the older per-SC and per-SA names. When you map your IP's registers to the standard, write the mapping down and review it with the designers.</p>

<h3>Where model, Linux and the standard differ</h3>
<ul>
<li><b>Padding after the ICV.</b> A short frame (SL != 0) with extra bytes after the ICV: the model accepts it as long as the frame is at most 60 bytes (MAC padding). Linux drops it as a bad tag.</li>
<li><b>SL from 48 to 63.</b> The model only rejects SL with the top two bits set, so SL 48-63 passes if the length matches. Linux rejects any SL of 48 or more.</li>
</ul>
<p>Check your IP's specification for both. The published standard wins over this course, the model and Linux.</p>

<h3>Pipelined RX: the second replay check</h3>
<p>The model checks replay, then decrypts, then updates the PN, all in one step. A real pipeline has several frames in flight. Two frames with the same PN can both pass the early check before either has updated the state.</p>
<p>So a pipelined design repeats the replay check after decryption, against the latest state, before it commits. Verification needs back-to-back duplicates and reordered frames to hit that window.</p>
{figure(wave([("clk","clk",[]),("frame A pn=9","bit",list("01111100")),("frame B pn=9","bit",list("00111110")),("pre-check","bus",["","A ok","B ok","","","","",""]),("commit","bus",["","","","","A: next=10","!B: dup","",""])], 8, "Two frames with the same PN in a 4-stage pipeline"),
 'Figure 5.3. B passes the early check before A commits. Without a second check at commit time, B is accepted too.')}
""",
    lab_intro="""<p>Lab 5 walks 24 directed scenarios through <code>macsec_rx_model</code>: replays, late frames, flipped bits, bad tags, unknown SA and SCI, KaY frames, check mode and window behaviour. Each line shows the counter hit and deliver or drop.</p>
{{CODE:rx_replay}}""",
    lab_run="make lab5",
    lab_out="lab5_rx_validate",
    lab_note="",
    turns=[
        "Move the PN update in <code>check()</code> above the ICV check. Which scenario fails first, and what is the symptom?",
        "Add a scenario: window 4, frames PN 10, 8, 8, 6, 5. Predict each result, then run it.",
        "Add the Linux rule (drop SL of 48 or more) behind a <code>linux_sl</code> switch and write the scenario that tells the two apart.",
    ],
    activity=dict(
        problem="Strict mode, window 0. Frames arrive with PN 1, 2, then a frame with PN 3 and a bad ICV, then a good frame with PN 3, then PN 2 again. Give the counter for each frame.",
        hint="With window 0, lowest PN = next PN. A bad ICV moves nothing.",
        solution="PN 1: OK (next 2, lowest 2). PN 2: OK (next 3, lowest 3).\nPN 3 bad ICV: NotValid, dropped, state unchanged. PN 3 good: OK (next 4, lowest 4). PN 2 again: 2 < 4, Late, dropped.",
    ),
    quiz=[
        ("Check mode, C=1, the ICV check fails. What happens?",
         ["Dropped, counted InPktsNotValid", "Delivered, counted InPktsInvalid", "Dropped, counted InPktsBadTag", "Delivered, counted InPktsUnchecked"], 0,
         "C=1 means the data was changed (encrypted); it cannot be delivered if it fails, even in check mode."),
        ("Window 4. Next PN is 20 and lowest PN is 16. A good frame with PN 17 arrives for the second time. Result?",
         ["Accepted as InPktsOK: duplicates inside the window pass", "Dropped as InPktsLate because PN 17 was seen before", "Dropped as InPktsNotValid because the PN repeats", "Accepted as InPktsDelayed because it is out of order"], 0,
         "Only PN < lowest PN is late. There is no record of PNs already seen."),
        ("Why must a frame with a bad ICV not update next PN?",
         ["A forged high PN would make every later real frame late", "The ICV covers the PN, so the PN cannot be read", "Next PN is only stored for frames with C=1", "The counter for bad frames would overflow"], 0,
         "That turns one forged frame into a denial of service."),
        ("Disabled mode, integrity-only frame (C=0), PN below the lowest PN, replay protect off. Counter?",
         ["InPktsDelayed", "InPktsUnchecked", "InPktsLate", "InPktsOK"], 0,
         "No ICV check in disabled mode with C=0, and a late frame with replay off is Delayed rather than Unchecked."),
        ("Which edition name matches Linux's InPktsNotUsingSA?",
         ["InPktsNoSAError", "InPktsNoSA", "InPktsNotValid", "InPktsUntagged"], 0,
         "NotUsingSA is the dropped case, which the 2018 edition calls NoSAError."),
    ],
    practices=[
        ("Compare the counter that each frame hits, frame by frame, against the model.",
         "Compare only delivered data and the final counter totals.",
         "Totals can match while two frames swap counters; per-frame checks show which frame went wrong."),
        ("After an ICV failure, send the good copy with the same PN and expect it to pass.",
         "Check only that the bad frame was dropped.",
         "The good copy is what proves the PN state did not move. Lab 7 bug 1 hides exactly here."),
        ("Send back-to-back duplicates and reordered PNs at full rate.",
         "Space duplicate frames far apart in time.",
         "Only frames close together are in the pipeline at once and reach the second replay check."),
    ],
    ask=[
        "Where exactly is the replay window enforced in the pipeline, and is there a check at commit time?",
        "Which counter names does the register map use, and is there a written mapping to 802.1AE-2018?",
        "How are short frames with padding after the ICV handled, and SL values from 48 to 63?",
    ],
    reading=[
        ("Intel MACsec IP: packet discard", "https://www.intel.com/content/www/us/en/docs/programmable/736108/current/packet-discard.html", "Whole page: discard reasons and counters", 10),
        ("Intel MACsec IP: PDU validation", "https://intel.com/content/www/us/en/docs/programmable/736108/current/pdu-validation.html", "Compare its order with the 7 steps", 10),
        ("Linux macsec.c", "https://github.com/torvalds/linux/blob/master/drivers/net/macsec.c", "Functions macsec_validate_skb, macsec_handle_frame and macsec_post_decrypt", 40),
        ("UNH-IOL MACsec conformance test suite", "https://www.iol.unh.edu/sites/default/files/testsuites/bfc/MACSec.op.test.suite.pdf", "The receive tests: turn each into a sequence", 30),
    ],
)
