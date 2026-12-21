// Pre- and post-processing for the YOLOv8 ONNX model, written to match
// Ultralytics 8.3.55 so the browser gives the same boxes as the Python app.
// Pure functions only: the browser page and the Node tests both import this.

export const CLASSES = [
  "crazing",
  "inclusion",
  "patches",
  "pitted_surface",
  "rolled-in_scale",
  "scratches",
];
export const INPUT_SIZE = 224;
export const DEFAULT_CONF = 0.25;
export const DEFAULT_IOU = 0.7;
export const MAX_DET = 300;

// Ultralytics LetterBox: scale to fit, centre, pad the rest with grey 114.
export function letterbox(width, height, size = INPUT_SIZE) {
  const r = Math.min(size / width, size / height);
  const newW = Math.round(width * r);
  const newH = Math.round(height * r);
  const left = Math.round((size - newW) / 2 - 0.1) || 0; // || 0 turns -0 into 0
  const top = Math.round((size - newH) / 2 - 0.1) || 0;
  return { r, newW, newH, left, top, size };
}

// cv2.resize(src, (dw, dh), interpolation=INTER_LINEAR) for 8-bit pixels,
// with OpenCV's half-pixel centres and 11-bit fixed-point weights (within one
// grey level of OpenCV; see the test). The
// browser's own canvas scaling rounds differently, enough to move scores by
// a few hundredths, so the page resizes with this instead.
const COEF_BITS = 11;
const COEF_SCALE = 1 << COEF_BITS;

function linearTaps(dn, sn) {
  const scale = sn / dn;
  const idx = new Int32Array(dn);
  const w = new Int32Array(2 * dn);
  for (let d = 0; d < dn; d++) {
    let f = (d + 0.5) * scale - 0.5;
    let s = Math.floor(f);
    f -= s;
    if (s < 0) {
      f = 0;
      s = 0;
    }
    if (s >= sn - 1) {
      f = 0;
      s = sn - 1;
    }
    idx[d] = s;
    w[2 * d] = Math.round((1 - f) * COEF_SCALE);
    w[2 * d + 1] = Math.round(f * COEF_SCALE);
  }
  return { idx, w };
}

export function resizeLinear(src, sw, sh, dw, dh, channels = 4) {
  const xs = linearTaps(dw, sw);
  const ys = linearTaps(dh, sh);
  const out = new Uint8ClampedArray(dw * dh * channels);
  const rows = [new Int32Array(dw * channels), new Int32Array(dw * channels)];
  const hrow = (sy, buf) => {
    for (let dx = 0; dx < dw; dx++) {
      const s0 = xs.idx[dx];
      const s1 = Math.min(s0 + 1, sw - 1);
      for (let c = 0; c < channels; c++) {
        buf[dx * channels + c] =
          src[(sy * sw + s0) * channels + c] * xs.w[2 * dx] + src[(sy * sw + s1) * channels + c] * xs.w[2 * dx + 1];
      }
    }
  };
  for (let dy = 0; dy < dh; dy++) {
    const s0 = ys.idx[dy];
    hrow(s0, rows[0]);
    hrow(Math.min(s0 + 1, sh - 1), rows[1]);
    const b0 = ys.w[2 * dy];
    const b1 = ys.w[2 * dy + 1];
    const base = dy * dw * channels;
    for (let i = 0; i < dw * channels; i++) {
      // OpenCV's vertical pass: drop 4 bits, multiply-high by the weight, round.
      out[base + i] = ((((rows[0][i] >> 4) * b0) >> 16) + (((rows[1][i] >> 4) * b1) >> 16) + 2) >> 2;
    }
  }
  return out;
}

// Ultralytics letterbox on raw RGBA pixels: resize like OpenCV, then centre
// on a size x size canvas filled with grey 114.
export function letterboxPixels(rgba, width, height, size = INPUT_SIZE) {
  const lb = letterbox(width, height, size);
  const resized =
    lb.newW === width && lb.newH === height ? rgba : resizeLinear(rgba, width, height, lb.newW, lb.newH, 4);
  const out = new Uint8ClampedArray(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    out[4 * i] = 114;
    out[4 * i + 1] = 114;
    out[4 * i + 2] = 114;
    out[4 * i + 3] = 255;
  }
  for (let y = 0; y < lb.newH; y++) {
    const from = y * lb.newW * 4;
    out.set(resized.subarray(from, from + lb.newW * 4), ((y + lb.top) * size + lb.left) * 4);
  }
  return { pixels: out, lb };
}

