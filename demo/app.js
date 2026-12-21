import {
  CLASSES,
  DEFAULT_CONF,
  DEFAULT_IOU,
  INPUT_SIZE,
  decode,
  iou,
  letterbox,
  nms,
  toImageBoxes,
  toTensor,
} from "./detect.js";

/* global ort */
const ORT_VERSION = "1.31.1";
// One colour per class, in a fixed order (validated categorical palette).
const COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"];
const VIEW = 448;
const MATCH_IOU = 0.5;

const $ = (id) => document.getElementById(id);
const view = $("view");
const ctx = view.getContext("2d");
const input = document.createElement("canvas");
input.width = INPUT_SIZE;
input.height = INPUT_SIZE;
const inputCtx = input.getContext("2d", { willReadFrequently: true });

const state = { session: null, samples: null, image: null, truth: [], raw: [], active: null };

function setStatus(text, isError = false) {
  const el = $("status");
  el.textContent = text;
  el.classList.toggle("error", isError);
  el.hidden = !text;
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`could not load ${src}`));
    img.src = src;
  });
}

// Run the model once at the lowest threshold the slider allows; the slider
// then only filters, so moving it is instant.
async function detect(img, conf = 0.05) {
  const w = img.naturalWidth;
  const h = img.naturalHeight;
  const lb = letterbox(w, h);
  inputCtx.fillStyle = "rgb(114,114,114)";
  inputCtx.fillRect(0, 0, INPUT_SIZE, INPUT_SIZE);
  inputCtx.drawImage(img, lb.left, lb.top, lb.newW, lb.newH);
  const pixels = inputCtx.getImageData(0, 0, INPUT_SIZE, INPUT_SIZE).data;
  const tensor = new ort.Tensor("float32", toTensor(pixels), [1, 3, INPUT_SIZE, INPUT_SIZE]);
  const t0 = performance.now();
  const out = await state.session.run({ [state.session.inputNames[0]]: tensor });
  const ms = performance.now() - t0;
  const y = out[state.session.outputNames[0]];
  const [, rows, anchors] = y.dims;
  const boxes = nms(decode(y.data, anchors, rows - 4, conf), DEFAULT_IOU);
  return { boxes: toImageBoxes(boxes, lb, w, h), ms };
}

function threshold() {
  return Number($("conf").value);
}

function draw() {
  const img = state.image;
  const dpr = window.devicePixelRatio || 1;
  view.width = VIEW * dpr;
  view.height = VIEW * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.fillStyle = "#2b3138";
  ctx.fillRect(0, 0, VIEW, VIEW);
  if (!img) return;
  const s = Math.min(VIEW / img.naturalWidth, VIEW / img.naturalHeight);
  const ox = (VIEW - img.naturalWidth * s) / 2;
  const oy = (VIEW - img.naturalHeight * s) / 2;
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(img, ox, oy, img.naturalWidth * s, img.naturalHeight * s);
  const px = (b) => [ox + b.x1 * s, oy + b.y1 * s, (b.x2 - b.x1) * s, (b.y2 - b.y1) * s];

  if ($("truth").checked) {
    for (const b of state.truth) {
      const r = px(b);
      ctx.setLineDash([]);
      ctx.lineWidth = 3.5;
      ctx.strokeStyle = "rgba(20,24,28,0.75)";
      ctx.strokeRect(...r);
      ctx.setLineDash([6, 4]);
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = "#ffffff";
      ctx.strokeRect(...r);
    }
    ctx.setLineDash([]);
  }

  ctx.font = "600 12px 'Barlow', system-ui, sans-serif";
  ctx.textBaseline = "top";
  for (const b of shown()) {
    const [x, y, w, h] = px(b);
    ctx.lineWidth = 2;
    ctx.strokeStyle = COLORS[b.cls];
    ctx.strokeRect(x, y, w, h);
    const label = `${CLASSES[b.cls]} ${b.score.toFixed(2)}`;
    const tw = ctx.measureText(label).width + 8;
    const ty = y >= 18 ? y - 18 : y + h;
    ctx.fillStyle = COLORS[b.cls];
    ctx.fillRect(x - 1, ty, tw, 18);
    ctx.fillStyle = b.cls === 3 ? "#0b0b0b" : "#ffffff";
    ctx.fillText(label, x + 3, ty + 3);
  }
}

function shown() {
  const t = threshold();
  return state.raw.filter((b) => b.score >= t);
}

function matchCount(found, truth) {
  const used = new Set();
  let hits = 0;
  for (const f of [...found].sort((a, b) => b.score - a.score)) {
    const j = truth.findIndex((t, k) => !used.has(k) && t.cls === f.cls && iou(f, t) >= MATCH_IOU);
    if (j >= 0) {
      used.add(j);
      hits += 1;
    }
  }
  return hits;
}

