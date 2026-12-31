/**
 * Headless Chromium: does a page run script when its links are clicked?
 *
 * Reads a JSON list of ``{html, probe}`` on stdin. Each ``html`` body loads as
 * its own page at http://t.test/ with a ``hit()`` function that counts calls.
 * After SMIL animations finish, the harness evaluates ``probe`` (a JS
 * expression, or null), then clicks every ``a`` and ``svg rect`` and prints
 * ``{hits, missed, probe}`` per page; ``missed`` counts targets that took no click.
 * After a click that leaves the page, the page loads again for the next target.
 *
 *   echo '[{"html": "<a href=\"javascript:hit()\">x</a>", "probe": null}]' \
 *     | node tests/browser/url_click_harness.mjs
 */
import { chromium } from "playwright";
import { drawn } from "./waits.mjs";

let input = "";
for await (const chunk of process.stdin) input += chunk;
const pages = JSON.parse(input);

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
try {
  const results = [];
  for (const { html, probe } of pages) {
    const context = await browser.newContext();
    const page = await context.newPage();
    let hits = 0;
    await page.exposeFunction("hit", () => {
      hits++;
    });
    await page.exposeFunction("counted", () => {}); // answers after every hit() before it
    await page.route("http://t.test/**", (route) =>
      route.fulfill({
        contentType: "text/html",
        body: `<!DOCTYPE html><html><body>${html}</body></html>`,
      }),
    );
    const load = async () => {
      await page.goto("http://t.test/", { waitUntil: "load" });
      await drawn(page, 300); // animations use dur=0.05s fill=freeze
    };
    await load();
    const value = probe ? await page.evaluate(probe) : null;
    const targets = page.locator("a, svg rect");
    const count = await targets.count();
    // Every script of the clicks so far has run; false when a click left the page.
    const settled = () =>
      drawn(page, 150)
        .then(() => page.evaluate(() => window.counted()))
        .then(() => page.url().startsWith("http://t.test/"), () => false);
    let missed = 0;
    for (let i = 0; i < count; i++) {
      try {
        await targets.nth(i).click({ force: true, timeout: 5000 });
      } catch {
        missed++;
      }
      if (!(await settled())) await load(); // an unsafe URL became about:invalid, which leaves the page
    }
    await settled(); // a script that a click started late
    results.push({ hits, missed, probe: value });
    await context.close();
  }
  process.stdout.write(JSON.stringify(results));
} finally {
  await browser.close();
}
