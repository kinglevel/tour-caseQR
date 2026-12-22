// CaseQR world coordinates, in millimetres. X right, Y rear, Z up.
import * as T from "../../node_modules/three/build/three.module.js";

const v = (...values) => new T.Vector3(...values);
function mesh(group, geometry, material, position) {
  const obj = new T.Mesh(geometry, material);
  obj.position.copy(position);
  group.add(obj);
  return obj;
}
function rod(group, start, end, radius, material, segments = 12) {
  const delta = end.clone().sub(start);
  const length = delta.length();
  if (length === 0) return;
  const obj = mesh(
    group,
    new T.CylinderGeometry(radius, radius, length, segments),
    material,
    start.clone().lerp(end, 0.5),
  );
  obj.quaternion.setFromUnitVectors(v(0, 1, 0), delta.normalize());
  return obj;
}

export function bodyGeometry({
  axes: [w, d, h],
  bottom: b,
  shape,
  direction,
  top,
}) {
  if (shape === "custom") return null;
  if (shape === "cylinder") {
    const axis = "xyz".indexOf(direction);
    const radius = (axis === 0 ? d : w) / 2;
    const g = new T.CylinderGeometry(radius, radius, [w, d, h - b][axis], 80);
    if (axis === 0) g.rotateZ(Math.PI / 2);
    if (axis === 2) g.rotateX(Math.PI / 2);
    return g.translate(w / 2, d / 2, (h + b) / 2);
  }
  const base = [
    [0, 0],
    [w, 0],
    [w, d],
    [0, d],
  ];
  const roof = base.map(([x, y]) => {
    if (shape === "trapezoid") {
      if (direction === "x") x = (w - top) / 2 + (x * top) / w;
      else y = (d - top) / 2 + (y * top) / d;
    }
    const high = {
      left: x === 0,
      right: x === w,
      front: y === 0,
      rear: y === d,
    };
    return [x, y, shape === "wedge" && !high[direction] ? b : h];
  });
  const corners = [...base.map(([x, y]) => [x, y, b]), ...roof];
  const triangles = [];
  for (const [a, b, c, d] of [
    [0, 3, 2, 1],
    [4, 5, 6, 7],
    [0, 1, 5, 4],
    [1, 2, 6, 5],
    [2, 3, 7, 6],
    [3, 0, 4, 7],
  ]) {
    for (const indices of [
      [a, b, c],
      [a, c, d],
    ]) {
      const pts = indices.map((i) => corners[i]);
      if (new Set(pts.map(String)).size === 3) triangles.push(...pts.flat());
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(triangles, 3));
  g.computeVertexNormals();
  return g;
}

function wheel(group, spec, mats) {
  const {
    diameter,
    width,
    swivel,
    mount: [x, y, z],
    brake,
  } = spec;
  const tire = diameter * 0.5,
    half = width * 0.5;
  const base = new T.Group();
  base.name = "wheel";
  base.userData = { ...spec };
  group.add(base);
  base.position.set(x, y, 0);
  base.rotation.z = swivel ? 0.34 : 0;
  const axle = (span, radius, material) =>
    rod(base, v(-span, 0, tire), v(span, 0, tire), radius, material, 40);
  axle(half, tire, mats.rubber);
  axle(half * 1.04, tire * 0.65, mats.hub);
  axle(half * 1.08, tire * 0.33, mats.dark);
  axle(half * 1.34, tire * 0.16, mats.metal);
  const fit = Math.min(z * 0.08, tire * 0.2);
  mesh(
    base,
    new T.BoxGeometry(width * 1.8, tire * 1.5, fit),
    mats.metal,
    v(0, 0, z - fit / 2),
  );
  for (const sign of [-1, 1]) {
    const x = sign * half * 1.18;
    mesh(
      base,
      new T.BoxGeometry(half * 0.24, tire * 0.55, Math.abs(z - tire)),
      mats.metal,
      v(x, 0, (z + tire) / 2),
    );
  }
  if (brake)
    mesh(
      base,
      new T.BoxGeometry(width * 0.92, tire * 0.68, fit),
      mats.brake,
      v(0, -tire * 0.99, tire * 1.7),
    );
}

// Local face axes are horizontal, vertical and outward. Details are visual
// cues only: the wire format does not specify panel depths or handle sizes.
function fittings(group, m, mats, r) {
  const [w, d, h] = m.axes,
    b = m.bottom,
    H = h - b;
  const { metal, dark, rubber, hub } = mats;
  const box = (parent, material, x, y, z, X, Y, Z) =>
    mesh(parent, new T.BoxGeometry(X, Y, Z), material, v(x, y, z));
  const frame = (parent, W, H, t, z, material) => {
    for (const sign of [-1, 1]) {
      box(parent, material, 0, (sign * H) / 2, z, W + t, t, t);
      box(parent, material, (sign * W) / 2, 0, z, t, H, t);
    }
  };
  const kind = m.objectType;
  const platform = ["pallet", "cart", "dolly", "wheelboard", "lid"].includes(
    kind,
  );
  const deck = kind === "cart" ? Math.min(H * 0.16, r * 4) : H;
  if (platform) {
    const base = new T.Group();
    base.name = kind;
    group.add(base);
    if (kind === "pallet") {
      for (let i = 0; i < 7; i++)
        box(
          base,
          hub,
          (w * (i + 0.5)) / 7,
          d / 2,
          h - H * 0.12,
          w / 8,
          d,
          H * 0.24,
        );
      for (const x of [0.09, 0.5, 0.91]) {
        box(base, dark, x * w, d / 2, b + 0.46 * H, w * 0.16, d, H * 0.62);
        box(base, hub, x * w, d / 2, b + 0.08 * H, w * 0.18, d, 0.16 * H);
      }
    } else {
      box(base, dark, w / 2, d / 2, b + deck / 2, w, d, deck);
      const rim = new T.Group();
      base.add(rim);
      rim.position.set(w / 2, d / 2, b + deck);
      frame(rim, w, d, r, 0, metal);
      if (kind === "cart") {
        for (const x of [0.08 * w, 0.92 * w])
          rod(base, v(x, d - r, b + deck), v(x, d - r, h - r), r, metal);
        rod(
          base,
          v(0.08 * w, d - r, h - r),
          v(0.92 * w, d - r, h - r),
          r,
          rubber,
        );
      }
      if (kind === "lid")
        box(
          base,
          metal,
          w / 2,
          0,
          b + H / 2,
          w * 0.25,
          r,
          Math.min(3 * r, H * 0.5),
        );
      if (kind === "dolly")
        for (const x of [0.14 * w, 0.86 * w])
          box(rim, rubber, x - w / 2, 0, r, w * 0.16, d * 0.9, r);
      if (kind === "wheelboard")
        for (const x of [-0.38 * w, 0.38 * w])
          for (const y of [-0.38 * d, 0.38 * d])
            box(rim, hub, x, y, r, w * 0.16, d * 0.16, r);
    }
  }
  if (kind === "trunk") {
    const cups = new T.Group();
    cups.name = "trunk";
    group.add(cups);
    for (const x of [0.15 * w, 0.85 * w])
      for (const y of [0.15 * d, 0.85 * d]) {
        rod(cups, v(x, y, h), v(x, y, h + 0.5 * r), 2.6 * r, metal, 24);
        rod(
          cups,
          v(x, y, h + 0.5 * r),
          v(x, y, h + 0.6 * r),
          2 * r,
          rubber,
          24,
        );
      }
  }
  if (kind === "softbag") {
    for (const x of [0.24 * w, 0.76 * w]) {
      box(group, rubber, x, d / 2, h, w * 0.075, d, r);
      for (const y of [0, d])
        box(group, rubber, x, y, b + H / 2, w * 0.075, r, H);
    }
    box(group, hub, w / 2, 0, b + H * 0.81, w, r, r * 0.5);
  }
  const construction = m.construction;
  if (!platform && kind !== "softbag") {
    const split =
      { clamshell: 0.5, lift_off: 0.12, trunk: 0.83 }[construction] ??
      (kind === "trunk" ? 0.83 : null);
    if (split && !m.openings.some(([f]) => f === 5)) {
      const trim = new T.Group();
      group.add(trim);
      trim.position.set(w / 2, d / 2, b + H * split);
      frame(trim, w, d, 1.5 * r, 0, metal);
    }
    if (["trunk", "roadcase", "rack", "drawer"].includes(kind)) {
      for (const x of [0, w]) {
        box(group, metal, x, d / 2, b + H * 0.53, r * 2, d * 0.34, H * 0.2);
        box(group, rubber, x, d / 2, b + H * 0.53, r * 2.2, d * 0.29, H * 0.15);
        box(group, hub, x, d / 2, b + H * 0.53, r * 2.6, d * 0.23, r * 1.6);
      }
    }
  }
  const faces = [
    [w, H, [w / 2, 0, b + H / 2], [1, 0, 0], [0, 0, 1]],
    [w, H, [w / 2, d, b + H / 2], [-1, 0, 0], [0, 0, 1]],
    [d, H, [0, d / 2, b + H / 2], [0, -1, 0], [0, 0, 1]],
    [d, H, [w, d / 2, b + H / 2], [0, 1, 0], [0, 0, 1]],
    [w, d, [w / 2, d / 2, h], [1, 0, 0], [0, 1, 0]],
    [w, d, [w / 2, d / 2, b], [1, 0, 0], [0, -1, 0]],
  ];
  faces.forEach(([W, L, pos, u, t], index) => {
    if (kind === "cart" || kind === "pallet") return;
    const entries = m.openings.filter(([face]) => face === index + 1);
    const style = ["rack", "drawer"].includes(kind) ? kind : construction;
    const front = index === 0 && !platform;
    if (!entries.length && !front) return;
    const panel = new T.Group();
    panel.position.set(...pos);
    panel.quaternion.setFromRotationMatrix(
      new T.Matrix4().makeBasis(v(...u), v(...t), v(...u).cross(v(...t))),
    );
    group.add(panel);
    if (front && style === "rack") {
      panel.name = "rack";
      for (const sign of [-1, 1]) {
        box(panel, metal, sign * W * 0.39, 0, r, W * 0.047, L * 0.8, r);
        for (let i = -5; i <= 5; i++)
          box(
            panel,
            rubber,
            sign * W * 0.39,
            i * L * 0.068,
            1.6 * r,
            W * 0.019,
            L * 0.027,
            r * 0.25,
          );
        for (let i = 0; i < 6; i++)
          box(
            panel,
            rubber,
            sign * W * 0.255,
            (i - 2.5) * L * 0.055,
            r,
            W * 0.14,
            r,
            r,
          );
      }
    }
    if (
      front &&
      style === "drawer" &&
      !entries.some(([, mode]) => mode === 5)
    ) {
      panel.name = "drawer";
      for (let i = -1; i <= 1; i++) {
        box(panel, hub, 0, i * L * 0.27, r, W * 0.82, L * 0.25, r);
        box(panel, dark, 0, i * L * 0.27, r * 1.6, W * 0.8, L * 0.23, r * 0.4);
        box(
          panel,
          metal,
          -W * 0.28,
          i * L * 0.27,
          2 * r,
          W * 0.14,
          L * 0.04,
          r,
        );
      }
    }
    entries.forEach(([, mode], i) => {
      const part = new T.Group();
      panel.add(part);
      part.name = "opening-" + (index + 1) + "-" + mode;
      const span = (0.84 * L) / entries.length;
      part.position.y = (i - (entries.length - 1) / 2) * span;
      const a = 0.43 * W,
        c = 0.46 * span,
        f = Math.min(r, c / 6);
      frame(part, 2 * a, 2 * c, f, 1.3 * f, mode === 3 ? hub : metal);
      if (mode === 2 || mode === 6)
        for (const sign of [-1, 1])
          box(part, hub, sign * a * 0.62, c, 2 * f, a * 0.28, 3 * f, 2 * f);
      if (mode === 4 || mode === 6)
        box(part, metal, mode === 4 ? a * 0.38 : 0, 0, 1.5 * f, f, 2 * c, f);
      if (mode === 5 || mode === 4)
        box(
          part,
          metal,
          -a * 0.65,
          0,
          2 * f,
          mode === 5 ? a * 0.35 : 2 * f,
          mode === 5 ? 2 * f : c * 0.6,
          f,
        );
      if (mode === 1 || mode === 3)
        for (const sign of [-1, 1])
          box(part, hub, sign * a, 0, 2 * f, 4 * f, 6 * f, 2 * f);
    });
  });
  return deck;
}

export function buildModel(m) {
  const [w, d, h] = m.axes,
    b = m.bottom;
  const group = new T.Group();
  const phong = (color, shine = 15) =>
    new T.MeshPhongMaterial({ color, shininess: shine, side: T.DoubleSide });
  const mats = {
    dark: phong(0x282e36),
    metal: phong(0xb7bec7, 65),
    rubber: phong(0x15191e),
    hub: phong(0x8795a5),
    brake: phong(0xffbf14),
  };
  const solid = bodyGeometry(m);
  const envelope = new T.BoxGeometry(w, d, h).translate(w / 2, d / 2, h / 2);
  const guide = new T.LineSegments(
    new T.EdgesGeometry(envelope),
    new T.LineBasicMaterial({
      color: 0xffd24b,
      transparent: true,
      opacity: 0.85,
      depthTest: false,
    }),
  );
  envelope.dispose();
  guide.visible = !solid;
  guide.renderOrder = 5;
  group.add(guide);
  let sticker;
  const radius = Math.min(w, d, h - b) * 0.018;
  if (solid) {
    const cuboid = m.shape === "cuboid";
    const platform =
      cuboid &&
      ["cart", "pallet", "dolly", "wheelboard", "lid"].includes(m.objectType);
    const deck = cuboid ? fittings(group, m, mats, radius) : h - b;
    if (platform) solid.dispose();
    else {
      const body = mesh(group, solid, mats.dark, v());
      body.name = "body";
    }
    if (m.shape === "cylinder") {
      const i = "xyz".indexOf(m.direction);
      const r = (i === 0 ? d : w) / 2;
      for (const sign of [-1, 1]) {
        const center = v(w / 2, d / 2, (h + b) / 2);
        center.setComponent(i, sign < 0 ? [0, 0, b][i] : [w, d, h][i]);
        const ring = mesh(
          group,
          new T.TorusGeometry(r, radius, 8, 80),
          mats.metal,
          center,
        );
        ring.quaternion.setFromUnitVectors(v(0, 0, 1), v().setComponent(i, 1));
      }
    } else if (!platform && m.objectType !== "softbag") {
      const edges = new T.EdgesGeometry(solid);
      const p = edges.getAttribute("position");
      const nodes = new Map();
      for (let i = 0; i < p.count; i += 2) {
        const a = v().fromBufferAttribute(p, i),
          c = v().fromBufferAttribute(p, i + 1);
        rod(group, a, c, radius, mats.metal);
        for (const pt of [a, c]) nodes.set(pt.toArray().join(), pt);
      }
      if (m.shape === "cuboid") {
        // Illustrative corner shoes and trim along the inside of the panel edges.
        for (const [length, side, angle] of [
          [w, v(0, 0, b), 0],
          [d, v(w, 0, b), Math.PI / 2],
          [w, v(w, d, b), Math.PI],
          [d, v(0, d, b), -Math.PI / 2],
        ]) {
          const panel = new T.Group();
          group.add(panel);
          panel.rotation.z = angle;
          panel.position.copy(side);
          for (const x of [0, length]) {
            const dir = x === 0 ? 1 : -1;
            for (const z of [0, h - b]) {
              const vertical = z === 0 ? 1 : -1;
              mesh(
                panel,
                new T.BoxGeometry(radius * 4.5, radius * 0.65, radius * 4.5),
                mats.metal,
                v(
                  x + dir * radius * 1.6,
                  -radius * 0.55,
                  z + vertical * radius * 1.6,
                ),
              );
              for (const [dx, dz] of [
                [3, 3],
                [1.5, 6],
                [6, 1.5],
              ]) {
                mesh(
                  panel,
                  new T.SphereGeometry(radius * 0.35, 8, 6),
                  mats.hub,
                  v(
                    x + dx * dir * radius,
                    -radius * 0.89,
                    z + dz * vertical * radius,
                  ),
                );
              }
              mesh(
                panel,
                new T.BoxGeometry(radius * 2, radius * 0.7, radius * 9),
                mats.metal,
                v(
                  x + dir * radius * 0.65,
                  -radius * 0.45,
                  z + vertical * radius * 4.2,
                ),
              );
              mesh(
                panel,
                new T.BoxGeometry(radius * 9, radius * 0.7, radius * 2),
                mats.metal,
                v(
                  x + dir * radius * 4.2,
                  -radius * 0.45,
                  z + vertical * radius * 0.65,
                ),
              );
            }
          }
        }
      }
      edges.dispose();
      for (const pt of nodes.values())
        mesh(group, new T.SphereGeometry(radius * 1.8, 14, 10), mats.metal, pt);
    }
    if (
      cuboid &&
      !platform &&
      m.objectType !== "softbag" &&
      m.openings.some(([face]) => face === 5)
    ) {
      const z =
        b +
        (h - b) * ({ clamshell: 0.5, lift_off: 0.12 }[m.construction] ?? 0.83);
      const path = [v(0, 0, z), v(w, 0, z), v(w, d, z), v(0, d, z)];
      path.forEach((point, i) =>
        rod(group, point, path[(i + 1) % 4], radius * 0.79, mats.metal),
      );
      for (const fraction of [0.16, 0.84]) {
        const x = w * fraction;
        mesh(
          group,
          new T.BoxGeometry(radius * 6, radius, radius * 6),
          mats.metal,
          v(x, -radius * 0.55, z),
        );
        mesh(
          group,
          new T.BoxGeometry(radius * 4.4, radius, radius * 4.4),
          mats.rubber,
          v(x, -radius * 0.7, z),
        );
        mesh(
          group,
          new T.BoxGeometry(radius * 2, radius, radius * 3),
          mats.metal,
          v(x, -radius * 0.95, z),
        );
      }
    }
    // A flat front placement is illustrative. Never shrink a too-large label.
    const lw = m.labelWidth,
      lh = (lw * 157) / 113;
    const width = m.shape === "trapezoid" && m.direction === "x" ? m.top : w;
    const hasFront =
      m.shape === "cuboid" ||
      (m.shape === "trapezoid" && m.direction === "x") ||
      (m.shape === "cylinder" && m.direction === "y") ||
      (m.shape === "wedge" && m.direction === "front");
    const fit =
      m.shape === "cylinder"
        ? Math.hypot(lw, lh) < w
        : lw < width - 2 * radius && lh < deck - 2 * radius;
    if (hasFront && fit && m.objectType !== "pallet") {
      sticker = mesh(
        group,
        new T.PlaneGeometry(lw, lh),
        new T.MeshBasicMaterial(),
        v(w / 2, -radius * (cuboid ? 3.2 : 0.1), b + deck / 2),
      );
      sticker.rotation.x = Math.PI / 2;
      sticker.visible = false;
    }
  }
  for (const spec of m.wheels) wheel(group, spec, mats);
  return { group, guide, sticker };
}
