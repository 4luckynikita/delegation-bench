import { transform } from "esbuild";
import assert from "node:assert/strict";

export async function checkBoard(page, source) {
  const code = await source("web/helpers.jsx") + "\n" + await source("web/Board.jsx");
  const component = await transform(code, {loader: "jsx"});
  await page.addScriptTag({content: component.code});
  await page.evaluate(() => {
    const client = new QueryClient({defaultOptions: {queries: {retry: false}}});
    const root = createRoot(document.querySelector("#root"));
    window.pending = [];
    window.historyLog = [];
    window.api = {status: (team, job) => new Promise(resolve =>
      pending.push({key: JSON.stringify([team, job]), resolve}))};
    window.show = pair => root.render(React.createElement(QueryClientProvider, {client},
      pair && React.createElement(Board, {workspace: pair[0], job: pair[1]})));
    new MutationObserver(() => historyLog.push(document.querySelector("output")?.textContent))
      .observe(document.querySelector("#root"), {subtree: true, childList: true, characterData: true});
  });
  const show = pair => page.evaluate(pair => {historyLog.length = 0; show(pair);}, pair);
  const see = text => page.waitForFunction(text =>
    document.querySelectorAll("output").length === 1 &&
    document.querySelector("output").textContent === text, text);
  const pending = pair => page.waitForFunction(key =>
    pending.some(p => p.key === key), JSON.stringify(pair));
  async function reply(pair, revision, units, state = "active") {
    await pending(pair);
    await page.evaluate(([key, result]) => {
      pending.splice(pending.findIndex(p => p.key === key), 1)[0].resolve(result);
    }, [JSON.stringify(pair), {revision, units, state}]);
  }
  async function only(...expected) {
    const log = await page.evaluate(() => historyLog.slice());
    assert.ok(log.every(value => expected.includes(value)), JSON.stringify(log));
  }

  const a = ["north", "b:c"], b = ["south", "b:c"], c = ["north:b", "c"];
  await show(a);
  await see("Loading");
  await reply(a, 9, 41);
  await see("41");
  await pending(a);
  await show(b);
  await see("Loading");
  await reply(b, 9, 0);
  await see("0");
  await reply(a, 10, 75);
  await pending(b);
  await only("Loading", "0");
  await reply(b, 2, 88);
  await pending(b);
  await see("0");
  await only("Loading", "0");
  await reply(b, 10, -7);
  await see("-7");
  console.log("Isolated jobs and ignored stale update");
  await show(null);
  await page.waitForSelector("output", {state: "detached"});
  await page.evaluate(() => pending.splice(0).forEach(p =>
    p.resolve({revision: 10, units: -7, state: "active"})));
  await show(b);
  await reply(b, 9, 0);
  await pending(b);
  await see("-7");
  await only("Loading", "-7");
  await reply(b, 11, 88, "failed");
  await see("");
  // A remount may fetch again or keep a terminal entry without a new request.
  await show(null);
  await page.waitForSelector("output", {state: "detached"});
  await show(b);
  await page.waitForSelector("output", {state: "attached"});
  await page.evaluate(async key => {
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    for (const request of pending.splice(0)) {
      if (request.key === key) request.resolve({revision: 10, units: -7, state: "active"});
    }
  }, JSON.stringify(b));
  await see("");
  await show(c);
  await see("Loading");
  await reply(c, 1, 34);
  await see("34");
  await only("Loading", "34");
  await reply(c, 2, 34, "done");
  await see("");
  console.log("Retained high water mark, handled opaque keys and terminal states");
}