// RGBA pixels (size x size) to a float32 CHW tensor in [0, 1], RGB order.
export function toTensor(rgba, size = INPUT_SIZE) {
  const n = size * size;
  const out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    out[i] = rgba[4 * i] / 255;
    out[n + i] = rgba[4 * i + 1] / 255;
    out[2 * n + i] = rgba[4 * i + 2] / 255;
  }
  return out;
}

// The model output is [1, 4 + classes, anchors]: box centre, size, then one
// score per class. Keep anchors whose best class score is above conf.
export function decode(output, numAnchors, numClasses, conf = DEFAULT_CONF) {
  const dets = [];
  for (let i = 0; i < numAnchors; i++) {
    let cls = -1;
    let score = conf;
    for (let c = 0; c < numClasses; c++) {
      const s = output[(4 + c) * numAnchors + i];
      if (s > score) {
        score = s;
        cls = c;
      }
    }
    if (cls < 0) continue;
    const cx = output[i];
    const cy = output[numAnchors + i];
    const w = output[2 * numAnchors + i];
    const h = output[3 * numAnchors + i];
    dets.push({ cls, score, x1: cx - w / 2, y1: cy - h / 2, x2: cx + w / 2, y2: cy + h / 2 });
  }
  return dets;
}

export function iou(a, b) {
  const ix = Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1));
  const iy = Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
  const inter = ix * iy;
  const union = (a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - inter;
  return union > 0 ? inter / union : 0;
}

// Per-class non-maximum suppression, the same rule as Ultralytics: a box is
// dropped when it overlaps a higher-scoring box of its class by more than iouThr.
export function nms(dets, iouThr = DEFAULT_IOU, maxDet = MAX_DET) {
  const sorted = [...dets].sort((a, b) => b.score - a.score);
  const keep = [];
  for (const d of sorted) {
    if (keep.length >= maxDet) break;
    if (keep.every((k) => k.cls !== d.cls || iou(k, d) <= iouThr)) keep.push(d);
  }
  return keep;
}

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// Undo the letterbox: model-input pixels back to original image pixels.
export function toImageBoxes(dets, lb, width, height) {
  return dets.map((d) => ({
    ...d,
    x1: clamp((d.x1 - lb.left) / lb.r, 0, width),
    y1: clamp((d.y1 - lb.top) / lb.r, 0, height),
    x2: clamp((d.x2 - lb.left) / lb.r, 0, width),
    y2: clamp((d.y2 - lb.top) / lb.r, 0, height),
  }));
}

// YOLO label line "cls cx cy w h" (normalised) to a pixel box.
export function parseLabel(line, width, height) {
  const [cls, cx, cy, w, h] = line.trim().split(/\s+/).map(Number);
  return {
    cls,
    x1: (cx - w / 2) * width,
    y1: (cy - h / 2) * height,
    x2: (cx + w / 2) * width,
    y2: (cy + h / 2) * height,
  };
}

// Greedy one-to-one matching of two box lists of the same image, by class and
// IoU, highest score first. Used to compare the browser against Python.
export function matchBoxes(got, want, minIou) {
  const used = new Set();
  const pairs = [];
  const unmatchedGot = [];
  for (const g of [...got].sort((a, b) => b.score - a.score)) {
    let best = -1;
    let bestIou = minIou;
    want.forEach((w, j) => {
      if (used.has(j) || w.cls !== g.cls) return;
      const v = iou(g, w);
      if (v >= bestIou) {
        bestIou = v;
        best = j;
      }
    });
    if (best < 0) {
      unmatchedGot.push(g);
    } else {
      used.add(best);
      pairs.push({ got: g, want: want[best], iou: bestIou });
    }
  }
  const unmatchedWant = want.filter((_, j) => !used.has(j));
  return { pairs, unmatchedGot, unmatchedWant };
}
