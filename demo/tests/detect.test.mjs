import assert from "node:assert/strict";
import { test } from "node:test";

import {
  decode,
  iou,
  letterbox,
  matchBoxes,
  nms,
  parseLabel,
  toImageBoxes,
  toTensor,
} from "../detect.js";

test("letterbox of a square 200 px image fills 224 with no padding", () => {
  const lb = letterbox(200, 200);
  assert.equal(lb.newW, 224);
  assert.equal(lb.newH, 224);
  assert.equal(lb.left, 0);
  assert.equal(lb.top, 0);
});

test("letterbox of a wide image pads top and bottom like Ultralytics", () => {
  // 400 x 200 -> scale 0.56 -> 224 x 112, 56 px of padding above and below
  const lb = letterbox(400, 200);
  assert.equal(lb.newW, 224);
  assert.equal(lb.newH, 112);
  assert.equal(lb.left, 0);
  assert.equal(lb.top, 56);
});

test("toTensor writes channels first and scales to [0, 1]", () => {
  const t = toTensor(new Uint8ClampedArray([255, 0, 51, 255]), 1);
  const want = [1, 0, 0.2];
  Array.from(t).forEach((v, i) => assert.ok(Math.abs(v - want[i]) < 1e-6));
  const two = toTensor(new Uint8ClampedArray(16).fill(255), 2);
  assert.equal(two.length, 12);
});

function fakeOutput(anchors, numClasses) {
  // rows: cx, cy, w, h, then one row per class
  const out = new Float32Array((4 + numClasses) * anchors.length);
  anchors.forEach((a, i) => {
    out[i] = a.cx;
    out[anchors.length + i] = a.cy;
    out[2 * anchors.length + i] = a.w;
    out[3 * anchors.length + i] = a.h;
    a.scores.forEach((s, c) => {
      out[(4 + c) * anchors.length + i] = s;
    });
  });
  return out;
}

test("decode keeps the best class above the threshold and drops the rest", () => {
  const out = fakeOutput(
    [
      { cx: 50, cy: 50, w: 20, h: 10, scores: [0.1, 0.9] },
      { cx: 10, cy: 10, w: 4, h: 4, scores: [0.2, 0.24] },
    ],
    2,
  );
  const dets = decode(out, 2, 2, 0.25);
  assert.equal(dets.length, 1);
  assert.equal(dets[0].cls, 1);
  assert.ok(Math.abs(dets[0].score - 0.9) < 1e-6);
  assert.deepEqual([dets[0].x1, dets[0].y1, dets[0].x2, dets[0].y2], [40, 45, 60, 55]);
});

test("nms removes an overlapping box of the same class only", () => {
  const a = { cls: 0, score: 0.9, x1: 0, y1: 0, x2: 10, y2: 10 };
  const b = { cls: 0, score: 0.8, x1: 1, y1: 0, x2: 11, y2: 10 }; // IoU 0.82 with a
  const c = { cls: 1, score: 0.7, x1: 1, y1: 0, x2: 11, y2: 10 }; // other class, kept
  const d = { cls: 0, score: 0.6, x1: 50, y1: 50, x2: 60, y2: 60 }; // far away, kept
  const kept = nms([b, d, a, c], 0.7);
  assert.deepEqual(kept, [a, c, d]);
});

test("iou of identical, disjoint and half-overlapping boxes", () => {
  const a = { x1: 0, y1: 0, x2: 10, y2: 10 };
  assert.equal(iou(a, a), 1);
  assert.equal(iou(a, { x1: 20, y1: 20, x2: 30, y2: 30 }), 0);
  assert.ok(Math.abs(iou(a, { x1: 5, y1: 0, x2: 15, y2: 10 }) - 1 / 3) < 1e-9);
});

test("toImageBoxes undoes the letterbox and clips to the image", () => {
  const lb = letterbox(400, 200);
  const [box] = toImageBoxes([{ cls: 0, score: 1, x1: -5, y1: 56, x2: 112, y2: 168 }], lb, 400, 200);
  const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);
  near(box.x1, 0);
  near(box.y1, 0);
  near(box.x2, 200);
  near(box.y2, 200);
});

test("parseLabel reads a normalised YOLO line", () => {
  assert.deepEqual(parseLabel("2 0.5 0.25 0.2 0.1", 200, 200), {
    cls: 2,
    x1: 80,
    y1: 40,
    x2: 120,
    y2: 60,
  });
});

test("matchBoxes pairs by class and IoU and reports leftovers", () => {
  const want = [
    { cls: 0, score: 0.9, x1: 0, y1: 0, x2: 10, y2: 10 },
    { cls: 1, score: 0.5, x1: 0, y1: 0, x2: 10, y2: 10 },
  ];
  const got = [
    { cls: 0, score: 0.88, x1: 0, y1: 0, x2: 10, y2: 11 },
    { cls: 2, score: 0.3, x1: 0, y1: 0, x2: 10, y2: 10 },
  ];
  const m = matchBoxes(got, want, 0.85);
  assert.equal(m.pairs.length, 1);
  assert.equal(m.unmatchedGot.length, 1);
  assert.equal(m.unmatchedWant.length, 1);
  assert.equal(m.unmatchedWant[0].cls, 1);
});
