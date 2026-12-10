"""Click through the live player like a visitor would."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
from film import serve, FILM, launch_options

results, errors = [], []
Path("out").mkdir(exist_ok=True)

def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name, detail)

root = Path(sys.argv[1]) if len(sys.argv) > 1 else FILM
with serve(root) as url, sync_playwright() as p:
    b = p.chromium.launch(headless=True, **launch_options())
    for label, vp, dpr, touch in (("desktop", (1600, 900), 1, False), ("phone portrait", (390, 844), 3, True), ("phone landscape", (844, 390), 3, True)):
        ctx = b.new_context(viewport={"width": vp[0], "height": vp[1]}, device_scale_factor=dpr, has_touch=touch, is_mobile=touch)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(url + "/index.html")
        pg.wait_for_function("window.__film && window.__film.ready", timeout=120000)
        t = lambda: float(pg.eval_on_selector("#scrub", "e => e.value"))
        a = t(); pg.wait_for_timeout(2000); c = t()
        check(f"{label}: autoplays", c > a + 1.0, f"{a:.2f} -> {c:.2f}")
        fps = pg.evaluate("new Promise(r => { let n = 0; const s = performance.now(); const f = () => { n++; performance.now() - s < 2000 ? requestAnimationFrame(f) : r(n / 2); }; requestAnimationFrame(f); })")
        print(f"     {label}: about {fps:.0f} frames per second, canvas {pg.eval_on_selector('#view', 'e => [e.width, e.height]')}")
        box = pg.eval_on_selector("#view", "e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
        check(f"{label}: film fits the window", box[0] >= -1 and box[2] <= vp[0] + 1 and box[1] >= -1 and box[3] <= vp[1] + 1, str([round(v) for v in box]))
        snd = lambda: pg.evaluate("window.__film.sound()")
        drift = lambda: min(abs(t() - snd()["at"]), 45 - abs(t() - snd()["at"]))
        check(f"{label}: starts silent with the sound pill showing", not snd()["enabled"] and "Tap for sound" in pg.inner_text("#sound"))
        pg.click("#sound button"); pg.wait_for_function("window.__film.sound().playing", timeout=30000); pg.wait_for_timeout(1200)
        check(f"{label}: sound plays in step with the picture", snd()["playing"] and drift() < 0.08, f"{drift():.3f} s apart")
        pg.click("[data-jump='2']"); pg.wait_for_timeout(500)
        check(f"{label}: sound follows a jump", 17.5 < snd()["at"] < 19 and drift() < 0.08)
        pg.click("#reverse"); a = snd()["at"]; pg.wait_for_timeout(700)
        check(f"{label}: sound runs backwards in reverse", snd()["at"] < a - 0.3 and drift() < 0.08, f"{a:.2f} -> {snd()['at']:.2f}")
        pg.click("#reverse"); pg.click("#play"); pg.wait_for_timeout(200)
        check(f"{label}: pause stops the sound", not snd()["playing"])
        pg.click("#play"); pg.click("#sound button"); pg.wait_for_timeout(300)
        check(f"{label}: pill turns sound off", not snd()["enabled"] and not snd()["playing"])
        pg.click("#play"); a = t(); pg.wait_for_timeout(600)
        check(f"{label}: pause holds", abs(t() - a) < 0.01 and pg.inner_text("#play") == "Play")
        for i, want in enumerate((0, 8.5, 17.5, 27, 36.5)):
            pg.click(f"[data-jump='{i}']")
            check(f"{label}: jump {i + 1}", abs(t() - want) < 0.02, pg.inner_text("#reality"))
            if label == "desktop":
                pg.screenshot(path=f"out/ui_jump{i + 1}.png")
        pg.eval_on_selector("#scrub", "e => { e.value = 12.5; e.dispatchEvent(new Event('input')); }")
        check(f"{label}: scrubber", abs(t() - 12.5) < 0.02, pg.inner_text("#clock"))
        pg.click("#reverse"); a = t(); pg.wait_for_timeout(900)
        check(f"{label}: reverse zoom plays backwards", t() < a - 0.4, f"{a:.2f} -> {t():.2f}")
        pg.click("#reverse")
        if label == "desktop":
            pg.evaluate("document.activeElement.blur()")
            before = pg.inner_text("#play"); pg.keyboard.press("Space")
            check("desktop: space toggles", pg.inner_text("#play") != before)
            pg.keyboard.press("3"); check("desktop: key 3 jumps", abs(t() - 17.5) < 0.3, str(t()))
            if pg.inner_text("#play") == "Pause":
                pg.keyboard.press("Space")
            a = t(); pg.keyboard.press("ArrowRight"); check("desktop: right arrow steps", abs(t() - a - 0.25) < 0.02)
            pg.keyboard.press("h"); check("desktop: H hides controls", not pg.is_visible("footer")); pg.keyboard.press("h")
            pg.eval_on_selector("#scrub", "e => { e.value = 44.5; e.dispatchEvent(new Event('input')); }")
            pg.click("#play"); pg.wait_for_timeout(1200)
            check("desktop: loops past 45 s", t() < 3, str(t()))
        else:
            pg.screenshot(path=f"out/ui_{label.split()[1]}.png")
        ctx.close()
    b.close()
check("no console errors", not errors, str(errors[:5]))
print(f"{sum(results)}/{len(results)} checks passed")
