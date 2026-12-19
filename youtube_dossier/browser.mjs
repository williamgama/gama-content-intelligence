import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [videoId, framesDir, durationArg, modeArg] = process.argv.slice(2);
const mode = modeArg || "full";
const captionsOnly = mode === "captions-only";
const expectedDuration = Number(durationArg) || 0;
const errors = [];
const result = {
  video_id: videoId,
  likes_count: null,
  comments_count: null,
  comments_heading: null,
  comments_loaded_rows: null,
  comments_readable_rows: null,
  comments_recency_loaded_rows: null,
  transcript_rows: 0,
  cue_first_sec: [],
  cue_last_sec: [],
  cue_missing_timestamps: null,
  transcript_absent_confirmed: false,
  cues: [],
  screenshots: [],
  errors,
};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function removeProfile(dir) {
  try { rmSync(dir, { recursive: true, force: true }); } catch { /* perfil temporário; não invalida a coleta */ }
}
function parseCount(label) {
  if (!label) return null;
  const nums = String(label).match(/\d[\d.,]*/g) || [];
  if (!nums.length) return null;
  const n = Number(nums[nums.length - 1].replace(/[.,]/g, ""));
  return Number.isFinite(n) ? n : null;
}
function chromePath() {
  if (process.env.CHROME_BIN) return process.env.CHROME_BIN;
  const mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
  try { readFileSync(mac); return mac; } catch { return "google-chrome"; }
}

const profile = mkdtempSync(join(tmpdir(), "gci012-chrome-"));
if (!captionsOnly) mkdirSync(framesDir, { recursive: true });
const chrome = spawn(chromePath(), [
  "--headless=new",
  `--user-data-dir=${profile}`,
  "--remote-debugging-port=0",
  "--no-first-run",
  "--disable-extensions",
  "--lang=en-US",
  "--window-size=1360,900",
  "about:blank",
], { stdio: "ignore" });

let port = null;
for (let i = 0; i < 70 && !port; i++) {
  await sleep(200);
  try {
    const candidate = readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n")[0].trim();
    if (candidate && (await fetch(`http://127.0.0.1:${candidate}/json/version`)).ok) port = candidate;
  } catch {}
}
if (!port) {
  errors.push("Chrome headless indisponível (DevToolsActivePort não publicado)");
  chrome.kill();
  removeProfile(profile);
  console.log(JSON.stringify(result));
  process.exit(0);
}

