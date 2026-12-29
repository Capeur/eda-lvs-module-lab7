#!/usr/bin/env python3
"""Gate 0 anti-gaming probe — drives the upstream interactive tools headless.

For every challenge, tries to clear it with ZERO genuine learner edits:
  seq load_only            : goto page only (Check must be disabled)
  seq start_only           : Start, no Check (captures state setup() produced)
  seq start_check          : Start + Check, no task action
  seq start_wreset_check   : Start + workspace "Reset" button + Check
  seq start_sreset_check   : Start + "Reset workspace" (starter) button + Check
Plus a click-through run: Start -> Check -> Next -> Check ... over all challenges.

Usage: antigame_probe.py <base_url> <tool_path> <out.json> <shots_dir>
"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright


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
            await page.click("#lab-chal-check")
            rec["after_check"] = await snap(page)
        elif seq == "start_sreset_check":
            await pick(page, cid)
            await page.click("#lab-chal-start")
            await page.click("#lab-starter")
            rec["after_sreset"] = await snap(page)
            # Check button state after starter reset; try clicking anyway
            rec["check_disabled_after_sreset"] = await page.locator("#lab-chal-check").is_disabled()
            if not rec["check_disabled_after_sreset"]:
                await page.click("#lab-chal-check")
                rec["after_check"] = await snap(page)
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
    rec["pageerrors"] = list(errors)
    await page.close()
    return rec


async def click_through(browser, url, ids, errors, shots_dir, tag):
    """Start -> Check -> Next -> Check ... with zero task actions."""
    page = await fresh_page(browser, url, errors)
    log = []
    try:
        for i, cid in enumerate(ids):
            await pick(page, cid)
            await page.click("#lab-chal-start")
            before = await snap(page)
            await page.click("#lab-chal-check")
            after = await snap(page)
            log.append({"challenge": cid, "status_after_start": before["status"],
                        "metrics_after_start": before["metrics"],
                        "status_after_check": after["status"],
                        "progress_after_check": after["progress"]})
            if i == len(ids) - 1:
                await page.screenshot(path=str(Path(shots_dir) / f"{tag}_clickthrough_final.png"), full_page=True)
        final = await snap(page)
    except Exception as e:  # noqa: BLE001
        final = {"error": f"{type(e).__name__}: {e}"}
    await page.close()
    return {"steps": log, "final": final, "pageerrors": list(errors)}


async def main():
    base_url, tool_path, out_path, shots_dir = sys.argv[1:5]
    url = base_url.rstrip("/") + tool_path
    Path(shots_dir).mkdir(parents=True, exist_ok=True)
    results = {"url": url, "sequences": {}, "click_through": None}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        errors = []
        page = await fresh_page(browser, url, errors)
        ids = await page.eval_on_selector(
            "#lab-chal-sel", "el => Array.from(el.options).map(o => o.value)")
        titles = await page.eval_on_selector(
            "#lab-chal-sel", "el => Array.from(el.options).map(o => o.textContent)")
        results["challenge_ids"] = ids
        results["challenge_titles"] = titles
        results["n_challenges"] = len(ids)
        # extra-action button inventory (boundary-leak evidence)
        results["extra_action_buttons"] = await page.eval_on_selector_all(
            ".lab-extra-actions button", "els => els.map(e => e.textContent)")
        results["metrics_on_load"] = (await snap(page))["metrics"]
        await page.screenshot(path=str(Path(shots_dir) / "load_state.png"), full_page=True)
        await page.close()

        for seq in ["load_only", "start_only", "start_check", "start_wreset_check", "start_sreset_check"]:
            results["sequences"][seq] = []
            for cid in ids:
                errs = []
                rec = await run_sequence(browser, url, cid, seq, errs)
                results["sequences"][seq].append(rec)

        results["click_through"] = await click_through(browser, url, ids, [], shots_dir, "tool")
        await browser.close()

    Path(out_path).write_text(json.dumps(results, indent=2) + "\n")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
