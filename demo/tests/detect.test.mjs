import assert from "node:assert/strict";
import { test } from "node:test";

import {
  decode,
  iou,
  letterbox,
  letterboxPixels,
  matchBoxes,
  nms,
  parseLabel,
  resizeLinear,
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

// Expected values from cv2.resize(..., INTER_LINEAR), OpenCV 4.10.0.84 (the
// version in backend/requirements.txt), on a seeded random 7 x 5 image.
const CV_SRC = [
  [95, 130, 194, 217, 207, 235, 15],
  [163, 33, 215, 217, 130, 248, 189],
  [16, 69, 184, 232, 205, 78, 169],
  [61, 125, 10, 29, 240, 66, 19],
  [182, 39, 59, 4, 59, 81, 222],
];
const CV_9X6 = [
  [95, 118, 158, 199, 217, 209, 222, 161, 15],
  [146, 87, 125, 211, 217, 164, 202, 211, 146],
  [77, 62, 117, 203, 226, 185, 160, 158, 177],
  [35, 73, 101, 119, 147, 203, 138, 84, 106],
  [91, 99, 67, 22, 23, 156, 125, 70, 70],
  [182, 86, 48, 47, 4, 47, 71, 128, 222],
];
const CV_16X11 = [
  [95, 100, 116, 132, 160, 188, 202, 212, 215, 210, 209, 222, 234, 145, 49, 15],
  [107, 108, 110, 115, 152, 190, 204, 213, 212, 201, 197, 216, 236, 160, 76, 47],
  [138, 127, 97, 73, 133, 194, 210, 215, 204, 178, 166, 203, 240, 195, 144, 125],
  [149, 132, 82, 42, 119, 195, 214, 217, 200, 165, 146, 187, 229, 214, 194, 187],
  [83, 78, 65, 57, 121, 184, 207, 219, 213, 189, 169, 163, 156, 164, 174, 178],
  [16, 24, 47, 73, 123, 173, 201, 222, 226, 214, 193, 138, 82, 115, 155, 169],
  [36, 45, 71, 95, 99, 104, 117, 132, 157, 193, 207, 142, 77, 84, 96, 101],
  [57, 67, 94, 117, 76, 34, 33, 43, 89, 172, 221, 146, 72, 53, 38, 33],
  [105, 103, 98, 91, 63, 34, 25, 22, 54, 121, 164, 119, 74, 80, 89, 93],
  [160, 143, 97, 54, 52, 50, 36, 18, 27, 63, 90, 85, 78, 122, 168, 185],
  [182, 160, 97, 40, 48, 57, 40, 16, 16, 40, 61, 71, 80, 138, 200, 222],
];

// Not bit-exact: 225 of these 230 pixels match OpenCV and the other 5 are one
// grey level off (right-hand columns of the edge rows). The browser's own
// canvas scaling is several levels off, which moved scores by up to 0.02.
test("resizeLinear is within one grey level of OpenCV INTER_LINEAR", () => {
  const src = Uint8ClampedArray.from(CV_SRC.flat());
  let exact = 0;
  let total = 0;
  for (const want of [CV_9X6, CV_16X11]) {
    const got = resizeLinear(src, 7, 5, want[0].length, want.length, 1);
    want.flat().forEach((v, i) => {
      assert.ok(Math.abs(got[i] - v) <= 1, `pixel ${i}: ${got[i]} vs OpenCV ${v}`);
      exact += got[i] === v ? 1 : 0;
      total += 1;
    });
  }
  assert.ok(exact / total >= 0.97, `only ${exact} of ${total} pixels match exactly`);
});

test("letterboxPixels pads with grey 114 around the resized image", () => {
  const rgba = new Uint8ClampedArray(4 * 2 * 1).fill(200); // 2 x 1 white-ish image
  const { pixels, lb } = letterboxPixels(rgba, 2, 1, 4); // -> 4 x 2, rows 1-2 of 4
  assert.equal(lb.top, 1);
  assert.equal(pixels[0], 114); // top-left is padding
  assert.equal(pixels[(1 * 4 + 0) * 4], 200); // first image row
  assert.equal(pixels[(3 * 4 + 3) * 4], 114); // bottom-right is padding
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
