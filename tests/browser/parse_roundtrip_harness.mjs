/**
 * Headless Chromium: what the HTML parser builds from fragments.
 *
 * Reads a JSON list of HTML strings on stdin, sets each as the ``innerHTML``
 * of its own <div> and prints, per string, the div's ``innerHTML`` (the DOM it
 * built, serialized), its ``innerText`` (``null`` past 100 levels of nesting)
 * and the ``value`` of each <textarea>.
 *
 *   echo '["<pre>\\n\\n a</pre>"]' | node tests/browser/parse_roundtrip_harness.mjs
 */
import { chromium } from "playwright";

let input = "";
for await (const chunk of process.stdin) input += chunk;
const snippets = JSON.parse(input);

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
try {
  const page = await browser.newPage();
  await page.setContent("<!DOCTYPE html><html><body></body></html>");
  const results = await page.evaluate((list) => {
    const MAX_TEXT_DEPTH = 100;
    const depth = (root) => {
      let max = 0;
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        let d = 0;
        for (let p = n; p !== root; p = p.parentNode) d++;
        if (d > max) max = d;
      }
      return max;
    };
    return list.map((html) => {
      const box = document.createElement("div");
      box.innerHTML = html;
      const out = {
        html: box.innerHTML,
        text: null,
        values: [...box.querySelectorAll("textarea")].map((e) => e.value),
      };
      // innerText needs layout, and laying out a deeply nested tree crashes
      // Chromium's renderer on Windows. No caller reads text for those inputs.
      if (depth(box) <= MAX_TEXT_DEPTH) {
        document.body.append(box);
        out.text = box.innerText;
        box.remove();
      }
      return out;
    });
  }, snippets);
  process.stdout.write(JSON.stringify(results));
} finally {
  await browser.close();
}
