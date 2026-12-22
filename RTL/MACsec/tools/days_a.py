"""Course content, days 1-3. HTML fragments; {{CODE:...}} / {{OUT:...}} are filled by build_page.py."""
from svg import frame, wave, figure, svg, box, arrow, esc

DAY1 = dict(
    id="d1", title="Day 1. Ethernet from zero",
    objectives=[
        "Name every field of an Ethernet frame, its size and its byte order on the wire.",
        "Explain the 64/1518/1522 byte limits, padding and who adds or strips the FCS.",
        "Compute and check a CRC-32 FCS, including the CBF43926 check value.",
        "Classify runt, oversize and bad-FCS frames the way a MAC does.",
    ],
    timetable=[("Read: concepts on this page", 60), ("Watch: Ben Eater networking + CRC", 50),
               ("Lab 1 and your-turn tasks", 70), ("Activity and quiz", 25), ("Recall: write the frame from memory", 15)],
    know="""<p>You verified a DMA engine that rejected bad CRCs with zero side effects. The Ethernet FCS is the same idea: a CRC-32 over the frame, checked by the receiving MAC, and a bad frame is dropped before anyone acts on it.</p>
<p>The new part is the wire format: fixed field order, a minimum size that forces padding, and a CRC that is bit-reflected.</p>""",
    concepts=lambda: f"""
<h3>Where Ethernet lives</h3>
<p>The MAC builds and checks frames. The PCS encodes them into line code (64b/66b at 10G and above). The PMA/PMD and the PHY put bits on copper or fibre.</p>
<p>MACsec sits inside the MAC layer, between the client and the MAC that adds the FCS. That is why MACsec never sees the FCS: the MAC adds it after protection and checks it before validation.</p>
{figure(svg(720, 215, box(20,30,140,50,'Client / NoC','AXI-Stream') + arrow(160,55,210,55,'frames') + box(210,30,140,50,'MACsec SecY','protect / validate','acc') + arrow(350,55,400,55,'frames') + box(400,30,120,50,'MAC','pad, FCS') + arrow(520,55,560,55,'') + box(560,30,140,50,'PCS / PMA / PHY','64b/66b, SerDes') + box(210,130,140,44,'Uncontrolled port','KaY / EAPOL','dim') + arrow(280,80,280,130,'bypass',lx=310,ly=110) + '<text x="20" y="200" class="ss">Bytes above the MAC have no preamble and no FCS. The MAC adds preamble, SFD, padding and FCS on TX and strips them on RX.</text>', 'MAC, PCS and PHY stack'),
 'Figure 1.1. Where MACsec sits. It works on frames without FCS; the MAC adds the FCS after protection.')}

<h3>The frame, field by field</h3>
<p>Every frame starts with 7 bytes of preamble (55) and a 1-byte start frame delimiter (D5). These two are physical-layer framing; the MAC client never sees them.</p>
<p>Then come DA (6), SA (6), EtherType or length (2), payload (46 to 1500) and FCS (4). After the frame the line stays idle for at least 12 byte times: the inter-packet gap.</p>
{figure(frame([("Preamble","7 B",7,"dim"),("SFD","1",2.5,"dim"),("DA","6 B",6,"hdr"),("SA","6 B",6,"hdr"),("Type","2",3,"hdr"),("Payload","46-1500 B",22,"data"),("FCS","4 B",4,"icv"),("IPG","12 B",8,"dim")], title="Ethernet frame on the wire"),
 'Figure 1.2. Grey parts belong to the PHY framing. The frame proper (DA to FCS) is 64 to 1518 bytes.')}
<p>Minimum frame: 6+6+2+46+4 = <b>64 bytes</b>. Maximum: 6+6+2+1500+4 = <b>1518 bytes</b>, or <b>1522</b> with one VLAN tag. Jumbo frames (often 9000-byte payload) are a vendor setting, not part of the base rule.</p>
<p>A payload shorter than 46 bytes is padded with zeros by the transmitting MAC. The receiver cannot tell padding from data, which is why upper layers carry their own length. Keep this in mind for MACsec: the Short Length field exists for exactly this reason.</p>

<h3>EtherType or length, VLAN, address types</h3>
<p>The 2 bytes after SA are a length if the value is 1500 or less and an EtherType if it is 1536 (0x0600) or more. Common EtherTypes: 0800 IPv4, 86DD IPv6, 0806 ARP, 8100 VLAN, 8808 MAC control, 888E EAPOL, 88E5 MACsec.</p>
<p>A VLAN tag inserts 4 bytes after SA: 8100, then 3 bits PCP (priority), 1 bit DEI and 12 bits VID. VID 0 and 4095 are reserved.</p>
<p>Bit 0 of the first DA byte is the group bit: 0 for unicast, 1 for multicast. All ones (FF-FF-FF-FF-FF-FF) is broadcast. Bit 1 marks a locally administered address.</p>

<h3>CRC-32: the rule</h3>
<p>The polynomial is 0x04C11DB7. Ethernet sends each byte least significant bit first, so implementations use the reflected form 0xEDB88320 and shift right.</p>
<p>Preset the register to all ones, process every byte, then invert the result. The 32-bit FCS is sent least significant byte first.</p>
<p>Check value: the CRC of the ASCII string "123456789" is <code>CBF43926</code>. A receiver can also run the CRC over frame plus FCS: for every good frame, <code>crc32()</code> as written here returns the constant <code>2144DF1C</code>. The register value just before the final inversion is <code>DEBB20E3</code>.</p>
{{{{CODE:crc32}}}}

<h3>Worked example: the FCS bytes</h3>
<p>Input "123456789" is the bytes 31 32 33 34 35 36 37 38 39. The CRC is CBF43926, so the four FCS bytes on the wire are <code>26 39 F4 CB</code>.</p>
<p>Lab 1 builds a 28-byte ARP payload. The MAC pads it to 46, so DA to padding is 60 bytes and the frame is 64 bytes with FCS. The run below prints those 64 bytes; the last four are the FCS.</p>

<h3>Error frames</h3>
<p>A <b>runt</b> is shorter than 64 bytes. An <b>oversize</b> frame is longer than 1518 (1522 tagged) when jumbo frames are off. A <b>bad FCS</b> frame has the right length but the CRC check fails.</p>
<p>A receiving MAC drops all three and counts them; the client sees nothing.</p>
{figure(frame([("DA","6",6,"hdr"),("SA","6",6,"hdr"),("Type","2",3,"hdr"),("Payload 26 B","< 46!",12,"err"),("FCS","4",4,"icv")], title="Runt: 44 bytes total, below the 64-byte minimum"),
 'Figure 1.3. A runt. The bad part is drawn in red: the payload was not padded, so the frame is too short.')}
""",
    lab_intro="""<p>Lab 1 checks the CRC against CBF43926, builds a padded ARP frame, then sends 500 random frames, some of them broken on purpose. It checks that every frame it calls good passes the FCS and size rules.</p>""",
    lab_run="make lab1",
    lab_out="lab1_eth_frame",
    lab_note="""<p>Under Verilator the counts differ (59 good, 441 broken). Verilator ignores <code>dist</code> weights and warns about it at build time, so the error mix is uniform. The self-check still passes.</p>""",
    turns=[
        "Change <code>crc32</code> to use the non-reflected polynomial 0x04C11DB7 with a left shift. Run lab 1 and watch the check value fail. Then explain why reflection matters on a wire that sends bit 0 first.",
        "Add an <code>ETH_JUMBO</code> error kind with a 9000-byte payload. Make the self-check accept it only when a new <code>jumbo_en</code> bit is set.",
        "Write a constraint so that 10% of frames are broadcast and 10% multicast. Count each type in the summary line.",
    ],
    activity=dict(
        problem="A frame arrives with DA, SA, EtherType 0800 and a 20-byte IPv4 header with no data. How many bytes does the transmitting MAC put on the wire from DA to FCS, and how many of them are padding?",
        hint="The minimum from DA to FCS is 64 bytes. Count the header bytes first: 6 + 6 + 2 + 20.",
        solution="DA+SA+Type+IPv4 = 34 bytes. The payload is 20 bytes, below the 46-byte minimum, so the MAC adds 26 bytes of padding.\nDA to padding is 60 bytes and the FCS makes it 64. The receiver cannot tell the 26 zero bytes from data; IPv4 uses its own Total Length field to ignore them.",
    ),
    quiz=[
        ("Which bytes does the CRC-32 FCS cover?",
         ["DA through the last payload or pad byte", "Preamble, SFD and everything after them", "Only the payload and the padding bytes", "DA through FCS including the FCS itself"], 0,
         "The FCS covers DA to the end of the data, padding included. Preamble and SFD are physical framing and are never part of the CRC."),
        ("A received frame has a 2-byte type/length field of 0x05DC. What does it mean?",
         ["A length field: 1500 bytes of payload follow", "An EtherType for an unknown protocol", "A VLAN tag with VID 0x5DC", "A reserved value that must be dropped"], 0,
         "Values up to 1500 (0x05DC) are lengths, values from 1536 (0x0600) are EtherTypes."),
        ("What is the largest legal frame with exactly one VLAN tag, FCS included?",
         ["1522 bytes", "1518 bytes", "1526 bytes", "1500 bytes"], 0,
         "1518 plus the 4-byte tag gives 1522."),
        ("Why does the code shift right and use 0xEDB88320?",
         ["Ethernet sends bit 0 of each byte first, so the CRC is reflected", "Shifting right is faster in hardware than shifting left", "0xEDB88320 is a stronger polynomial than 0x04C11DB7", "The FCS is sent most significant byte first"], 0,
         "0xEDB88320 is 0x04C11DB7 with its bits reversed. It is the same polynomial, written for LSB-first order."),
        ("A 40-byte frame with a correct CRC arrives at a MAC. What happens?",
         ["It is dropped as a runt and counted", "It is delivered because the CRC is good", "It is padded to 64 bytes and delivered", "It is passed up with an error flag only"], 0,
         "Anything under 64 bytes is a runt, whatever its CRC. Padding is only done by the transmitter."),
    ],
    practices=[
        ("Check the CRC implementation against the standard check value CBF43926 and against frames from another tool.",
         "Check the CRC only against your own reference model.",
         "Two copies of the same misunderstanding agree with each other. An external value catches reflection and byte-order mistakes."),
        ("Weight the random payload length towards 0, 45, 46, 47, 1499 and 1500.",
         "Pick lengths uniformly from 0 to 1500.",
         "Uniform lengths hit the padding boundary about once in 30 frames. The bugs live at the edges."),
        ("Inject errors from a field of the sequence item (err = BAD_FCS, RUNT ...) and keep legal traffic the default.",
         "Corrupt frames inside the driver with a random probability.",
         "The scoreboard must know what was broken on purpose. A hidden driver error looks exactly like a DUT bug."),
    ],
    ask=[
        "Does the MACsec block ever see the FCS, or does the MAC strip it before validation and add it after protection?",
        "Which jumbo size do we support, and is it configurable at run time?",
        "Who pads short frames on TX: the client, the MACsec block or the MAC?",
    ],
    reading=[
        ("Ben Eater: networking tutorial (page and playlist)", "https://eater.net/inet", "The videos on the Ethernet frame and the physical layer", 45),
        ("Ben Eater: networking playlist on YouTube", "https://www.youtube.com/playlist?list=PLowKtXNTBypH19whXTVoG3oKSuOcw_XeW", "Same series; pick up where the page leaves off", 0),
        ("Ben Eater: CRC", "https://eater.net/crc", "Whole page and video", 25),
        ("Wikipedia: Ethernet frame", "https://en.wikipedia.org/wiki/Ethernet_frame", "Sections on frame structure, Ethernet II and runt frames", 20),
        ("UBC lecture notes, lecture 10", "https://people.ece.ubc.ca/~edc/3525.fall2022/lec10.pdf", "Skim for the frame format", 15),
    ],
)

