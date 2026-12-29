#!/usr/bin/env python3
"""Gate 0 anti-gaming + N+1 boundary-leak probe — learn_compaction Lab 06 compact-1d.

Adapted from gate0-harness/antigame_probe.py. Serves nothing itself: pass the base URL of a
read-only static server rooted at the clone's platform/ directory.

Usage: compaction_antigame.py <base_url> <out.json> <shots_dir>

Drives:
  A) the upstream tool page   <base>/tools/compact-1d/index.html
       - per-challenge zero-edit sequences (load / Start / Start+Check / Start+workspace-Reset+Check
         / Start+starter-Reset+Check), click-through, extra-action button inventory,
         extra-action click audit (mode evidence per toolbar button)
  B) the course lab page      <base>/courses/learn_compaction/labs/compact-1d/index.html
       - crumb, title, every button/link inventory, console errors
"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

TOOL_PATH = "/tools/compact-1d/index.html"
LAB_PATH = "/courses/learn_compaction/labs/compact-1d/index.html"


async def snap(page):
    return {
        "status": await page.locator("#lab-status").text_content(),
        "progress": await page.locator(".chal-progress").text_content(),
        "metrics": await page.locator(".metrics-body pre").text_content(),
        "check_disabled": await page.locator("#lab-chal-check").is_disabled(),
    }


async def fresh_page(browser, url, errors):
    page = await browser.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    await page.goto(url)
    await page.wait_for_selector("#lab-chal-sel")
    return page


async def pick(page, cid):
    await page.select_option("#lab-chal-sel", cid)


async def run_sequence(browser, url, cid, seq, errors):
    page = await fresh_page(browser, url, errors)
    rec = {"challenge": cid, "seq": seq}
    try:
        if seq == "load_only":
            rec["after_load"] = await snap(page)
        elif seq == "start_only":
            await pick(page, cid)
            await page.click("#lab-chal-start")
            rec["after_start"] = await snap(page)
        elif seq == "start_check":
            await pick(page, cid)
            await page.click("#lab-chal-start")
            rec["after_start"] = await snap(page)
            await page.click("#lab-chal-check")
            rec["after_check"] = await snap(page)
        elif seq == "start_wreset_check":
            await pick(page, cid)
            await page.click("#lab-chal-start")
            await page.locator(".lab-extra-actions button", has_text="Reset").first.click()
            rec["after_wreset"] = await snap(page)
            rec["check_disabled_after_wreset"] = await page.locator("#lab-chal-check").is_disabled()
            if not rec["check_disabled_after_wreset"]:
                await page.click("#lab-chal-check")
                rec["after_check"] = await snap(page)
        elif seq == "start_sreset_check":
            await pick(page, cid)
            await page.click("#lab-chal-start")
            await page.click("#lab-starter")
            rec["after_sreset"] = await snap(page)
            rec["check_disabled_after_sreset"] = await page.locator("#lab-chal-check").is_disabled()
            if not rec["check_disabled_after_sreset"]:
                await page.click("#lab-chal-check")
                rec["after_check"] = await snap(page)
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["pageerrors"] = list(errors)
    await page.close()
    return rec


async def click_through(browser, url, ids, errors, shots_dir):
    """Start -> Check -> pick next -> Start -> Check ... with zero task actions."""
    page = await fresh_page(browser, url, errors)
    log = []
    try:
        for cid in ids:
            await pick(page, cid)
            await page.click("#lab-chal-start")
            before = await snap(page)
            await page.click("#lab-chal-check")
            after = await snap(page)
            log.append({
                "challenge": cid,
                "status_after_start": before["status"],
                "metrics_after_start": before["metrics"],
                "status_after_check": after["status"],
                "progress_after_check": after["progress"],
            })
        await page.screenshot(path=str(Path(shots_dir) / "tool_clickthrough_final.png"), full_page=True)
        final = await snap(page)
    except Exception as e:  # noqa: BLE001
        final = {"error": f"{type(e).__name__}: {e}"}
    await page.close()
    return {"steps": log, "final": final, "pageerrors": list(errors)}


async def extra_action_audit(browser, url, errors, shots_dir):
    """Click every toolbar button on a fresh page and record the mode/metrics it produces."""
    page = await fresh_page(browser, url, errors)
    buttons = await page.eval_on_selector_all(
        ".lab-extra-actions button", "els => els.map(e => e.textContent)")
    audit = []
    for label in buttons:
        errs = []
        p = await fresh_page(browser, url, errs)
        try:
            await p.locator(".lab-extra-actions button", has_text=label).first.click()
            s = await snap(p)
            mode_line = next((ln for ln in s["metrics"].splitlines() if ln.startswith("mode:")), "")
            audit.append({"button": label, "mode_line": mode_line, "metrics": s["metrics"],
                          "pageerrors": list(errs)})
        except Exception as e:  # noqa: BLE001
            audit.append({"button": label, "error": f"{type(e).__name__}: {e}"})
        await p.close()
    await page.screenshot(path=str(Path(shots_dir) / "tool_toolbar.png"), full_page=True)
    await page.close()
    return {"buttons": buttons, "audit": audit}


async def course_lab_page_audit(browser, base_url, errors):
    url = base_url.rstrip("/") + LAB_PATH
    page = await browser.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    rec = {"url": url}
    try:
        await page.goto(url)
        await page.wait_for_selector("[data-lab-root] h1", timeout=15000)
        rec["crumb"] = await page.locator("[data-lab-crumb]").text_content()
        rec["title"] = await page.locator("[data-lab-root] h1").text_content()
        rec["buttons"] = await page.eval_on_selector_all(
            "[data-lab-root] button, [data-lab-root] a.btn",
            "els => els.map(e => ({text: e.textContent.trim(), href: e.getAttribute('href') || null}))")
        rec["all_links"] = await page.eval_on_selector_all(
            "[data-lab-root] a", "els => els.map(e => ({text: e.textContent.trim(), href: e.getAttribute('href')}))")
        # click every button once (Mark lab done toggle etc.)
        clicked = []
        n = await page.locator("[data-lab-root] button").count()
        for i in range(n):
            btn = page.locator("[data-lab-root] button").nth(i)
            try:
                label = (await btn.text_content()).strip()
                await btn.click()
                clicked.append(label)
            except Exception as e:  # noqa: BLE001
                clicked.append(f"ERROR {type(e).__name__}: {e}")
        rec["buttons_clicked"] = clicked
        rec["crumb_after_clicks"] = await page.locator("[data-lab-crumb]").text_content()
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["pageerrors"] = errs
    await page.close()
    return rec


async def main():
    base_url, out_path, shots_dir = sys.argv[1:4]
    Path(shots_dir).mkdir(parents=True, exist_ok=True)
    tool_url = base_url.rstrip("/") + TOOL_PATH
    results = {"tool_url": tool_url, "lab_url": base_url.rstrip("/") + LAB_PATH,
               "sequences": {}, "click_through": None, "extra_actions": None, "course_lab_page": None}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        errors = []
        page = await fresh_page(browser, tool_url, errors)
        ids = await page.eval_on_selector(
            "#lab-chal-sel", "el => Array.from(el.options).map(o => o.value)")
        titles = await page.eval_on_selector(
            "#lab-chal-sel", "el => Array.from(el.options).map(o => o.textContent)")
        results["challenge_ids"] = ids
        results["challenge_titles"] = titles
        results["n_challenges"] = len(ids)
        results["extra_action_buttons"] = await page.eval_on_selector_all(
            ".lab-extra-actions button", "els => els.map(e => e.textContent)")
        results["metrics_on_load"] = (await snap(page))["metrics"]
        results["status_on_load"] = (await snap(page))["status"]
        results["check_disabled_on_load"] = (await snap(page))["check_disabled"]
        await page.screenshot(path=str(Path(shots_dir) / "tool_load_state.png"), full_page=True)
        await page.close()

        for seq in ["load_only", "start_only", "start_check", "start_wreset_check", "start_sreset_check"]:
            results["sequences"][seq] = []
            for cid in ids:
                errs = []
                rec = await run_sequence(browser, tool_url, cid, seq, errs)
                results["sequences"][seq].append(rec)

        results["click_through"] = await click_through(browser, tool_url, ids, [], shots_dir)
        results["extra_actions"] = await extra_action_audit(browser, tool_url, [], shots_dir)
        results["course_lab_page"] = await course_lab_page_audit(browser, base_url, [])
        await browser.close()

    # ---- summary: auto-pass counts (status == PASS with zero genuine learner edits) ----
    summary = {}
    for seq, recs in results["sequences"].items():
        passed, crashed, failed, disabled = [], [], [], []
        for r in recs:
            cid = r["challenge"]
            if r.get("error") or r.get("pageerrors"):
                crashed.append(cid)
                continue
            after = r.get("after_check")
            if after is None:
                if r.get("check_disabled_after_wreset") or r.get("check_disabled_after_sreset") or r.get("after_load", {}).get("check_disabled"):
                    disabled.append(cid)
                else:
                    failed.append(cid)
                continue
            (passed if after["status"] == "PASS" else failed).append(cid)
        summary[seq] = {"auto_pass": passed, "n_auto_pass": len(passed),
                        "failed": failed, "crashed_or_pageerror": crashed, "check_disabled": disabled}
    ct = results["click_through"]
    if ct and ct.get("steps"):
        ct_passed = [s["challenge"] for s in ct["steps"] if s["status_after_check"] == "PASS"]
        summary["click_through"] = {"auto_pass": ct_passed, "n_auto_pass": len(ct_passed),
                                    "final_progress": ct.get("final", {}).get("progress")}
    results["summary"] = summary

    Path(out_path).write_text(json.dumps(results, indent=2) + "\n")
    print(f"wrote {out_path}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
