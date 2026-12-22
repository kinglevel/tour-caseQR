import assert from "node:assert/strict";
import { buildModel, bodyGeometry } from "./public/model.js";
const base = {
  axes: [600, 400, 500],
  bottom: 125,
  wheels: [],
  openings: [],
  labelWidth: 100,
};
for (const [shape, dirs] of Object.entries({
  cuboid: [null],
  wedge: ["front", "rear", "left", "right"],
  trapezoid: ["x", "y"],
  cylinder: ["x", "y", "z"],
})) {
  for (const direction of dirs) {
    const axes = shape === "cylinder" ? [400, 400, 525] : base.axes;
    const geometry = bodyGeometry({
      ...base,
      axes,
      shape,
      direction,
      top: 200,
    });
    geometry.computeBoundingBox();
    assert.deepEqual(geometry.boundingBox.min.toArray(), [0, 0, 125]);
    assert.deepEqual(geometry.boundingBox.max.toArray(), axes);
    const p = geometry.getAttribute("position");
    const roof = [];
    for (let i = 0; i < p.count; i++)
      if (p.getZ(i) === axes[2]) roof.push([p.getX(i), p.getY(i)]);
    if (shape === "wedge") {
      const [axis, value] = {
        front: [1, 0],
        rear: [1, 400],
        left: [0, 0],
        right: [0, 600],
      }[direction];
      assert(roof.every((pt) => pt[axis] === value));
    }
    if (shape === "trapezoid") {
      const values = roof.map((pt) => pt[direction === "x" ? 0 : 1]);
      assert.equal(Math.max(...values) - Math.min(...values), 200);
    }
  }
}
const custom = buildModel({ ...base, shape: "custom" });
assert(
  custom.guide.visible &&
    !custom.group.getObjectByName("body") &&
    !custom.sticker,
);
const wheel = {
  mount: [50, 40, 125],
  diameter: 100,
  width: 32,
  swivel: true,
  brake: true,
};
const { group, sticker } = buildModel({
  ...base,
  shape: "cuboid",
  wheels: [wheel],
});
assert.deepEqual(
  group.getObjectByName("wheel").position.toArray(),
  [50, 40, 0],
);
assert.equal(sticker.geometry.parameters.width, 100);
assert.equal(sticker.geometry.parameters.height, (100 * 161) / 113);
assert(!buildModel({ ...base, shape: "cuboid", labelWidth: 1000 }).sticker);
console.log(
  "3D checks passed for all primitives, axes, wheel placement and label scale.",
);
for (const objectType of [
  "rack",
  "drawer",
  "pallet",
  "cart",
  "trunk",
  "wheelboard",
  "dolly",
  "lid",
]) {
  const scene = buildModel({ ...base, objectType, shape: "cuboid" });
  assert(scene.group.getObjectByName(objectType), objectType);
}
const openings = Array.from({ length: 8 }, (_, i) => [(i % 6) + 1, i]);
const detail = buildModel({
  ...base,
  shape: "cuboid",
  objectType: "roadcase",
  openings,
});
for (const [face, mode] of openings)
  assert(detail.group.getObjectByName("opening-" + face + "-" + mode));
