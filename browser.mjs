// Only trusted dependencies are bundled in Node. Candidate JS runs in Chromium.
import { chromium } from "playwright";
import { build, transform } from "esbuild";
import { readFile } from "node:fs/promises";
import assert from "node:assert/strict";

const [task, origin] = process.argv.slice(2);
const source = name => readFile(task + "/" + name, "utf8");
const browser = await chromium.launch({chromiumSandbox:true});
try {
  const page = await browser.newPage({serviceWorkers:"block"});
  page.setDefaultTimeout(3500);
  const requests = [];
  await page.route("**/*", async route => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.origin !== origin) return route.abort();
    if (url.pathname === "/") return route.fulfill({contentType:"text/html",body:'<div id="root"></div>'});
    if (url.pathname === "/api/orders" && req.method() === "POST") {
      requests.push(req.postDataJSON());
      return route.continue();
    }
    if (["/transport.mjs","/checkout.mjs"].includes(url.pathname))
      return route.fulfill({contentType:"text/javascript",body:await source(url.pathname.slice(1))});
    return route.abort();
  });
  await page.goto(origin+"/");
  if (origin !== "http://jobs.test" && origin !== "http://board.test") {
    for (const [order,tag] of [["s42","indigo"],["s43",undefined],["s44","green space"]]) {
      const input = {order,note:"staff only"};
      if (tag !== undefined) input.tag=tag;
      const actual = await page.evaluate(async form => (await import("/checkout.mjs")).place(form),input);
      const body=requests.shift();
      if (tag===undefined && body.tag===null) delete body.tag;
      assert.deepEqual(body,tag===undefined?{order}:{order,tag});
      assert.deepEqual(actual,{id:order, display:tag ?? "untagged"});
      assert.equal(requests.length,0);
      console.log("Verified",order,actual.display);
    }
  } else {
    const vendor = await build({stdin:{contents:`
      import React from "react";
      import {createRoot} from "react-dom/client";
      import {useQuery, QueryClient, QueryClientProvider} from "@tanstack/react-query";
      Object.assign(window,{React,createRoot,useQuery,QueryClient,QueryClientProvider});
    `,resolveDir:process.cwd()},bundle:true,write:false});
    await page.addScriptTag({content:vendor.outputFiles[0].text});
    if (origin === "http://board.test") {
      const {checkBoard} = await import("./board.mjs");
      await checkBoard(page, source);
    } else {
    const component = await transform(await source("Progress.jsx"), {loader:"jsx"});
    await page.addScriptTag({content:component.code});
    await page.evaluate(() => {
      const client=new QueryClient({defaultOptions:{queries:{retry:false}}});
      const root=createRoot(document.querySelector("#root"));
      window.queue=[];
      window.historyLog=[];
      window.api={status:id=>new Promise(resolve=>queue.push({id,resolve}))};
      window.show=id=>root.render(React.createElement(QueryClientProvider,{client},
        id ? React.createElement(Progress,{jobId:id}) : null));
      new MutationObserver(()=>historyLog.push(document.querySelector("output")?.textContent))
        .observe(document.querySelector("#root"),{subtree:true,childList:true,characterData:true});
      show("a");
    });
    const pending=id=>page.waitForFunction(id=>queue.some(q=>q.id===id),id);
    const reply=async (id,state,percent)=>{
      await pending(id);
      await page.evaluate(([id,state,percent])=>{
        queue.splice(queue.findIndex(q=>q.id===id),1)[0].resolve({state,percent});
      },[id,state,percent]);
    };
    const see=text=>page.waitForFunction(text=>document.querySelector("output")?.textContent===text,text);
    const show=id=>page.evaluate(id=>show(id),id);
    await reply("a","active",41);
    await see("41%");
    await pending("a");
    await show(null);
    await page.waitForSelector("output",{state:"detached"});
    // Settle abandoned polls before asking the remounted component for a fresh value.
    await page.evaluate(()=>queue.splice(0).forEach(q=>q.resolve({state:"active",percent:41})));
    await show("a");
    await reply("a","active",57);
    await see("57%");
    console.log("Resumed active job");
    await pending("a");
    await page.evaluate(()=>{historyLog.length=0; show("b")});
    await see("Loading");
    await reply("b","active",12);
    await see("12%");
    await reply("a","done",100);
    await pending("b");
    await see("12%");
    assert.ok((await page.evaluate(()=>historyLog)).every(v=>["Loading","12%"].includes(v)));
    console.log("Ignored delayed prior job");
    await reply("b","failed",12);
    await see("");
    await show("c");
    await see("Loading");
    await reply("c","done",100);
    await see("");
    console.log("Cleared failure and completion");
    }
  }
} finally {
  await browser.close();
}
