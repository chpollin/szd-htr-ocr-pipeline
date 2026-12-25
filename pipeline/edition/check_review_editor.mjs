// Isolate the editor in a browser context. Serve only allowlisted inputs in memory.
import { readFileSync as read, writeFileSync as write } from "node:fs";
import { resolve, extname, sep } from "node:path";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { chromium } from "../../../szd-teiCrafter/test/node_modules/playwright/index.mjs";
import { referenceProblems } from "../../../szd-teiCrafter/docs/core/js/tei.js";
import { openSpots, storedStatus } from "../../../szd-teiCrafter/docs/core/js/state.js";
import { openWorkFor } from "../../../szd-teiCrafter/docs/core/js/openwork.js";
import edition from "../../../szd-teiCrafter/docs/edition/edition.js";
import { loadActions } from "../../../szd-teiCrafter/docs/core/js/actions.js";

const base = resolve(import.meta.dirname, "../../../szd-teiCrafter/docs");
const folder = resolve(process.argv[2]);
const sha = data => createHash("sha256").update(data).digest("hex");
const review = JSON.parse(read(resolve(folder, "review.json")));
const manifest = read(resolve(folder, "manifest.json"));
assert.equal(sha(manifest), review.manifest);
const {objects:rows, changed=[]} = JSON.parse(manifest);
const changedNumbers = changed.map(id=>Number(id.split(".")[1]));
const origin = "http://127.0.0.1:48923";
const labels = { altmann: "Altmann", korrespondenzen: "Korrespondenzen", aufsatzablage: "Aufsatzablage", lebensdokumente: "Lebensdokumente", werke: "Werke" };
const collections = Object.entries(labels).map(([key,label]) => ({key,label,documents:[]}));
const data = new Map();
const work = openWorkFor(loadActions(JSON.parse(read(resolve(base,"edition/actions.json")))), edition.openWork);
const results = { objects: {}, browser: {} };
for (const [id,row] of Object.entries(rows)) {
  assert.match(id,/^o_szd\.\d+$/);
  const file = resolve(folder,row.path);
  assert.ok(file.startsWith(folder+sep));
  const xml = read(file,"utf8");
  assert.equal(sha(xml),row.sha256);
  const path = "data/"+row.path;
  const title = xml.match(/<title\b[^>]*>([\s\S]*?)<\/title>/)?.[1].replace(/<[^>]*>/g,"").trim() || id;
  const pages = xml.match(/<pb\b/g)?.length || 0;
  const open = openSpots(xml,work).length;
  const status = storedStatus(xml) || "draft";
  collections.find(c=>c.key===row.collection).documents.push({path,objectId:id,title,pages,open,status});
  data.set("/"+path,xml);
  results.objects[id] = {open,status,pages,problems:referenceProblems(xml)};
}
assert.equal(data.size,Object.keys(rows).length);
const control = data.get("/data/"+rows["o_szd.2780"].path);
assert.ok(referenceProblems(control.replace('facs="#surf_1"','facs="#surf_999999"')).length);
const browser = await chromium.launch({headless:!process.argv.includes("--interactive")});
try {
  const ctx=await browser.newContext({acceptDownloads:true,serviceWorkers:"block"});
  await ctx.addInitScript(()=>{delete window.showSaveFilePicker;delete window.showOpenFilePicker;
    // The first save would ask for the code of the editor; declined, it only exports.
    sessionStorage.setItem("teicrafter-szd:pseudonym-declined", "1");});
  await ctx.route("**/*",route=>{
    const url=new URL(route.request().url());
    const p=url.pathname;
    if(url.origin!==origin) return route.abort();
    if(p==="/data/index.json") return route.fulfill({json:{collections}});
    if(data.has(p)) return route.fulfill({contentType:"application/xml",body:data.get(p)});
    const match=/^\/local\/(o_szd\.\d+)(?:\/(\d+))?$/.exec(p);
    if(match){
      const [,id,n]=match;
      const images=review.documents[id]?.images || [];
      if(!n) return route.fulfill({json:{sequences:[{canvases:images.map((image,i)=>({label:String(i+1),images:[{resource:{"@id":origin+p+"/"+i}}]}))}]}});
      const image=images[Number(n)];
      if(!image) return route.fulfill({status:404,body:"Missing scan"});
      assert.ok(resolve(image).startsWith(resolve(folder,"../../../PROJECTS")+sep));
      assert.match(image,/\.(jpe?g|png)$/i);
      return route.fulfill({path:image});
    }
    if(p==="/edition/edition.js"){
      const body=read(resolve(base,"edition/edition.js"),"utf8")
        .replace(/return .https:\/\/gams.*getManifest.;/,'return location.origin+"/local/"+id;')
        .replace("collections: [",'collections: [{key:"altmann",label:"Altmann",description:"Altmann"},');
      assert.ok(body.includes('location.origin+"/local/"'));
      return route.fulfill({contentType:"text/javascript",body});
    }
    const file=resolve(base,p==="/"?"index.html":p.slice(1));
    if(!file.startsWith(base+sep)||!/^\/(?:$|(?:core|edition|data)\/)/.test(p)||extname(file)===".xml") return route.fulfill({status:404});
    return route.fulfill({path:file});
  });
  const page=await ctx.newPage();
  page.setDefaultTimeout(12000);
  page.on("pageerror",err=>console.error(err.message));
  if(process.argv.includes("--interactive")){
    await page.goto(origin+"/");
    await page.waitForEvent("close",{timeout:0});
  }else{
    for(const n of new Set([2780,3528,1222,1270,1888,217,100,1338,1475,2373,2376,2611,3450,672,231,1546,1568,2664,3400,3401,179,196,197,198,202,209,843,937,939,1877,...changedNumbers])){
      const id="o_szd."+n, path="/data/"+rows[id].path;
      const xml=data.get(path);
      const images=review.documents[id].images;
      const scan=i=>page.waitForResponse(r=>r.url()===origin+"/local/"+id+"/"+i && r.ok());
      const first=images[0]?scan(0):null;
      await page.goto(origin+"/?doc="+path.slice(1));
      await page.locator(".cm-content").waitFor();
      await first;
      if(images[1]){
        await Promise.all([scan(1),page.click("#page-next")]);
        await page.waitForFunction(()=>document.querySelector("#page-label").textContent.includes("Seite 2"));
        await page.click("#page-prev");
      }
      await page.locator(".cm-content").click();
      await page.keyboard.press("Control+End");
      await page.keyboard.press("Space");
      const [download]=await Promise.all([page.waitForEvent("download"),page.click("#tei-save")]);
      const exported=read(await download.path(),"utf8");
      assert.ok(exported===xml+" ",id+" unexpected byte change "+exported.length+" vs "+xml.length);
      await page.goto(origin+"/");
      await page.waitForFunction(()=>"started" in document.documentElement.dataset);
      await page.setInputFiles("#tei-file",{name:id+".tei.xml",mimeType:"application/xml",buffer:Buffer.from(exported)});
      await page.locator(".cm-content").waitFor();
      // The editor writes no file without a change, so the added space is taken away again.
      await page.locator(".cm-content").click();
      await page.keyboard.press("Control+End");
      await page.keyboard.press("Backspace");
      const [again]=await Promise.all([page.waitForEvent("download"),page.click("#tei-save")]);
      assert.equal(sha(read(await again.path(),"utf8")),sha(xml));
      results.browser[id]={export:sha(exported),scanRequests:images.slice(0,2).filter(Boolean).length};
      console.log(id,"ok");
    }
    write(resolve(folder,"editor-check.json"),JSON.stringify(results,null,2),{flag:"wx"});
  }
} finally { await browser.close(); }