#!/usr/bin/env python3
"""Browser checks for macsec-7-day-training.html (pip install playwright;
python3 -m playwright install firefox).

Checks: no console or page errors, every view reachable from the sidebar and
by next/previous buttons, no horizontal overflow at 1280 and 380 px, every quiz
gives the right feedback, solutions stay hidden until the hint is opened,
progress survives a reload, and the four tools show the expected numbers.
Screenshots of every view go to the directory given as argv[1].
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "file://" + os.path.join(os.path.dirname(HERE), "macsec-7-day-training.html")
SHOTS = sys.argv[1] if len(sys.argv) > 1 else "/tmp/macsec_shots"
os.makedirs(SHOTS, exist_ok=True)
VIEWS = ["start", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "ref"]
fails = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


with sync_playwright() as pw:
    br = pw.firefox.launch()
    for width, height in ((1280, 900), (380, 800)):
        ctx = br.new_context(viewport={"width": width, "height": height})
        pg = ctx.new_page()
        errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(PAGE)
        pg.wait_for_timeout(500)
        for v in VIEWS:
            pg.evaluate(f"location.hash = '#{v}'")
            pg.wait_for_timeout(150)
            on = pg.evaluate("[].slice.call(document.querySelectorAll('.view.on')).map(function(x){return x.id;})")
            check(on == [v], f"{width}px: view {v} is the only one shown")
            sw = pg.evaluate("document.documentElement.scrollWidth")
            check(sw <= width, f"{width}px: view {v} has no horizontal overflow ({sw}px)")
            pg.screenshot(path=os.path.join(SHOTS, f"{v}_{width}.png"), full_page=False)
        if width == 1280:
            pg.screenshot(path=os.path.join(SHOTS, "ref_1280_full.png"), full_page=True)
        # next / previous buttons walk through all views
        pg.evaluate("location.hash = '#start'")
        pg.wait_for_timeout(100)
        seen = ["start"]
        for _ in range(len(VIEWS) - 1):
            pg.locator(".view.on .navbtns a").last.click()
            pg.wait_for_timeout(100)
            seen.append(pg.evaluate("document.querySelector('.view.on').id"))
        check(seen == VIEWS, f"{width}px: next buttons visit every view in order")
        pg.locator(".view.on .navbtns a").first.click()
        pg.wait_for_timeout(100)
        check(pg.evaluate("document.querySelector('.view.on').id") == "d7", f"{width}px: previous button works")
        if width == 380:
            pg.evaluate("location.hash = '#start'")
            pg.wait_for_timeout(100)
            hidden = pg.evaluate("document.getElementById('side').getBoundingClientRect().right <= 0")
            check(hidden, "380px: sidebar hidden until the menu is opened")
            pg.click("#burger")
            pg.wait_for_timeout(400)
            check(pg.evaluate("document.getElementById('side').getBoundingClientRect().left >= 0"), "380px: hamburger opens the sidebar")
            pg.locator("#side a[data-v=d3]").click()
            pg.wait_for_timeout(400)
            check(pg.evaluate("document.querySelector('.view.on').id") == "d3", "380px: sidebar link navigates")
        # progress
        txt = pg.inner_text("#progtxt") if width == 1280 else pg.evaluate("document.getElementById('progtxt').textContent")
        check(txt.startswith("7 of 7"), f"{width}px: progress shows all days visited ({txt})")
        pg.reload()
        pg.wait_for_timeout(300)
        ticks = pg.evaluate("[].filter.call(document.querySelectorAll('#side .tick'),function(t){return t.textContent;}).length")
        check(ticks == 7, f"{width}px: visited ticks survive a reload ({ticks})")
        if width == 1280:
            # quizzes
            n = pg.evaluate("document.querySelectorAll('.q').length")
            good = 0
            for v in VIEWS:
                pg.evaluate(f"location.hash = '#{v}'")
                pg.wait_for_timeout(80)
                qs = pg.locator(f"#{v} .q")
                for i in range(qs.count()):
                    q = qs.nth(i)
                    c = int(q.get_attribute("data-correct"))
                    wrong = (c + 1) % q.locator(".opt").count()
                    q.locator(".opt").nth(wrong).click()
                    w1 = q.locator(".opt").nth(wrong).get_attribute("class")
                    r1 = q.locator(".opt").nth(c).get_attribute("class")
                    why = q.locator(".why").is_visible()
                    q.locator(".opt").nth(c).click()
                    r2 = q.locator(".opt").nth(c).get_attribute("class")
                    if "wrong" in w1 and "right" in r1 and why and "right" in r2:
                        good += 1
            check(n >= 33 and good == n, f"quizzes: {good}/{n} give the right feedback")
            # hint before solution
            ok = True
            for v in VIEWS[1:8]:
                pg.evaluate(f"location.hash = '#{v}'")
                pg.wait_for_timeout(80)
                a = pg.locator(f"#{v} .activity")
                if a.locator(".solbtn").is_visible() or a.locator(".sol").is_visible():
                    ok = False
                a.locator(".hintbtn").click()
                a.locator(".solbtn").click()
                if not a.locator(".sol").is_visible():
                    ok = False
            check(ok, "activities: solution button appears only after the hint")
            # tools
            pg.evaluate("location.hash = '#d2'")
            pg.wait_for_timeout(100)
            lr = pg.inner_text("#lr-r")
            check("148.81" in lr and "107.76" in lr and "27.6%" in lr, f"line-rate tool default: {lr}")
            pg.evaluate("location.hash = '#d4'")
            pg.wait_for_timeout(100)
            sd = pg.inner_text("#sd-r")
            check("AN=2" in sd and "No SecTAG rule broken" in sd and "Secure data 48 bytes" in sd, "SecTAG decoder on the IEEE example")
            pg.fill("#sd-in", "D609B1F056637A0D46DF998D 88E5 AE 00 00000000")
            pg.click("#sd-go")
            sd2 = pg.inner_text("#sd-r")
            check("V=1" in sd2 and "PN = 0" in sd2, "SecTAG decoder reports broken rules")
            pg.evaluate("location.hash = '#d5'")
            pg.wait_for_timeout(100)
            check("InPktsOK" in pg.inner_text("#rx-r"), "RX explorer default is InPktsOK")
            pg.select_option("#rx-vf", "check")
            pg.select_option("#rx-ec", "00")
            pg.select_option("#rx-icv", "bad")
            check("InPktsInvalid" in pg.inner_text("#rx-r") and "deliver" in pg.inner_text("#rx-r"), "RX explorer: check mode, C=0, bad ICV -> Invalid, deliver")
            pg.click("#rp-demo")
            log = pg.inner_text("#rp-log")
            check("PN 4: Late" in log and log.count("OK") == 3, f"replay visualiser lab 5 demo: {log.splitlines()}")
            # highlighting must not change what the code says
            same = pg.evaluate(r"""[].every.call(document.querySelectorAll('pre.code[data-lang=sv]'),function(p){
                return p.textContent.indexOf('class=')<0 && p.textContent.indexOf('<span')<0;})""")
            check(same, "highlighted code shows no markup text")
            # copy button exists on every code block
            check(pg.evaluate("document.querySelectorAll('.codewrap').length === document.querySelectorAll('.codewrap .copy').length"), "every code block has a copy button")
            svgs = pg.evaluate("[].map.call(document.querySelectorAll('.view'),function(v){return v.querySelectorAll('figure svg').length;})")
            check(all(n >= 2 for n in svgs[1:8]), f"at least two diagrams per day: {svgs[1:8]}")
        check(not errors, f"{width}px: no console or page errors {errors[:3]}")
        ctx.close()
    br.close()
print(f"{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