DAY2 = dict(
    id="d2", title="Day 2. Ethernet through a DV engineer's eyes",
    objectives=[
        "Match each MAC-PHY interface to its speed and data width.",
        "Drive and check a 64-bit AXI-Stream packet stream: tkeep, tlast, tuser, back-pressure.",
        "Compute frames per second at line rate and explain why MACsec must push back.",
        "Spot a testbench race and fix it with clocking blocks and output skew.",
    ],
    timetable=[("Read: concepts on this page", 60), ("Read: AXI-Stream and PG210 sections", 35),
               ("Lab 2 including the race story", 75), ("Activity and quiz", 25), ("Recall: draw a stalled last beat", 15)],
    know="""<p>You built an AXI circular buffer and verified FIFO back-pressure. AXI-Stream is the same valid/ready handshake with three packet signals added: tlast, tkeep and tuser.</p>
<p>MACsec adds up to 32 bytes to every frame. At line rate the output cannot keep up with the input, so the TX side must stall the client, just like a FIFO that fills.</p>""",
    concepts=lambda: f"""
<h3>MAC-PHY interfaces in one table</h3>
<table class="t"><tr><th>Interface</th><th>Speed</th><th>Data width and clock</th><th>Notes</th></tr>
<tr><td>MII</td><td>10/100M</td><td>4 bits at 2.5/25 MHz</td><td>TX_EN, RX_DV, RX_ER</td></tr>
<tr><td>GMII</td><td>1G</td><td>8 bits at 125 MHz</td><td>Same idea, wider</td></tr>
<tr><td>RGMII</td><td>1G</td><td>4 bits, both clock edges, 125 MHz</td><td>Fewer pins</td></tr>
<tr><td>SGMII</td><td>1G</td><td>Serial, 1.25 Gbaud 8b/10b</td><td>Carries GMII over SerDes</td></tr>
<tr><td>XGMII</td><td>10G</td><td>32 bits DDR at 156.25 MHz (64 bits SDR inside chips)</td><td>Per-lane control bit</td></tr>
<tr><td>XLGMII / CGMII</td><td>40G / 100G</td><td>64 bits (often wider inside chips)</td><td>Logical interface; real silicon uses wider buses</td></tr></table>
<p>On XGMII each byte lane has a control bit. With control set, the byte is a control character: Idle 07, Start FB, Terminate FD, Error FE.</p>
<p>Start may only appear in lane 0 (or lane 4 on a 64-bit bus), so the transmitter sometimes stretches the gap to align it. A Terminate can land in any lane, which is the XGMII version of a partial last beat.</p>
{figure(svg(720, 150, ''.join(box(20+80*i, 40, 76, 40, t, s, k) for i,(t,s,k) in enumerate([("FB","Start","acc"),("55","pre","dim"),("55","pre","dim"),("55","pre","dim"),("55","pre","dim"),("55","pre","dim"),("55","pre","dim"),("D5","SFD","dim")])) + '<text x="20" y="30" class="sl">One 64-bit XGMII word, lanes 0 to 7; control bit set on lane 0 only</text>' + '<text x="20" y="110" class="ss">Lane 0 carries Start (FB, control bit set). The next 6 bytes are preamble and the last is the SFD.</text><text x="20" y="128" class="ss">On the last word, Terminate (FD) follows the final FCS byte and Idle (07) fills the remaining lanes.</text>', 'XGMII start word'),
 'Figure 2.1. The XGMII start word: Start in lane 0, then preamble and SFD.')}

<h3>AXI-Stream packet rules</h3>
<p>A beat moves when tvalid and tready are both high on a rising edge. Once tvalid is high, the source must hold it and all data signals until the beat is taken.</p>
<p>Inside a packet every beat is full: tkeep is all ones. On the beat with tlast, tkeep marks the valid bytes from lane 0 upwards with no holes. tuser on the last beat usually flags a bad frame (FCS error or abort).</p>
{figure(wave([("clk","clk",[]),("tvalid","bit",list("01111110")),("tready","bit",list("01101110")),("tdata","bus",["","B0","B1","=","B2","B3","",""]),("tkeep","bus",["","FF","FF","=","FF","0F","",""]),("tlast","bit",list("00000100"))], 8, "64-bit AXI-Stream: a 28-byte frame with one stall"),
 'Figure 2.2. B1 is offered in cycle 2, but tready is low, so it must stay unchanged until cycle 3. The last beat B3 has tkeep 0F: 4 valid bytes, 3x8+4 = 28 bytes.')}
<p>Abort at end of packet: when the client or MAC finds an error after some bytes have already gone, it cannot take them back. It finishes the packet with tlast and sets tuser, and the receiver must discard the whole frame.</p>

<h3>Store-and-forward against cut-through</h3>
<p>Store-and-forward buffers the whole frame, checks it, then sends it. It costs a frame of latency and buffer, but bad frames never leave.</p>
<p>Cut-through starts forwarding before the end has arrived. It is faster but can only mark an error with tuser on the last beat. A MACsec RX block cannot release decrypted data before the ICV check unless it can still kill the frame at the end.</p>

<h3>Pause, PFC and PTP</h3>
<p>A pause frame has EtherType 8808, opcode 0001 and a 16-bit pause time in units of 512 bit times. Priority-based Flow Control (PFC) uses opcode 0101, a class-enable vector and eight timers, one per priority.</p>
<p>These MAC control frames are local to one link. In a MACsec system the MAC usually handles them before or outside the SecY, so they are not protected; check where your design puts them.</p>
<p>PTP (IEEE 1588) needs a timestamp taken as close to the wire as possible. MACsec delays frames by a variable amount, so timestamping and correction are system questions to settle early.</p>

<h3>Line-rate arithmetic</h3>
<p>Each frame costs its own bytes plus 8 bytes of preamble/SFD and 12 bytes of gap. At 100G with 64-byte frames that is 100e9 / (84 x 8) = <b>148.8 Mfps</b>.</p>
<p>MACsec with an SCI adds 16 bytes of SecTAG and 16 bytes of ICV. The same input frames now cost 116 bytes: 100e9 / (116 x 8) = <b>107.8 Mfps</b>, 27.6% fewer frames.</p>
<p>So MACsec cannot keep minimum-size line rate. The TX path must push back on the client, and the verification must prove that it stalls cleanly. For 1518-byte frames the loss is only 2.0%.</p>
<div class="tool" id="tool-linerate"></div>
""",
    lab_intro="""<p>Lab 2 drives 200 random frames over a 64-bit AXI-Stream with about 30% stalls and checks every byte at the far end. Four SVA properties enforce the stream rules. It also prints the line-rate numbers above.</p>
<h4>The race that made lab 2 fail</h4>
<p>The first version reported "frame 1 mismatch" in Verilator and passed in Xcelium. The driver, the ready generator and the monitor all ran on a plain <code>@(posedge clk)</code>.</p>
<p>A trace showed the cause. At one edge, after the driver resumed, the monitor already saw the next beat: the beat accepted at that edge was never captured.</p>
<p>The driver had scheduled the next beat with <code>&lt;=</code>, and Verilator committed that update before the monitor's body ran. Xcelium happened to run the monitor first.</p>
<p>The fix: every reader samples through a clocking block (<code>#1step</code>, the value just before the edge) and every writer changes its signals <code>#1</code> after the edge. Clocking-block <em>outputs</em> were tried first. Verilator 5.38 applied a clocking drive issued in the same time step as the event one cycle late, so the writers use an explicit <code>#1</code> instead.</p>
{{CODE:lab2_core}}""",
    lab_run="make lab2            # also: make lab2 SIM=verilator",
    lab_out="lab2_axis",
    lab_note="""<p>Checked on 10 seeds in each simulator: Xcelium 25.03 and Verilator 5.38. No mismatches and no assertion failures.</p>""",
    turns=[
        "Change the receiver to ready 30% of the time instead of 70%. Confirm that the stall count rises and nothing else changes.",
        "Add a fifth assertion: tuser may only be high on a beat with tlast.",
        "Go back to plain <code>@(posedge clk)</code> in the monitor only (keep the #1 writers). Explain why it now passes in both simulators: nothing changes AT the edge any more.",
    ],
    activity=dict(
        problem="A 10G MACsec TX block receives back-to-back 64-byte frames and adds 32 bytes to each. Its output runs at exactly line rate. For how many input frames out of every 100 must it stall the client?",
        hint="Compare frames per second in and out. In: 10e9 / (84 x 8). Out: 10e9 / (116 x 8).",
        solution="In: 14.88 Mfps. Out: 10.78 Mfps, which is 72.4% of the input rate.\nSo about 27.6 frames out of every 100 must wait. A buffer cannot absorb that forever: either tready drops or frames are lost. The bench needs a check that no frame is lost under sustained minimum-size traffic.",
    ),
    quiz=[
        ("On a 64-bit AXI-Stream, the last beat of a 61-byte frame has which tkeep?",
         ["8'h1F", "8'hF8", "8'h3F", "8'h07"], 0,
         "61 = 7 x 8 + 5. The last beat has 5 valid bytes in lanes 0-4: 0001_1111."),
        ("tvalid is high and tready is low. What may the source change in the next cycle?",
         ["Nothing: tvalid, tdata, tkeep and tlast must hold", "tdata only, as long as tvalid stays high", "tvalid, which it may drop to cancel the beat", "tkeep, but only on the beat that has tlast"], 0,
         "Once offered, a beat must stay unchanged until it is accepted. That is a_hold_valid and a_hold_data in lab 2."),
        ("Which XGMII character starts a frame, and in which lane?",
         ["FB in lane 0 (or lane 4 on a 64-bit bus)", "D5 in any lane after the preamble bytes", "FD in lane 0 followed by the preamble", "07 in lane 0 with the control bit cleared"], 0,
         "Start is FB with the control bit set and must be aligned to lane 0 or 4. FD is Terminate, 07 is Idle."),
        ("What is the PFC opcode, as opposed to plain pause?",
         ["0x0101", "0x0001", "0x8808", "0x0100"], 0,
         "Both use EtherType 8808. Plain pause is opcode 0001, PFC is 0101."),
        ("Why did lab 2 pass in Xcelium but fail in Verilator?",
         ["The monitor's view at the edge depended on process order", "Verilator randomized the frame lengths differently", "Xcelium silently ignored the failing assertions", "The tkeep encoding is different in each simulator"], 0,
         "The bench relied on which process ran first at the same edge. Sampling at #1step and driving at #1 removes the dependency."),
    ],
    practices=[
        ("Sample with a clocking block (#1step) and drive #1 after the edge.",
         "Read and write bus signals from several processes on plain @(posedge clk).",
         "With plain edges the result depends on process order, which differs between simulators and even between releases."),
        ("Run the ready generator with long low streaks and with a ready that is always high.",
         "Test with tready tied high.",
         "Hold-while-stalled bugs only show when tready is low while tvalid is high, especially on the last beat."),
        ("Check sustained minimum-size frames on TX and prove nothing is lost or reordered.",
         "Use only realistic frame sizes from traffic logs.",
         "Real mixes average about 400 bytes and hide the 27.6% throughput gap that MACsec creates at 64 bytes."),
    ],
    ask=[
        "Is our client interface store-and-forward or cut-through on RX, and how is a late ICV failure signalled?",
        "Do pause and PFC frames bypass the SecY, and is that configurable?",
        "What is the maximum stall the TX path may put on the client, and is there a watermark?",
    ],
    reading=[
        ("ARM AXI-Stream specification", "https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c", "The chapters on the handshake and on byte qualifiers (TKEEP, TSTRB)", 35),
        ("AMD PG210: AXI4-Stream interface, TX", "https://docs.amd.com/r/en-US/pg210-25g-ethernet/AXI4-Stream-Interface-TX", "Whole page: a real MAC client interface", 15),
        ("Wikipedia: Ethernet flow control", "https://en.wikipedia.org/wiki/Ethernet_flow_control", "Pause frame and priority flow control sections", 15),
        ("alexforencich/verilog-ethernet", "https://github.com/alexforencich/verilog-ethernet", "Browse rtl/: the 64-bit XGMII TX/RX files", 20),
    ],
)