const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
const pending = new Map();
ws.onmessage = ({ data }) => {
  const msg = JSON.parse(data);
  if (pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
};
let seq = 0;
function rpc(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`timeout ${method}`)); }, 9000);
    pending.set(id, (msg) => { clearTimeout(timer); msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result); });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function js(expression) {
  const out = await rpc("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  return out.exceptionDetails ? null : out.result.value;
}
async function click(selector) {
  const point = await js(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (!e) return null; e.scrollIntoView({block:'center'}); const r = e.getBoundingClientRect(); return r.width ? {x:r.x+r.width/2, y:r.y+r.height/2} : null; })()`);
  if (!point) return false;
  await rpc("Input.dispatchMouseEvent", { type: "mousePressed", x: point.x, y: point.y, button: "left", clickCount: 1 });
  await rpc("Input.dispatchMouseEvent", { type: "mouseReleased", x: point.x, y: point.y, button: "left", clickCount: 1 });
  return true;
}
const mediaExpr = `(() => { const v = document.querySelector('#movie_player video'); if (!v) return null; const r = v.getBoundingClientRect(); const box = r.width ? {x:r.x, y:r.y, w:r.width, h:r.height} : null; return {time:v.currentTime, duration:Number.isFinite(v.duration)?v.duration:null, ready:v.readyState, paused:v.paused, videoWidth:v.videoWidth, videoHeight:v.videoHeight, ad:document.querySelector('#movie_player')?.classList.contains('ad-showing') || false, box}; })()`;

try {
  await rpc("Page.enable");
  await rpc("Page.navigate", { url: `https://www.youtube.com/watch?v=${videoId}` });
  await sleep(4500);
  let media = await js(mediaExpr);
  if (!captionsOnly) {
    if (media?.paused) {
      await click("#movie_player .ytp-large-play-button, #movie_player .ytp-play-button");
      await sleep(2500);
      media = await js(mediaExpr);
    }
    for (let k = 0; k < 21 && media && (media.ad || (expectedDuration && Math.abs((media.duration ?? 0) - expectedDuration) > 2)); k++) {
      await click("#movie_player .ytp-skip-ad-button, #movie_player .ytp-ad-skip-button");
      await sleep(1700);
      media = await js(mediaExpr);
    }
    if (!media?.videoWidth || media.ad) errors.push("player não expôs o conteúdo do vídeo (anúncio/erro) nesta sessão");
  }

  if (!captionsOnly) {
    const likeLabel = await js(`document.querySelector('like-button-view-model button')?.getAttribute('aria-label') || null`);
    result.likes_count = parseCount(likeLabel);
  }

  // Amostra de frames: seeks reproduzíveis com tempo efetivamente observado.
  await js("window.scrollTo(0,0)");
  const anchors = captionsOnly ? [] : (expectedDuration > 30
    ? [...new Set([2, Math.round(expectedDuration * 0.5), Math.round(expectedDuration * 0.9)])].filter((a) => a < expectedDuration - 2)
    : [2]);
  for (const anchor of anchors) {
    try {
      await js(`(() => { const v = document.querySelector('#movie_player video'); if (v) { v.currentTime = ${anchor}; v.play().catch(() => {}); } })()`);
      let pos = null;
      for (let z = 0; z < 30; z++) {
        await sleep(350);
        pos = await js(mediaExpr);
        if (pos?.ready >= 2 && Math.abs(pos.time - anchor) < 2) break;
      }
      if (!pos?.videoWidth || pos.ready < 2 || Math.abs(pos.time - anchor) >= 2 || !pos.box || pos.ad) {
        // Fallback comprovado em GCI-009: abrir o link público com &t=.
        await rpc("Page.navigate", { url: `https://www.youtube.com/watch?v=${videoId}&t=${anchor}s` });
        await sleep(4500);
        let direct = await js(mediaExpr);
        if (direct?.paused) {
          await click("#movie_player .ytp-large-play-button, #movie_player .ytp-play-button");
          await sleep(1500);
          direct = await js(mediaExpr);
        }
        for (let k = 0; k < 15 && direct && (direct.ad || (expectedDuration && Math.abs((direct.duration ?? 0) - expectedDuration) > 2)); k++) {
          await click("#movie_player .ytp-skip-ad-button, #movie_player .ytp-ad-skip-button");
          await sleep(1700);
          direct = await js(mediaExpr);
        }
        await js("window.scrollTo(0,0)");
        await sleep(300);
        pos = await js(mediaExpr);
        if (!pos?.videoWidth || pos.ready < 2 || Math.abs(pos.time - anchor) >= 15 || !pos.box || pos.box.y < 0 || pos.ad) {
          errors.push(`frame em ~${anchor}s não observado dentro da tolerância`);
          continue;
        }
      }
      const shot = await rpc("Page.captureScreenshot", { format: "jpeg", quality: 65, clip: { x: pos.box.x, y: pos.box.y, width: pos.box.w, height: pos.box.h, scale: 1 } });
      const file = `${videoId}-${anchor}.jpg`;
      writeFileSync(join(framesDir, file), Buffer.from(shot.data, "base64"));
      result.screenshots.push({ anchor_sec: anchor, observed_sec: Math.round(pos.time * 1000) / 1000, file });
    } catch (e) {
      errors.push(`frame em ~${anchor}s: ${e.message}`);
    }
  }
  if (!captionsOnly) await js(`document.querySelector('#movie_player video')?.pause()`);

  // Transcrição: apenas contagem e timestamps; nenhum texto sai do coletor.
  await click("ytd-watch-metadata #description-inline-expander #expand, ytd-watch-metadata #expand");
  await sleep(900);
  let clicked = false;
  const attempts = captionsOnly ? 16 : 1;
  for (let attempt = 0; attempt < attempts && !clicked; attempt++) {
    clicked = await js(`(() => { const b = [...document.querySelectorAll('button')].find((x) => /show transcript|mostrar transcri|transkript anzeigen/i.test(x.textContent) && x.getClientRects().length); if (b) { b.click(); return true; } return false; })()`);
    if (!clicked && captionsOnly) await sleep(400);
  }
  if (!clicked && captionsOnly) {
    // Único acionamento do player neste modo: só se o painel direto falhar.
    let rescue = await js(mediaExpr);
    if (rescue?.paused) {
      await click("#movie_player .ytp-large-play-button, #movie_player .ytp-play-button");
      await sleep(1500);
      rescue = await js(mediaExpr);
    }
    for (let k = 0; k < 10 && rescue?.ad; k++) {
      await click("#movie_player .ytp-skip-ad-button, #movie_player .ytp-ad-skip-button");
      await sleep(1200);
      rescue = await js(mediaExpr);
    }
    for (let attempt = 0; attempt < 8 && !clicked; attempt++) {
      clicked = await js(`(() => { const b = [...document.querySelectorAll('button')].find((x) => /show transcript|mostrar transcri|transkript anzeigen/i.test(x.textContent) && x.getClientRects().length); if (b) { b.click(); return true; } return false; })()`);
      if (!clicked) await sleep(400);
    }
  }
  if (!clicked) errors.push("botão de transcrição não encontrado");
  await sleep(2100);
  const transcript = await js(`(() => {
    const rows = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')];
    const stamps = rows.map((r) => {
      const leaf = [...r.querySelectorAll('*')].find((e) => e.childElementCount === 0 && /^\\d{1,3}:\\d{2}(?::\\d{2})?$/.test(e.textContent.trim()));
      return leaf ? leaf.textContent.trim() : null;
    });
    const toSec = (s) => { if (!s) return null; const p = s.split(':').map(Number); return p.length === 3 ? p[0]*3600+p[1]*60+p[2] : p[0]*60+p[1]; };
    const secs = stamps.map(toSec).filter((x) => x !== null);
    const texts = ${captionsOnly} ? rows.map((r) => {
      const parts = [...r.querySelectorAll('*')].filter((e) => e.childElementCount === 0).map((e) => e.innerText?.trim() || '').filter((s) => s && !/^\\d{1,3}:\\d{2}(:\\d{2})?$/.test(s));
      return parts.sort((a, b) => b.length - a.length)[0] || '';
    }) : rows.map(() => '');
    const cues = ${captionsOnly} ? stamps.map((s, i) => ({ start_sec: toSec(s), text: texts[i] || '' })).filter((c) => c.start_sec !== null && c.text) : [];
    const panel = document.querySelector('ytd-transcript-renderer, #transcript, ytd-engagement-panel-section-list-renderer[target-id="engagement-panel-searchable-transcript"]');
    const panelStyle = panel ? getComputedStyle(panel) : null;
    const panelVisible = !!panel && panel.getClientRects().length > 0 && panelStyle.visibility !== 'hidden' && panelStyle.display !== 'none';
    const panelLoading = panel ? (!!panel.querySelector('tp-yt-paper-spinner-lite, [aria-busy="true"]') || panel.getAttribute('aria-busy') === 'true') : true;
    return { rows: rows.length, first: secs.slice(0, 5), last: secs.slice(-3), missing: stamps.filter((x) => !x).length, cues, panelOpen: panelVisible && !panelLoading };
  })()`);
  if (transcript) {
    result.transcript_rows = transcript.rows;
    result.cue_first_sec = transcript.first;
    result.cue_last_sec = transcript.last;
    result.cue_missing_timestamps = transcript.missing;
    if (captionsOnly && transcript.cues?.length) result.cues = transcript.cues;
    if (captionsOnly && clicked && transcript.rows === 0 && transcript.panelOpen) result.transcript_absent_confirmed = true;
  }

  if (!captionsOnly) {
  // Comentários: contagem e linhas carregadas/legíveis; nenhum texto sai do coletor.
  const commentExpr = `(() => {
    const area = document.querySelector('ytd-comments#comments');
    const rows = [...document.querySelectorAll('ytd-comment-thread-renderer')];
    const heading = area?.querySelector('#count')?.innerText?.trim() || null;
    return { heading, loaded: rows.length, readable: rows.filter((r) => r.querySelector('#content-text')?.textContent?.trim()).length };
  })()`;
  await js(`document.querySelector('ytd-comments#comments')?.scrollIntoView({block:'start'})`);
  await sleep(2200);
  let comments = await js(commentExpr);
  if (comments) {
    result.comments_heading = comments.heading;
    result.comments_count = parseCount(comments.heading);
    result.comments_loaded_rows = comments.loaded;
    result.comments_readable_rows = comments.readable;
  }
  try {
    await click("ytd-comments #sort-menu tp-yt-paper-button, ytd-comments #sort-menu button, ytd-comments #sort-menu yt-sort-filter-sub-menu-renderer");
    await sleep(500);
    const visible = await js(`(() => { const o = [...document.querySelectorAll('tp-yt-paper-item,[role="menuitem"]')].find((x) => /newest first|mais recentes/i.test(x.textContent) && x.getClientRects().length); if (o) { o.click(); return true; } return false; })()`);
    if (visible) {
      await sleep(1600);
      const recent = await js(commentExpr);
      if (recent) result.comments_recency_loaded_rows = recent.loaded;
    }
  } catch (e) {
    errors.push(`ordenação recente de comentários: ${e.message}`);
  }
  }
} catch (e) {
  errors.push(`coletor de navegador: ${e.message}`);
} finally {
  try { ws.close(); } catch {}
  try { await fetch(`http://127.0.0.1:${port}/json/close/${tab.id}`); } catch {}
  chrome.kill();
  removeProfile(profile);
}
console.log(JSON.stringify(result));
