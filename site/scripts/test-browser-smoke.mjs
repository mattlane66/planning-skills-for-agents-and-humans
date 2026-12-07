import assert from 'node:assert/strict';
import { mkdtemp, readFile, writeFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawn, spawnSync } from 'node:child_process';

const siteDirectory = path.resolve(import.meta.dirname, '..');
const htmlPath = path.join(siteDirectory, 'index.html');

function findChrome() {
  const candidates = [
    process.env.CHROME_BIN,
    'google-chrome',
    'google-chrome-stable',
    'chromium',
    'chromium-browser',
  ].filter(Boolean);
  for (const candidate of candidates) {
    const probe = spawnSync(candidate, ['--version'], { encoding: 'utf8' });
    if (probe.status === 0) return { executable: candidate, version: (probe.stdout || probe.stderr).trim() };
  }
  throw new Error(`No Chrome/Chromium executable found. Tried: ${candidates.join(', ')}`);
}

class CdpClient {
  constructor(url) {
    this.url = url;
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
  }

  async connect() {
    assert.equal(typeof WebSocket, 'function', 'Real-browser smoke requires Node.js with global WebSocket support (Node 22+).');
    this.socket = new WebSocket(this.url);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('Timed out connecting to Chrome DevTools Protocol')), 10_000);
      this.socket.addEventListener('open', () => {
        clearTimeout(timer);
        resolve();
      }, { once: true });
      this.socket.addEventListener('error', (event) => {
        clearTimeout(timer);
        reject(event.error || new Error('Chrome DevTools Protocol WebSocket failed'));
      }, { once: true });
    });
    this.socket.addEventListener('message', (event) => {
      const message = JSON.parse(String(event.data));
      if (message.id && this.pending.has(message.id)) {
        const { resolve, reject } = this.pending.get(message.id);
        this.pending.delete(message.id);
        if (message.error) reject(new Error(`${message.error.code}: ${message.error.message}`));
        else resolve(message.result || {});
        return;
      }
      if (message.method) {
        for (const listener of this.listeners.get(message.method) || []) listener(message.params || {});
      }
    });
  }

  on(method, listener) {
    const listeners = this.listeners.get(method) || [];
    listeners.push(listener);
    this.listeners.set(method, listeners);
  }

  call(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.socket.send(JSON.stringify({ id, method, params }));
    });
  }

  close() {
    this.socket?.close();
  }
}

async function waitFor(predicate, description, timeoutMs = 12_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`Timed out waiting for ${description}`);
}

async function readDevToolsActivePort(userDataDir) {
  try {
    const activePort = await readFile(path.join(userDataDir, 'DevToolsActivePort'), 'utf8');
    const [port, browserPath] = activePort.trim().split(/\r?\n/);
    if (!/^\d+$/.test(port || '') || !browserPath?.startsWith('/')) return '';
    return `ws://127.0.0.1:${port}${browserPath}`;
  } catch (error) {
    if (error?.code === 'ENOENT') return '';
    throw error;
  }
}

async function waitForChromeDevTools(processHandle, userDataDir, getStderr, timeoutMs = 30_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const activePortUrl = await readDevToolsActivePort(userDataDir);
    if (activePortUrl) return activePortUrl;

    const stderr = getStderr();
    const loggedEndpoint = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/)?.[1];
    if (loggedEndpoint) return loggedEndpoint;

    if (processHandle.exitCode !== null || processHandle.signalCode !== null) {
      throw new Error(
        `Chrome exited before exposing DevTools (exit=${processHandle.exitCode ?? 'null'}, signal=${processHandle.signalCode ?? 'null'}).\n` +
        `Chrome stderr:\n${stderr.trim() || '(empty)'}`,
      );
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }

  const stderr = getStderr();
  throw new Error(
    `Timed out waiting for Chrome DevTools endpoint after ${timeoutMs}ms.\n` +
    `Chrome stderr:\n${stderr.trim() || '(empty)'}`,
  );
}

