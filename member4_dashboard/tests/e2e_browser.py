"""Browser click-through test. Start the app first (python app.py), then: python tests/e2e_browser.py
Needs: pip install playwright && playwright install chromium"""
import re, sys, json
from playwright.sync_api import sync_playwright
import os; S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots"); os.makedirs(S, exist_ok=True)
URL = os.environ.get("DASH_URL", "http://127.0.0.1:8050/")
problems, results = [], []
def ok(name, cond, detail=""):
    results.append((name, bool(cond), detail)); print(("PASS " if cond else "FAIL "), name, detail)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1360, "height": 900}, device_scale_factor=1)
    pg.on("console", lambda m: problems.append(("console", m.text)) if m.type == "error" else None)
    pg.on("pageerror", lambda e: problems.append(("pageerror", str(e))))
    pg.on("response", lambda r: problems.append(("http", r.status, r.url)) if r.status >= 400 else None)
    pg.goto(URL); pg.wait_for_selector(".tile .value", timeout=30000); pg.wait_for_selector(".js-plotly-plot", timeout=30000)
    pg.wait_for_timeout(1500)
    tiles = pg.locator("#kpi-row .tile .value").all_inner_texts()
    ok("Overview KPI total", tiles[0] == "110,521", tiles[0])
    ok("Overview no-show rate", tiles[1] == "20.2%", tiles[1])
    ok("Overview attendance rate", tiles[2] == "79.8%", tiles[2])
    ok("Overview no-shows count", tiles[3] == "22,314", tiles[3])
    ok("Overview patients", tiles[4] == "62,298", tiles[4])
    ok("Overview has 3 charts", pg.locator("#tab-overview-ph, .tab-content .js-plotly-plot").count() >= 3 or pg.locator(".js-plotly-plot").count() >= 3, str(pg.locator(".js-plotly-plot").count()))
    pg.screenshot(path=f"{S}/01_overview.png", full_page=True)
    ok("Summary text", "110,521 of 110,521" in pg.inner_text("#f-summary"), pg.inner_text("#f-summary"))

    # ---- type filter: uncheck 'Same-day'
    pg.get_by_label("Same-day").uncheck(); pg.wait_for_timeout(1500)
    t = pg.locator("#kpi-row .tile .value").all_inner_texts()
    ok("Type filter changes totals", t[0] == "71,959", t[0] + " (expected from DB: 71,959)")
    # ---- neighbourhood filter
    pg.get_by_label("Same-day").check(); pg.wait_for_timeout(800)
    pg.locator("#f-hoods").click(); pg.keyboard.type("JARDIM CAMBURI"); pg.keyboard.press("Enter"); pg.keyboard.press("Escape"); pg.wait_for_timeout(1500)
    t = pg.locator("#kpi-row .tile .value").all_inner_texts()
    ok("Location filter applies", t[0] != "110,521", t[0] + " | " + pg.inner_text("#f-summary"))
    pg.screenshot(path=f"{S}/02_filtered.png")
    # ---- reset
    pg.click("#f-reset"); pg.wait_for_timeout(1800)
    t = pg.locator("#kpi-row .tile .value").all_inner_texts()
    ok("Reset restores all data", t[0] == "110,521", t[0])
    # ---- empty selection
    for lab in ["Same-day", "Short notice", "Planned", "Long lead"]: pg.get_by_label(lab).uncheck()
    pg.wait_for_timeout(1500)
    ok("Empty selection handled", pg.locator("#kpi-row .tile .value").first.inner_text() == "–", pg.inner_text("#f-summary"))
    pg.click("#f-reset"); pg.wait_for_timeout(1500)

    # ---- tabs
    for name, shot in [("Patients & appointments", "03_patients"), ("Geography", "04_geo"), ("EDA insights", "05_eda"), ("Prediction", "06_pred")]:
        pg.locator(".tab", has_text=name).first.click(); pg.wait_for_timeout(2500)
        n = pg.locator(".js-plotly-plot:visible").count()
        ok(f"Tab {name!r} renders charts", n >= 1, f"{n} charts")
        pg.screenshot(path=f"{S}/{shot}.png", full_page=True)
    # ---- prediction interactions
    prob0 = pg.inner_text("#p-prob"); risk0 = pg.inner_text("#p-risk")
    pg.fill("#p-wait", "0"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    prob_same = pg.inner_text("#p-prob")
    pg.fill("#p-wait", "30"); pg.keyboard.press("Enter"); pg.fill("#p-prior", "4"); pg.keyboard.press("Enter"); pg.fill("#p-prior-ns", "3"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1800)
    prob_hist = pg.inner_text("#p-prob"); risk_hist = pg.inner_text("#p-risk")
    ok("Predictor responds to inputs", prob_same != prob_hist, f"default {prob0} {risk0} | same-day {prob_same} | 30d+3/4 no-shows {prob_hist} {risk_hist}")
    ok("Same-day is lower risk than long wait + history", int(prob_same.strip('%')) < int(prob_hist.strip('%')))
    pg.fill("#p-prior-ns", "9"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    ok("Invalid input shows message (no crash)", "prior_no_shows" in pg.locator("#p-result").inner_text(), pg.locator("#p-result").inner_text()[:80])
    # prediction results follow filters
    pg.get_by_label("Same-day").uncheck(); pg.wait_for_timeout(2000)
    ok("Prediction results follow filters", pg.locator("#pred-kpis .tile .value").first.inner_text() != "", pg.locator("#pred-kpis .tile .value").first.inner_text())
    pg.screenshot(path=f"{S}/07_pred_filtered.png", full_page=True)
    b.close()
print("\nFAILS:", [r[0] for r in results if not r[1]])
print("PROBLEMS:", json.dumps(problems[:12], indent=1))