DAY3 = dict(
    id="d3", title="Day 3. From AES-CTR to AES-GCM",
    objectives=[
        "Explain why CTR alone fails and what GHASH adds.",
        "Compute J0, H and the tag mask, and know which counter the data starts at.",
        "Implement GHASH with the reflected bit order and the E1 constant, and test it with vectors.",
        "Name the lengths that stress a parallel GHASH datapath.",
    ],
    timetable=[("Read: concepts on this page", 70), ("Watch: Computerphile AES-GCM", 20),
               ("Read: SP 800-38D sections 6 and 7", 40), ("Lab 3 and the cross-check", 60), ("Quiz and recall", 25)],
    know="""<p>You verified AES in CTR mode. GCM encryption <em>is</em> CTR: the same keystream XOR, with the counter in the last 32 bits of the block. Only GHASH and the tag are new.</p>
<p>GCM also never needs AES decryption. Both directions run the AES forward function, so the decrypt datapath of your old engine is not needed here.</p>""",
    concepts=lambda: f"""
<h3>Why CTR alone is not enough</h3>
<p>CTR hides the data but does not protect it. Ciphertext = plaintext XOR keystream, so flipping one ciphertext bit flips exactly the same plaintext bit after decryption.</p>
<p>An attacker who knows a frame carries "amount = 0100" can change it to "9100" without the key. GCM adds a tag over the ciphertext and header so any change is caught.</p>

<h3>Inputs, outputs and the counter blocks</h3>
<p>Inputs: key K (128 or 256 bits), a 96-bit IV, additional authenticated data (AAD) and plaintext. Outputs: ciphertext of the same length and a 128-bit tag. MACsec calls the tag the ICV.</p>
<p>With a 96-bit IV, J0 = IV || 00000001. Data uses counters from J0+1, that is <b>counter 2</b>. The tag is GHASH XOR AES(K, J0), so <b>counter 1</b> masks the tag.</p>
<p>The hash key is H = AES(K, 0<sup>128</sup>).</p>
{figure(svg(720, 275, box(20,100,170,44,'H = AES(K, 0)','hash key','acc') + arrow(190,122,400,122,'H') + box(400,100,130,44,'GHASH','AAD, C, lengths','acc') + '<text x="465" y="30" class="ss" text-anchor="middle">AAD: DA, SA, SecTAG</text>' + arrow(465,38,465,100,'') + box(560,20,150,44,'AES(K, IV||1)','tag mask') + arrow(635,64,635,100,'') + box(580,100,110,44,'XOR','gives the ICV','icv') + arrow(530,122,580,122,'') + box(20,190,170,44,'AES(K, IV||2, 3..)','keystream') + arrow(190,212,240,212,'ks') + box(240,190,110,44,'XOR','') + '<text x="295" y="268" class="ss" text-anchor="middle">plaintext</text>' + arrow(295,254,295,234,'') + arrow(350,212,400,212,'') + box(400,190,130,44,'ciphertext','','sec') + arrow(465,190,465,144,'C',lx=478,ly=170), 'GCM dataflow'),
 'Figure 3.1. GCM dataflow. Every AES call is the forward function; the tag uses counter 1, the data starts at counter 2.')}

<h3>GHASH, exactly</h3>
<p>Split AAD into 16-byte blocks, zero-padding the last one, then do the same for the ciphertext. Add one final block: the AAD length in bits (64 bits) followed by the ciphertext length in bits (64 bits).</p>
<p>Start with Y = 0. For each block X: Y = (Y XOR X) * H in GF(2<sup>128</sup>). The tag is Y XOR AES(K, J0).</p>
{figure(svg(720, 140, ''.join(box(20+115*i, 40, 100, 40, t, s, k) for i,(t,s,k) in enumerate([("A1","AAD 16B","hdr"),("A2","AAD, padded","hdr"),("C1","cipher 16B","sec"),("C2","cipher 16B","sec"),("C3","padded","sec"),("len","64b A | 64b C","icv")])) + ''.join(arrow(120+115*i,60,135+115*i,60,'') for i in range(5)) + '<text x="20" y="110" class="ss">Y = 0; for each block X: Y = (Y xor X) * H. The tag is Y xor AES(K, J0). Each partial block is zero-padded on its own.</text>', 'GHASH block order'),
 'Figure 3.2. GHASH order: AAD blocks, ciphertext blocks, then the length block. Padding happens per part, not across parts.')}

<h3>The bit-order trap</h3>
<p>GCM numbers bits "backwards": the leftmost bit of a block is the coefficient of x<sup>0</sup>. Multiplying by x is therefore a right shift, and the reduction polynomial x<sup>128</sup> + x<sup>7</sup> + x<sup>2</sup> + x + 1 becomes the constant <code>E1</code> followed by 120 zero bits.</p>
<p>The classic bug is a left shift with 0x87, which is correct for other GF(2<sup>128</sup>) conventions but wrong for GCM. Published vectors catch it instantly; a self-written model with the same mistake does not.</p>
{{{{CODE:gf_mult}}}}

<h3>Worked example: the IEEE 60-byte vector</h3>
<p>K = AD7A2BD03EAC835A6F620FDCB506B345, IV = 12153524C0895E81 B2C28465 (SCI then PN). Computed with an independent library:</p>
<pre class="out">H        = 73A23D80121DE2D5A850253FCF43120E
J0       = 12153524C0895E81B2C2846500000001
E(K,J0)  = EB4E051CB548A6B5490F6F11A27CB7D0   (tag mask)
E(K,ctr2)= 781AF50CD12BD3C370049D7E44B17238   (keystream for bytes 0..15)
P[0:16]  = 08000F101112131415161718191A1B1C
C[0:16]  = 701AFA1CC039C0D765128A665DAB6924   (= P xor keystream)
lengths  = AAD 28 bytes = 224 bits, data 48 bytes = 384 bits
ICV      = 4F8D55E7D3F06FD5A13C0C29B9D5B880</pre>
<p>Check the first byte yourself: 08 XOR 78 = 70. The lab reproduces the full ciphertext and the ICV.</p>

<h3>GMAC, IV reuse and parallel GHASH</h3>
<p>Integrity-only MACsec is GMAC: everything goes into the AAD and the plaintext is empty. Lab 3's 54-byte vectors are exactly that: the tag is computed, nothing is encrypted.</p>
<p>Never reuse an IV with the same key. Two frames with the same keystream reveal the XOR of their plaintexts, and the GHASH key H can be recovered, which lets an attacker forge tags. In MACsec the IV contains the PN, so PN reuse is IV reuse.</p>
<p>Fast GHASH engines process 4 or 8 blocks per cycle using H, H<sup>2</sup>, H<sup>3</sup> ... The hard cases are lengths that end mid-group: AAD and data lengths of every value mod 16 and mod the group size, zero-length data, and a length block that falls into a new group.</p>
""",
    lab_intro="""<p>Lab 3 runs the golden GCM against five published IEEE 802.1AE vectors: integrity only and encrypted, AES-128 and AES-256, and one without SCI.</p>
<p>A second check, <code>make xcheck</code>, compares <code>gcm_ctr</code> and <code>gcm_tag</code> with the Python <code>cryptography</code> library (OpenSSL underneath). It covers 2048 vectors: both key sizes, and every AAD and data length from 0 to 31, so each length mod 16 appears twice, zero included.</p>
<p>The cross-check was itself tested: changing E1 to E0 in a scratch copy made 2046 of 2048 vectors fail. The two that still passed have empty AAD and empty data, where GHASH only multiplies zero.</p>""",
    lab_run="make lab3\nmake xcheck",
    lab_out="lab3_gcm",
    lab_out2="gcm_xcheck",
    lab_note="",
    turns=[
        "Delete the body of <code>gf_mult</code> and rewrite it from the rule above. Run <code>make lab3 xcheck</code> and let the 2053 vectors judge you.",
        "Swap the order of AAD and ciphertext inside <code>gcm_tag</code>. Predict which vectors still pass before you run it.",
        "Write <code>gcm_tag_4x</code> that folds four blocks per step using H, H^2, H^3, H^4. Compare it with <code>gcm_tag</code> on all 2048 cross-check vectors.",
    ],
    activity=dict(
        problem="A designer builds a parallel GHASH that processes 4 blocks per cycle. It passes all IEEE vectors. Which AAD and data lengths would you add to the regression, and why?",
        hint="List the lengths the published vectors happen to use, in blocks. Then think about where the last block of each part lands inside a group of four.",
        solution="The IEEE vectors use a few fixed lengths, so most cases where a part ends mid-group are never hit. Add every data length mod 64 bytes (that is, last block in each position of the group and every partial size), zero-length AAD and zero-length data, AAD that ends mid-group followed by data that starts a new group, and the case where the length block starts a new group on its own. Drive them all against an independent library, as make xcheck does.",
    ),
    quiz=[
        ("With a 96-bit IV, which counter block encrypts the first 16 bytes of data?",
         ["IV || 00000002", "IV || 00000001", "IV || 00000000", "IV || FFFFFFFF"], 0,
         "J0 = IV || 1 masks the tag, so the data starts at counter 2."),
        ("What does the final GHASH block contain?",
         ["AAD length and ciphertext length, 64 bits each, in bits", "The tag mask AES(K, J0) XORed with the hash key", "The IV followed by a 32-bit block counter of one", "The number of 16-byte blocks of AAD and data"], 0,
         "The lengths are in bits, not bytes or blocks, AAD first."),
        ("Why is the GCM reduction constant E1 followed by zeros?",
         ["GCM reverses bit order, so the polynomial bits appear mirrored", "E1 is the AES S-box value used to seed the multiplier", "It is chosen to make the multiplier run faster in hardware", "It encodes the 96-bit IV length used by MACsec"], 0,
         "x^7 + x^2 + x + 1 is 1000 0111 in normal order; reversed it is 1110 0001 = E1 at the top."),
        ("A MACsec integrity-only frame is protected with GCM. What is the plaintext input?",
         ["Empty: the whole frame is AAD, which makes it GMAC", "The user data, but the ciphertext is thrown away", "The SecTAG only, with the user data as AAD", "The ICV of the previous frame on the same SA"], 0,
         "Integrity only means everything is authenticated and nothing is encrypted."),
        ("Two frames are sent with the same key and the same PN. What is lost first?",
         ["Confidentiality: C1 xor C2 = P1 xor P2", "Nothing, because the ICVs are still different", "Only replay protection for those two frames", "Availability, because RX drops both frames"], 0,
         "Same IV means same keystream. Worse, H can then be recovered and tags forged."),
    ],
    practices=[
        ("Test GHASH against published vectors and an independent library across every length mod 16.",
         "Test GHASH only against a model you wrote from the same notes.",
         "The bit-order mistake is easy to make twice, once in the RTL and once in the model."),
        ("Keep a zero-length data case and a zero-length AAD case in the regression.",
         "Assume zero-length inputs are covered because the code handles them.",
         "Zero length skips loops and changes the length block. Many engines hang or emit garbage there."),
        ("Check that the tag mask uses counter 1 and the data starts at counter 2.",
         "Check only the ciphertext and trust the tag path.",
         "An off-by-one counter can produce correct-looking ciphertext with a wrong tag, or the reverse."),
    ],
    ask=[
        "How many GHASH blocks per cycle does the datapath process, and how does it handle a part that ends mid-group?",
        "Is the AES core shared between TX and RX, and how is H pre-computed when a key is loaded?",
        "Which test vectors did the designers use, and do they include zero-length AAD and data?",
    ],
    reading=[
        ("NIST SP 800-38D", "https://csrc.nist.gov/pubs/sp/800/38/d/final", "Section 6 (multiplication, GHASH, GCTR), section 7 (the algorithms), section 8 (IV uniqueness)", 50),
        ("Computerphile: AES GCM (search YouTube by title)", "https://rosetta.to/u/computerphile/aes-gcm-advanced-encryption-standard-in-galois-counter-mode-computerphile", "Video 18 min; the link is a written summary", 20),
        ("MACsec GCM-AES test vectors", "https://grouper.ieee.org/groups/802/1/files/public/docs2011/bn-randall-test-vectors-0511-v1.pdf", "The 54-byte and 60-byte examples used in lab 3", 20),
    ],
)