function render() {
  $("confOut").textContent = threshold().toFixed(2);
  draw();
  const found = shown();
  const list = $("dets");
  list.replaceChildren();
  for (const b of found) {
    const li = document.createElement("li");
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = COLORS[b.cls];
    const name = document.createElement("span");
    name.textContent = CLASSES[b.cls].replace(/_/g, " ");
    const score = document.createElement("span");
    score.className = "num";
    score.textContent = b.score.toFixed(2);
    li.append(sw, name, score);
    list.append(li);
  }
  let text;
  if (!state.image) {
    text = "";
  } else if (state.active === "upload") {
    text = found.length ? `${found.length} defect${found.length > 1 ? "s" : ""} found.` : "No defects found at this threshold.";
  } else {
    const hits = matchCount(found, state.truth);
    const extra = found.length - hits;
    text =
      `Found ${hits} of the ${state.truth.length} labelled defect${state.truth.length === 1 ? "" : "s"}` +
      (extra ? `, plus ${extra} box${extra === 1 ? "" : "es"} that match no label.` : ".");
  }
  $("summary").textContent = text;
}

async function show(img, truth, active) {
  state.image = img;
  state.truth = truth;
  state.active = active;
  const res = await detect(img);
  state.raw = res.boxes;
  $("timing").textContent = `Model ran in ${Math.round(res.ms)} ms on this device (WebAssembly).`;
  render();
}

async function openSample(i) {
  const s = state.samples.items[i];
  document.querySelectorAll(".samples button").forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));
  setStatus("Loading image...");
  try {
    const img = await loadImage(state.samples.image_base + s.image);
    setStatus("");
    await show(img, s.truth, i);
  } catch (err) {
    setStatus(`${err.message}. Hugging Face may be unreachable; try uploading an image instead.`, true);
  }
}

function buildSamples() {
  const ul = $("samples");
  state.samples.items.forEach((s, i) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("aria-pressed", "false");
    const img = document.createElement("img");
    img.alt = "";
    img.loading = "lazy";
    img.crossOrigin = "anonymous";
    img.src = state.samples.image_base + s.image;
    const cap = document.createElement("span");
    cap.textContent = s.name.replace(/_(\d+)$/, " $1").replace(/_/g, " ");
    btn.append(img, cap);
    btn.addEventListener("click", () => openSample(i));
    li.append(btn);
    ul.append(li);
  });
  const legend = $("legend");
  CLASSES.forEach((c, i) => {
    const li = document.createElement("li");
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = COLORS[i];
    li.append(sw, document.createTextNode(c.replace(/_/g, " ")));
    legend.append(li);
  });
}

function buildScores(meta) {
  const rows = $("scoreRows");
  rows.replaceChildren();
  const names = { pytorch: "PyTorch (.pt, used by the app)", onnx: "ONNX (.onnx, used on this page)" };
  for (const key of ["pytorch", "onnx"]) {
    const m = meta.test_split[key];
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = names[key];
    tr.append(th);
    for (const v of [m.precision, m.recall, m.map50, m.map50_95]) {
      const td = document.createElement("td");
      td.className = "num";
      td.textContent = v.toFixed(3);
      tr.append(td);
    }
    rows.append(tr);
  }
  $("build").textContent =
    ` Built ${meta.built_at.slice(0, 10)} from release ${meta.weights_release} ` +
    `(weights sha256 ${meta.weights_sha256.slice(0, 12)}), Ultralytics ${meta.ultralytics}.`;
}

async function main() {
  $("conf").addEventListener("input", render);
  $("truth").addEventListener("change", render);
  $("file").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file || !state.session) return;
    const url = URL.createObjectURL(file);
    try {
      const img = await loadImage(url);
      document.querySelectorAll(".samples button").forEach((b) => b.setAttribute("aria-pressed", "false"));
      await show(img, [], "upload");
    } catch {
      setStatus("That file could not be read as an image. Try a JPG or PNG.", true);
    } finally {
      URL.revokeObjectURL(url);
    }
  });
  draw();

  try {
    const [samples, meta] = await Promise.all(
      ["samples.json", "meta.json"].map((f) => fetch(f).then((r) => {
        if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`);
        return r.json();
      })),
    );
    state.samples = samples;
    buildSamples();
    buildScores(meta);
    ort.env.wasm.wasmPaths = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${ORT_VERSION}/dist/`;
    state.session = await ort.InferenceSession.create("model.onnx", { executionProviders: ["wasm"] });
    setStatus("");
    await openSample(0);
    window.__demo.resolve();
  } catch (err) {
    setStatus(`The demo could not start: ${err.message}`, true);
    window.__demo.reject(err);
  }
}

// Hook for the browser test: run the model on sample i at the default threshold.
let resolve;
let reject;
const ready = new Promise((a, b) => {
  resolve = a;
  reject = b;
});
window.__demo = {
  ready,
  resolve,
  reject,
  async detectSample(i) {
    const s = state.samples.items[i];
    const img = await loadImage(state.samples.image_base + s.image);
    const res = await detect(img, DEFAULT_CONF);
    return res.boxes;
  },
  count: () => state.samples.items.length,
};

main();
