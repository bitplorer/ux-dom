/** Waits for a state of the page, not for a time on the clock of this machine. */

/** Wait until ``check(arg)`` is true in the page. The limit only ends a hang, as a failure. */
export async function until(page, check, arg) {
  await page.waitForFunction(check, arg, { timeout: 15000 }).catch((err) => {
    throw new Error(`${err.message}\nwaited for ${check} with ${JSON.stringify(arg)}`);
  });
}

/**
 * Wait until the page has drawn a frame that is ``ms`` later by its own clock, and
 * one more. Scripts, clicks and SMIL animations up to there have run, so what has
 * not happened by then does not happen.
 */
export async function drawn(page, ms) {
  await page.evaluate(
    (ms) =>
      new Promise((resolve) => {
        const start = performance.now();
        requestAnimationFrame(function look(now) {
          if (now - start < ms) requestAnimationFrame(look);
          else requestAnimationFrame(resolve);
        });
      }),
    ms,
  );
}