async function main() {
  const chrome = findChrome();
  const userDataDir = await mkdtemp(path.join(tmpdir(), 'planning-skills-browser-smoke-'));
  const publisherDir = await mkdtemp(path.join(tmpdir(), 'planning-publisher-browser-smoke-'));
  const publisherHtml = path.join(publisherDir, 'shaped-work.html');
  const groceryHtml = path.join(publisherDir, 'grocery-ontology.html');

  const publisherSvgDir = path.join(publisherDir, 'boards');
  const repositoryRoot = path.resolve(siteDirectory, '..');
  const publisherRun = spawnSync(
    'python3',
    [
      path.join(repositoryRoot, 'scripts', 'publish-shaped-work.py'),
      '--planning-dir',
      path.join(repositoryRoot, 'tests', 'fixtures', 'planning-publisher-current-contract'),
      '--output',
      publisherHtml,
      '--svg-dir',
      publisherSvgDir,
    ],
    { encoding: 'utf8' },
  );
  assert.equal(
    publisherRun.status,
    0,
    `Planning Publisher fixture generation failed:\n${publisherRun.stderr || publisherRun.stdout}`,
  );
  const groceryRun = spawnSync('python3', [
    path.join(repositoryRoot, 'scripts', 'publish-shaped-work.py'),
    '--planning-dir', path.join(repositoryRoot, 'examples', 'simple-grocery-list'),
    '--output', path.join(publisherDir, 'grocery-shaped.html'),
    '--ontology-output', groceryHtml,
  ], { encoding: 'utf8' });
  assert.equal(groceryRun.status, 0,
    `Grocery product ontology generation failed:\n${groceryRun.stderr || groceryRun.stdout}`);

  const programFrontier = path.join(publisherDir, 'program-frontier.html');
  const programRun = spawnSync('python3', [
    path.join(repositoryRoot, 'evals', 'lead-user-cumulative', 'run.py'),
    '--out', path.join(publisherDir, 'comparative.json'), '--frontier', programFrontier,
  ], { encoding: 'utf8' });
  assert.equal(programRun.status, 0, 'Cumulative frontier generation failed: ' + (programRun.stderr || programRun.stdout));

  const staticReport = path.join(publisherDir, 'decision-report.html');
  const reportPdf = path.join(publisherDir, 'decision-report.pdf');
  const reportScript = path.join(repositoryRoot, 'lead-user-research', 'scripts', 'render_decision_report.py');
  const reportStudy = path.join(repositoryRoot, 'lead-user-research', 'examples', 'reference-study');
  const reportRun = spawnSync('python3', [reportScript, reportStudy, staticReport], { encoding: 'utf8' });
  assert.equal(reportRun.status, 0, 'Static decision report generation failed: ' + (reportRun.stderr || reportRun.stdout));
  const pdfRun = spawnSync('python3', [reportScript, reportStudy, reportPdf, '--format', 'pdf', '--chrome', chrome.executable],
    { encoding: 'utf8', timeout: 120000 });
  assert.equal(pdfRun.status, 0, 'Decision PDF generation failed: ' + (pdfRun.stderr || pdfRun.stdout || pdfRun.error));
  const pdfBytes = await readFile(reportPdf);
  assert.equal(pdfBytes.subarray(0, 5).toString(), '%PDF-');
  assert.ok(pdfBytes.length > 10000, 'PDF unexpectedly small');
  const extracted = spawnSync('pdftotext', [reportPdf, '-'], { encoding: 'utf8' });
  assert.equal(extracted.status, 0, 'PDF text extraction failed: ' + (extracted.stderr || extracted.error));
  const pdfText = extracted.stdout.replace(/\s+/g, ' ');
  for (const phrase of ['Synthetic reference fixture', 'Recommendation', 'Distinct linked finding records per need',
      'Recorded contradictory findings', '3 (F2, F3, F4)', 'Evidence and record index']) {
    assert.ok(pdfText.includes(phrase), 'Printed PDF omitted ' + phrase);
  }

  const groceryUrl = pathToFileURL(groceryHtml).href;
  const publisherUrl = pathToFileURL(publisherHtml).href;
  const targetUrl = process.env.PORTAL_SMOKE_URL || pathToFileURL(htmlPath).href;
  const requiresDirectFile = !process.env.PORTAL_SMOKE_URL;
  const args = [
    '--headless=new',
    '--no-sandbox',
    '--disable-gpu',
    '--disable-dev-shm-usage',
    '--disable-background-networking',
    '--allow-file-access-from-files',
    '--disable-default-apps',
    '--disable-extensions',
    '--disable-sync',
    '--metrics-recording-only',
    '--no-first-run',
    '--remote-debugging-port=0',
    `--user-data-dir=${userDataDir}`,
    targetUrl,
  ];
  const processHandle = spawn(chrome.executable, args, { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderr = '';
  processHandle.stderr.setEncoding('utf8');
  processHandle.stderr.on('data', (chunk) => {
    stderr += chunk;
  });

  let client;
  const runtimeErrors = [];
  try {
    const debuggingUrl = await waitForChromeDevTools(processHandle, userDataDir, () => stderr);
    const endpoint = new URL(debuggingUrl);
    const targets = await fetch(`http://${endpoint.host}/json/list`).then((response) => response.json());
    const page = targets.find((target) => target.type === 'page' && target.url === targetUrl) || targets.find((target) => target.type === 'page');
    assert.ok(page?.webSocketDebuggerUrl, 'Chrome did not expose the portal page target.');

    client = new CdpClient(page.webSocketDebuggerUrl);
    await client.connect();
    client.on('Runtime.exceptionThrown', ({ exceptionDetails }) => {
      runtimeErrors.push(`exception: ${exceptionDetails?.text || 'unknown runtime exception'}`);
    });
    client.on('Runtime.consoleAPICalled', ({ type, args: consoleArgs }) => {
      if (!['error', 'assert'].includes(type)) return;
      runtimeErrors.push(`console.${type}: ${(consoleArgs || []).map((entry) => entry.value ?? entry.description ?? '').join(' ')}`);
    });
    client.on('Log.entryAdded', ({ entry }) => {
      if (entry?.level === 'error') runtimeErrors.push(`log.error: ${entry.text}`);
    });
    await Promise.all([
      client.call('Runtime.enable'),
      client.call('Page.enable'),
      client.call('Log.enable'),
    ]);

    const evaluate = async (expression) => {
      const result = await client.call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (result.exceptionDetails) throw new Error(result.exceptionDetails.text || 'Runtime.evaluate failed');
      return result.result?.value;
    };

    await waitFor(() => evaluate('window.__PLANNING_PORTAL_READY__ === true'), 'portal readiness');
    assert.equal(await evaluate('document.title'), 'Planning Skills Lab — Watch a plan take shape');
    assert.equal(await evaluate('document.querySelector("h1")?.textContent'), 'Watch a plan take shape.');
    assert.ok(await evaluate('(document.body.textContent || "").length > 1000'), 'Portal rendered too little content.');
    if (requiresDirectFile) assert.equal(await evaluate('location.protocol'), 'file:', 'Smoke test must exercise direct file:// opening.');

    // Exercise a real keyboard activation on the focused Next button.
    await evaluate('document.querySelector(\'[data-action="next-walkthrough-stage"]\').focus(); true');
    assert.equal(await evaluate('document.activeElement?.getAttribute("data-action")'), 'next-walkthrough-stage');
    await client.call('Input.dispatchKeyEvent', {
      type: 'keyDown',
      key: 'Enter',
      code: 'Enter',
      text: '\r',
      unmodifiedText: '\r',
      windowsVirtualKeyCode: 13,
      nativeVirtualKeyCode: 13,
    });
    await client.call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
    await waitFor(
      () => evaluate('document.querySelector("#walkthrough-stage-title")?.textContent === "Separate the problem from the idea."'),
      'keyboard-driven stage change',
    );

    // Jump to the behavior stage and prove Mermaid rendered in the real browser.
    await evaluate('document.querySelector(\'[data-action="select-walkthrough-stage"][data-stage-index="4"]\').click(); true');
    await waitFor(
      () => evaluate('Boolean(document.querySelector(\'.walkthrough-mermaid[data-processed="true"] svg\'))'),
      'Mermaid SVG rendering',
    );

    // Re-run the initial view at a phone-sized viewport and reject document-level horizontal overflow.
    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390,
      height: 844,
      deviceScaleFactor: 1,
      mobile: true,
    });
    await client.call('Page.reload', { ignoreCache: true });
    await waitFor(() => evaluate('window.__PLANNING_PORTAL_READY__ === true'), 'mobile portal readiness');
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), 'Phone viewport has document-level horizontal overflow.');
    assert.equal(await evaluate('window.innerWidth'), 390);

    // The optional companion links must render at phone width without breaking
    // the offline portal or causing page-level horizontal scrolling.
    await evaluate('location.hash = "#/compass"; true');
    await waitFor(
      () => evaluate('document.querySelectorAll(".optional-tools-grid .optional-tool").length === 3'),
      'optional tools on the mobile Compass',
    );
    assert.ok(
      await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Optional companion tools cause horizontal overflow on a phone',
    );
    assert.ok(
      await evaluate('[...document.querySelectorAll(".optional-tool")].every(el => el.getAttribute("href")?.startsWith("https://"))'),
      'Companion tools should link to separate HTTPS resources',
    );

    // Exercise the generated Planning Publisher artifact in the same real browser.
    await client.call('Emulation.clearDeviceMetricsOverride');
    await client.call('Page.navigate', { url: publisherUrl });
    await waitFor(
      () => evaluate('document.title === "Checkout Assist · Shaped Work"'),
      'Planning Publisher shaped-work page',
    );
    assert.ok(
      await evaluate('Boolean(document.querySelector(\'[data-plan-id="SK1"]\'))'),
      'Targeted sketch did not render with its stable ID.',
    );
    assert.equal(
      await evaluate('document.querySelector("details.shape-alt")?.open'),
      false,
      'Unselected candidate should be collapsed by default.',
    );

    await evaluate('document.querySelector(\'[data-plan-id="U1"]\').click(); true');
    await waitFor(
      () => evaluate('document.querySelectorAll(\'[data-plan-id="U1"].hit\').length > 0'),
      'stable-ID inspector highlight',
    );
    assert.ok(
      await evaluate('document.querySelector("#inspector")?.classList.contains("show")'),
      'Stable-ID inspector did not open.',
    );

    await evaluate('document.querySelector(\'[data-scope="V1"]\').click(); true');
    await waitFor(
      () => evaluate('document.body.classList.contains("scope-mode")'),
      'slice isolation mode',
    );
    assert.ok(
      await evaluate('document.querySelectorAll("[data-plan-id].dim").length > 0'),
      'Slice isolation did not dim out-of-scope planning elements.',
    );
    await evaluate('document.querySelector(\'[data-scope=""]\').click(); true');
    await waitFor(
      () => evaluate('!document.body.classList.contains("scope-mode")'),
      'full-system restoration',
    );

    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390,
      height: 844,
      deviceScaleFactor: 1,
      mobile: true,
    });
    await client.call('Page.reload', { ignoreCache: true });
    await waitFor(
      () => evaluate('document.readyState === "complete" && document.title === "Checkout Assist · Shaped Work"'),
      'mobile Planning Publisher readiness',
    );
    assert.ok(
      await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Planning Publisher phone viewport has document-level horizontal overflow.',
    );

    // Acceptance test of the public ontology viewer using actual canonical
    // grocery-list planning, not hand-written browser fixture content.
    await client.call('Emulation.clearDeviceMetricsOverride');
    await client.call('Page.navigate', { url: groceryUrl });
    await waitFor(() => evaluate('document.querySelectorAll("#items .item").length === 6'),
      'six grocery requirements in ontology');
    assert.equal(await evaluate('document.querySelector("h1")?.textContent'), 'Simple Grocery List');
    assert.equal(await evaluate('document.querySelector("#requirements-value")?.textContent'), '6 accepted');
    assert.equal(await evaluate('document.querySelector("#slice-value")?.textContent'), 'V1');
    assert.ok(await evaluate('document.querySelector("#notice")?.textContent.includes("No product-intent extension yet")'));
    await evaluate('document.querySelector("[data-tab=decisions]").click(); true');
    assert.equal(await evaluate('document.querySelectorAll("#items .item").length'), 1,
      'Recorded human selection should appear under Decisions');
    assert.ok(await evaluate('document.querySelector("#detail")?.textContent.includes("simpler")'),
      'Human-selected shape rationale should remain visible');
    await evaluate('document.querySelector("[data-tab=promises]").click(); true');
    await evaluate('(()=>{const field=document.querySelector("#search"); field.value="persists"; field.dispatchEvent(new Event("input",{bubbles:true})); return true})()');
    assert.equal(await evaluate('document.querySelectorAll("#items .item").length'), 1);
    await evaluate('(()=>{const field=document.querySelector("#search"); field.value=""; field.dispatchEvent(new Event("input",{bubbles:true})); return true})()');
    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390, height: 844, deviceScaleFactor: 1, mobile: true,
    });
    await client.call('Page.reload', { ignoreCache: true });
    await waitFor(() => evaluate('document.querySelectorAll("#items .item").length === 6'),
      'mobile grocery ontology');
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Ontology page has document-level horizontal overflow on mobile');
    await evaluate('document.querySelector("[data-tab=coverage]").focus(); true');
    await client.call('Input.dispatchKeyEvent', {
      type: 'keyDown', key: 'Enter', code: 'Enter', text: '\r',
      unmodifiedText: '\r', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13,
    });
    await client.call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter',
      windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 });
    assert.ok(await evaluate('document.querySelector("#items")?.textContent.includes("No linked checks")'),
      'Unknown verification must not appear as a pass');


    // Real browser handoff and import: open the standalone Shaping Board, not a mocked DOM.
    await client.call('Emulation.clearDeviceMetricsOverride');
    const boardUrl=pathToFileURL(path.join(siteDirectory,'shaping-board','index.html')).href;
    await client.call('Page.navigate',{url:boardUrl});
    await waitFor(()=>evaluate('document.querySelector("[data-top=workspace]")!==null'),'Shaping Board readiness');
    await evaluate('document.querySelector("[data-top=workspace]").click(); true');
    assert.ok(await evaluate('document.querySelector("main").textContent.includes("AI Workspace")'),
      'Workspace tab should be visible in real browser');
    await evaluate('(()=>{const select=document.querySelector("[data-bridge-provider]");select.value="gemini";select.dispatchEvent(new Event("change",{bubbles:true}));return true})()');
    assert.ok(await evaluate('bridgePrompt().includes("Gemini CLI")'),'provider selection must change handoff');
    await client.call('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:publisherDir});
    await evaluate('document.querySelector("[data-act=bridge-package]").click(); true');
    let zipFile='';
    await waitFor(async()=>{
      zipFile=(await readdir(publisherDir)).find(name=>name.endsWith('-ai-workspace.zip'))||'';
      return Boolean(zipFile);
    },'actual Board AI workspace download');
    const zipBytes=await readFile(path.join(publisherDir,zipFile));
    assert.equal(zipBytes.subarray(0,4).toString('hex'),'504b0304');
    for(const expected of ['planning/shaping.board.json','planning/AI-START-HERE.md','README-SHAPING-WORKSPACE.md']){
      assert.ok(zipBytes.includes(Buffer.from(expected)),'Downloaded ZIP missing '+expected);
    }
    // Create a valid proposed revision on disk and import it using a real file input.
    const proposedBoard=JSON.parse(await evaluate('JSON.stringify(bridgePortable())'));
    const unchangedText=proposedBoard.reqs[0].text;
    proposedBoard.reqs[0].text='Browser-reviewed change '+('FULL-DETAIL-'.repeat(520));
    const proposalFile=path.join(publisherDir,'ai-proposal.board.json');
    await writeFile(proposalFile,JSON.stringify(proposedBoard));
    const rootNode=(await client.call('DOM.getDocument')).root;
    const inputNode=await client.call('DOM.querySelector',{nodeId:rootNode.nodeId,selector:'#imp-proposal'});
    assert.ok(inputNode.nodeId,'Board must have proposal file input');
    await client.call('DOM.setFileInputFiles',{files:[proposalFile],nodeId:inputNode.nodeId});
    await waitFor(()=>evaluate('B.proposal!==null'),'real file import');
    assert.equal(await evaluate('M.reqs[0].text'),unchangedText,'Import must not alter planning data');
    assert.equal(await evaluate('bridgeEntries(bridgeDiff()[0]).length'),1);
    assert.ok(await evaluate('document.querySelector("main").textContent.includes("reqs · R1")'));
    assert.ok(await evaluate('document.querySelector("main").textContent.includes("FULL-DETAIL-".repeat(520))'),
      'Long proposal must be visible completely, not silently shortened');
    await evaluate('document.querySelector("[data-act=bridge-apply-design]").click(); true');
    assert.equal(await evaluate('M.reqs[0].text'),proposedBoard.reqs[0].text);
    assert.equal(await evaluate('M.reqs[0].auth'),"Working");
    assert.equal(await evaluate('M.selectionAuthority'),"Working");
    await evaluate('document.querySelector("[data-top=ontology]").click();true');
    assert.ok(await evaluate('document.querySelector("main").textContent.includes("Product map")'));
    await client.call('Emulation.setDeviceMetricsOverride',{
      width:390,height:844,deviceScaleFactor:1,mobile:true
    });
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Workspace Board has document-level overflow on phone');
    await evaluate('document.querySelector("[data-top=workspace]").click();true');
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'AI Workspace has document-level overflow on phone');
    await client.call('Emulation.clearDeviceMetricsOverride');

    // Exercise the new native interaction circuit in the real Board. A pointer
    // gesture must make only a temporary draft; the established patch-review
    // gate is the only way to change the canonical model.
    const invitePlan=JSON.parse(await readFile(path.join(siteDirectory,'shaping-board','composition-invite-interaction.json'),'utf8'));
    await client.call('Emulation.setDeviceMetricsOverride',{width:1800,height:1100,deviceScaleFactor:1,mobile:false});
    await evaluate('M.options[0].dsl='+JSON.stringify(invitePlan.base_dsl)+';M.options[0].composition='+JSON.stringify(JSON.stringify(invitePlan))+';delete M.options[0].compositionView;B.patch=null;M.selectionAuthority="Accepted";T.top="shape";T.sub="board";T.view="paths";T.opt=0;T.story=T.rq=null;render();true');
    assert.equal(await evaluate('document.querySelectorAll("#dia g[data-wire]").length'),3);
    assert.equal(await evaluate('document.querySelectorAll("#dia g[data-node][data-kind=decision]").length'),0);
    assert.equal(await evaluate('document.querySelector("#dia .bb-system-language").open'),false);
    await evaluate('document.querySelector("#dia .bb-system-language").open=true;document.querySelector("#dia [data-transition-detail]").open=true;true');
    assert.ok(await evaluate('document.querySelector("#dia [data-transition-detail]").textContent.includes("Q1 yes N1")'));
    await evaluate('document.querySelector("#dia .bb-system-language").open=false;document.querySelector("#bb-wire-editor").open=true;document.querySelector("#bb-pick-wire").click();true');
    const endpoints=await evaluate(`(()=>{const find=id=>{const el=document.querySelector('#dia g[data-node="'+id+'"] text:last-of-type');const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,id};};document.querySelector('#dia').scrollIntoView({block:"start"});const points=[find("U4"),find("P3")];return points.map(p=>({...p,hit:document.elementFromPoint(p.x,p.y)?.closest("g[data-node]")?.dataset.node}));})()`);
    assert.deepEqual(endpoints.map(p=>p.hit),['U4','P3'],'both visible endpoints must actually be hittable: '+JSON.stringify(endpoints));
    const [startWire,endWire]=endpoints;
    await client.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:startWire.x,y:startWire.y});
    await client.call('Input.dispatchMouseEvent',{type:'mousePressed',x:startWire.x,y:startWire.y,button:'left',buttons:1,clickCount:1});
    for(let i=1;i<=8;i++)await client.call('Input.dispatchMouseEvent',{type:'mouseMoved',x:startWire.x+(endWire.x-startWire.x)*i/8,y:startWire.y+(endWire.y-startWire.y)*i/8,button:'left',buttons:1});
    assert.ok(await evaluate('!!document.querySelector("#dia [data-wire-draft]")'),'live draft line must appear during pointer movement');
    await client.call('Input.dispatchMouseEvent',{type:'mouseReleased',x:endWire.x,y:endWire.y,button:'left',buttons:0,clickCount:1});
    assert.equal(await evaluate('document.querySelector("#bb-wire-from").value'),"U4");
    assert.equal(await evaluate('document.querySelector("#bb-wire-to").value'),"P3");
    assert.equal(await evaluate('M.options[0].dsl'),invitePlan.base_dsl);
    assert.equal(await evaluate('M.selectionAuthority'),"Accepted");
    await evaluate('document.querySelector("#bb-review-wire").click();true');
    assert.equal(await evaluate('B.patch.operations[0].from'),"U4");
    assert.equal(await evaluate('B.patch.operations[0].to'),"P3");
    assert.equal(await evaluate('M.options[0].dsl'),invitePlan.base_dsl);
    assert.equal(await evaluate('M.selectionAuthority'),"Accepted");
    assert.ok(await evaluate('!!document.querySelector("[data-act=bb-apply]")'),'existing patch-review surface should open');
    await evaluate('document.querySelector("[data-act=bb-apply]").click();true');
    assert.ok(await evaluate('M.options[0].dsl.includes("U4 -> P3 : navigate")'));
    assert.equal(await evaluate('M.selectionAuthority'),"Working");
    console.log("PASS direct interaction arrows, real mouse drag, canonical patch review and Working-only application");

    // Mobile and keyboard regression: verify the actual Board rather than a
    // standalone diagram. Keep the diagram at natural scale inside its own
    // scroll region; test a real keyboard activation and visual-only view change.
    const chunkPlan=JSON.parse(await readFile(path.join(siteDirectory,'shaping-board','composition-search-chunk.json'),'utf8'));
    await client.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await evaluate('M.options[0].dsl='+JSON.stringify(chunkPlan.base_dsl)+';M.options[0].composition='+JSON.stringify(JSON.stringify(chunkPlan))+';delete M.options[0].compositionView;B.patch=null;M.selectionAuthority="Accepted";T.top="shape";T.sub="board";T.view="paths";T.opt=0;T.story=T.rq=null;render();true');
    assert.equal(await evaluate('document.querySelectorAll("#dia g[data-wire]").length'),1);
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Interaction Board has document-level overflow on phone');
    const canvas=await evaluate(`(()=>{const el=document.querySelector('#dia [aria-label="Scrollable interaction schematic"]');const svg=el.querySelector('svg');return {client:el.clientWidth,scroll:el.scrollWidth,actual:svg.getBoundingClientRect().width,declared:Number(svg.getAttribute('width')),focusable:el.tabIndex===0};})()`);
    assert.ok(canvas.focusable && canvas.scroll>canvas.client,'Wide diagram must have a focusable local scroll region');
    assert.ok(Math.abs(canvas.actual-canvas.declared)<=1,'Phone must not shrink schematic typography');
    await evaluate('document.querySelector("#dia .bb-system-language summary").focus();true');
    assert.ok(await evaluate('document.activeElement===document.querySelector("#dia .bb-system-language summary")'));
    await client.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',unmodifiedText:'\r',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await client.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await waitFor(()=>evaluate('document.querySelector("#dia .bb-system-language").open'),'Keyboard must open system language');
    await evaluate('document.querySelector("#dia [data-bb-reset]").closest("details").open=true;document.querySelector("#dia [data-bb-step]").focus();true');
    await client.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',unmodifiedText:'\r',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await client.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await waitFor(()=>evaluate('document.querySelector("#dia [data-bb-step]").getAttribute("aria-pressed")==="true"'),'Keyboard must activate trace step');
    await evaluate('document.querySelector("#dia [data-bb-reset]").focus();true');
    await client.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',unmodifiedText:'\r',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await client.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await waitFor(()=>evaluate('document.querySelector("#dia [data-bb-step]").getAttribute("aria-pressed")==="false"'),'Keyboard must reset trace');
    await evaluate('(()=>{const select=document.querySelector("[data-composition-view=\\\"0\\\"]");select.value="search-detail";select.dispatchEvent(new Event("change",{bubbles:true}));return true})()');
    assert.equal(await evaluate('document.querySelectorAll("#dia g[data-wire]").length'),3);
    assert.equal(await evaluate('M.options[0].dsl'),chunkPlan.base_dsl);
    assert.equal(await evaluate('M.selectionAuthority'),"Accepted");
    assert.equal(await evaluate('B.patch'),null);
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Detailed composition has document-level overflow on phone');
    console.log("PASS mobile natural-scale composition, keyboard disclosure and trace, visual-only chunk view");

    await client.call('Emulation.clearDeviceMetricsOverride');

    const frontierPath = path.resolve(siteDirectory, '..', 'lead-user-research', 'examples',
      'buildmap-coordination', 'frontier.html');
    await client.call('Page.navigate', { url: pathToFileURL(frontierPath).href });
    await waitFor(() => evaluate('document.querySelector("#summary")?.textContent.includes("INVESTIGATE")'),
      'BuildMap study decision');
    assert.match(await evaluate('document.querySelector("#summary").textContent'), /Interpretation provisional/);
    assert.match(await evaluate('document.querySelector("#summary").textContent'), /Human review not reviewed/);
    assert.match(await evaluate('document.querySelector("#summary").textContent'), /Discovery branch independence insufficient/);
    const allRecords = await evaluate('document.querySelectorAll("#list li").length');
    const matchedRecords = await evaluate(`(() => {
      const field = document.querySelector("#search");
      field.value = "clean merge";
      field.dispatchEvent(new Event("input"));
      return document.querySelectorAll("#list li").length;
    })()`);
    assert.ok(matchedRecords > 0 && matchedRecords < allRecords);
    await evaluate('document.querySelector("#summary a").click(); true');
    await waitFor(() => evaluate(`document.querySelector('#record a[href^="#study-1-e"]') !== null`),
      'finding linked to empirical evidence');
    assert.equal(await evaluate('document.activeElement.id'), 'focus');
    await evaluate(`document.querySelector('#record a[href^="#study-1-e"]').click(); true`);
    await waitFor(() => evaluate(`document.querySelector('#record a[href^="#study-1-src"]') !== null`),
      'evidence linked to a registered source');
    await evaluate(`document.querySelector('#record a[href^="#study-1-src"]').click(); true`);
    await waitFor(() => evaluate(`document.querySelector('#record a[href^="https://"]') !== null`),
      'link to original public evidence');
    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390, height: 844, deviceScaleFactor: 1, mobile: true,
    });
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'BuildMap frontier has document-level overflow on phone');
    await client.call('Emulation.clearDeviceMetricsOverride');


    await client.call('Page.navigate', { url: pathToFileURL(programFrontier).href });
    await waitFor(() => evaluate('document.querySelector("#summary")?.textContent.includes("agent autonomy")'),
      'cumulative research program');
    const activate = async (label) => {
      assert.ok(await evaluate('(() => { const link = [...document.querySelectorAll("a")].find(a => a.textContent.includes(' + JSON.stringify(label) + ')); if (!link) return false; link.focus(); return true; })()'));
      const key = { key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13 };
      await client.call('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...key });
      await client.call('Input.dispatchKeyEvent', { type: 'keyUp', ...key });
      await waitFor(() => evaluate('document.querySelector("#record-title").textContent.includes(' + JSON.stringify(label) + ')'),
        'keyboard navigation to program record');
      assert.equal(await evaluate('document.activeElement.id'), 'focus');
    };
    await activate('Record which downstream task');
    assert.ok(await evaluate('document.querySelector("#record").textContent.includes("UNSUPPORTED")'));
    await activate('prior-alpha · T1');
    await activate('prior-alpha · E1');
    assert.ok(await evaluate('document.querySelector("#record").textContent.includes("referenced by")'));
    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390, height: 844, deviceScaleFactor: 1, mobile: true,
    });
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'),
      'Cumulative frontier has document-level overflow on phone');
    await client.call('Emulation.clearDeviceMetricsOverride');


    await client.call('Page.navigate', { url: pathToFileURL(staticReport).href });
    await waitFor(() => evaluate('document.querySelector("#record-index") !== null'), 'static decision report');
    assert.ok(await evaluate('document.querySelector("#visual-evidence .decision-chart") !== null'), 'Missing visual evidence');
    const reportCheck = await evaluate(`(() => {
      const ids = [...document.querySelectorAll('[id]')].map(e=>e.id);
      return {duplicate: ids.length !== new Set(ids).size,
        missing: [...document.querySelectorAll('a[href^="#"]')].filter(a=>!document.getElementById(a.hash.slice(1))).map(a=>a.hash),
        scripts: document.scripts.length,
        bars: [...document.querySelectorAll('#visual-evidence .decision-chart-bar')].map(b=>parseFloat(b.style.width)),
        countText: document.querySelector('#visual-evidence').textContent};
    })()`);
    assert.equal(reportCheck.duplicate, false);
    assert.deepEqual(reportCheck.missing, []);
    assert.equal(reportCheck.scripts, 0);
    assert.ok(await evaluate('document.querySelector("#brief").getBoundingClientRect().top < document.querySelector("#visual-evidence").getBoundingClientRect().top'));
    assert.ok(await evaluate('document.querySelector("#record-index").closest("details").open === false'));
    const evidenceHash = await evaluate('document.querySelector("#record-index article[id]").id');
    await evaluate('location.hash = ' + JSON.stringify(evidenceHash));
    await waitFor(() => evaluate('document.querySelector("#record-index").closest("details").open'), 'native evidence fragment opens disclosure');
    assert.ok(await evaluate('document.getElementById(' + JSON.stringify(evidenceHash) + ').getBoundingClientRect().height > 0'));
    assert.ok(reportCheck.bars.every(n=>Number.isFinite(n)&&n>=0&&n<=100));
    assert.ok(reportCheck.bars.includes(100));
    assert.ok(reportCheck.countText.includes('Recorded contradictory findings'));
    await client.call('Emulation.setDeviceMetricsOverride', {
      width: 390, height: 844, deviceScaleFactor: 1, mobile: true,
    });
    assert.ok(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), 'Decision report has phone overflow');
    await client.call('Emulation.clearDeviceMetricsOverride');
    await client.call('Emulation.setEmulatedMedia', { media: 'print' });
    assert.ok(await evaluate('getComputedStyle(document.querySelector("nav")).display === "none"'));
    assert.ok(await evaluate('getComputedStyle(document.querySelector(".report-table")).overflowX === "visible"'));
    await client.call('Emulation.setEmulatedMedia', { media: '' });
    console.log('PASS static decision report, resolved links, mobile layout, print CSS and extracted PDF content');

    assert.deepEqual(runtimeErrors, [], `Real browser reported runtime errors:\n${runtimeErrors.join('\n')}`);
    console.log(`PASS real-browser smoke: ${chrome.version}`);
    console.log(`PASS ${requiresDirectFile ? 'direct file:// open, ' : ''}portal, Planning Publisher, grocery ontology, Board AI workspace, BuildMap frontier, and cumulative research frontier`);
  } finally {
    client?.close();
    if (processHandle.exitCode === null && processHandle.signalCode === null) {
      processHandle.kill('SIGTERM');
      await Promise.race([
        new Promise((resolve) => processHandle.once('exit', resolve)),
        new Promise((resolve) => setTimeout(resolve, 2_000)),
      ]);
    }
    await rm(userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
    await rm(publisherDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  }
}

await main();
