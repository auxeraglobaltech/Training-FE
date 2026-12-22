// Day 3 lab - prove the AES-GCM golden model against published IEEE vectors
// xrun -sv macsec_pkg.sv lab3_gcm.sv
module lab3_gcm;
  import macsec_pkg::*;
  int fails = 0;

  task automatic vec(string name, string key, string iv, string aad,
                     string pt, string ct, string icv);
    bytes_t k = hex(key), a = hex(aad), p = hex(pt), c;
    bit [95:0]  v = 96'(to_int(hex(iv), 0, 12));
    bit [127:0] t;
    c = gcm_ctr(k, v, p);
    t = gcm_tag(k, v, a, c);
    if (same(c, hex(ct)) && t == to_int(hex(icv), 0, 16)) $display("PASS  %s", name);
    else begin
      fails++;
      $display("FAIL  %s\n  ct  got %s\n      exp %s\n  icv got %032x\n      exp %s",
               name, to_hex(c), ct, t, icv);
    end
  endtask

  localparam string K128  = "AD7A2BD03EAC835A6F620FDCB506B345";
  localparam string K256  = "E3C08A8F06C6E3AD95A70557B23F75483CE33021A9C72B7025666204C69C0B72";
  localparam string IV1   = "12153524C0895E81B2C28465";
  localparam string AUTH  = {"D609B1F056637A0D46DF998D88E5222AB2C2846512153524C0895E81",
    "08000F101112131415161718191A1B1C1D1E1F202122232425262728292A2B2C2D2E2F30313233",
    "340001"};
  localparam string AAD60 = "D609B1F056637A0D46DF998D88E52E00B2C2846512153524C0895E81";
  localparam string PT60  = {"08000F101112131415161718191A1B1C1D1E1F2021222324",
                             "25262728292A2B2C2D2E2F303132333435363738393A0002"};

  initial begin
    vec("54B integrity only, AES-128", K128, IV1, AUTH, "", "",
        "F09478A9B09007D06F46E9B6A1DA25DD");
    vec("54B integrity only, AES-256", K256, IV1, AUTH, "", "",
        "2F0BC5AF409E06D609EA8B7D0FA5EA50");
    vec("60B encrypted, AES-128", K128, IV1, AAD60, PT60,
        {"701AFA1CC039C0D765128A665DAB69243899BF7318CCDC81",
         "C9931DA17FBE8EDD7D17CB8B4C26FC81E3284F2B7FBA713D"},
        "4F8D55E7D3F06FD5A13C0C29B9D5B880");
    vec("60B encrypted, AES-256", K256, IV1, AAD60, PT60,
        {"E2006EB42F5277022D9B19925BC419D7A592666C925FE2EF",
         "718EB4E308EFEAA7C5273B394118860A5BE2A97F56AB7836"},
        "5CA597CDBB3EDB8D1A1151EA0AF7B436");
    // SC=0, ES=1: the SCI is NOT in the frame, RX rebuilds it from the SA
    vec("54B encrypted, short length, no SCI", "071B113B0CA743FECCCF3D051F737382",
        "F0761E8DCD3D000176D457ED", "E20106D7CD0DF0761E8DCD3D88E54C2A76D457ED",
        {"08000F101112131415161718191A1B1C1D1E1F2021222324",
         "25262728292A2B2C2D2E2F30313233340004"},
        {"13B4C72B389DC5018E72A171DD85A5D3752274D3A019FBCA",
         "ED09A425CD9B2E1C9B72EEE7C9DE7D52B3F3"},
        "D6A5284F4A6D3FE22A5D6C2B960494C3");
    $display("%0d failure(s)", fails);
    if (fails) $fatal(1, "lab3 failed");
    $finish;
  end
endmodule
