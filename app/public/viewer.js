import * as T from "../../node_modules/three/build/three.module.js";
import { buildModel } from "./model.js";

const tool = (id, title, icon) =>
  '<button data-tool="' +
  id +
  '" title="' +
  title +
  '" aria-label="' +
  title +
  '"><i data-lucide="' +
  icon +
  '"></i></button>';
const states = new Map();

export function mountViewer(host, tag) {
  let renderer;
  try {
    renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  } catch {
    host.innerHTML =
      '<div class="placeholder">3D preview requires WebGL 2. Try enabling hardware acceleration.</div>';
    return () => {};
  }
  const m = tag.model;
  const [w, d, h] = m.axes;
  const diag = Math.hypot(w, d, h);
  const center = new T.Vector3(w / 2, d / 2, h / 2);
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1 * diag, 8 * diag);
  camera.up.set(0, 0, 1);
  const { group, guide, sticker } = buildModel(m);
  scene.add(group);
  scene.add(new T.HemisphereLight(0xe5edff, 0xa8a6ac, 1.1));
  for (const [x, y, z, power] of [
    [-0.35, -1, 1.4, 3.8],
    [0.2, 1, 1, 1.65],
    [1, -0.5, 0.4, 0.18],
  ]) {
    const light = new T.DirectionalLight(0xffffff, power);
    light.position.set(x, y, z);
    scene.add(light);
  }
  const shadowCanvas = document.createElement("canvas");
  shadowCanvas.width = shadowCanvas.height = 128;
  const ctx = shadowCanvas.getContext("2d");
  const grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, "rgba(0,0,0,0.65)");
  grad.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  const shadow = new T.Mesh(
    new T.PlaneGeometry(w * 1.85, d * 1.9),
    new T.MeshBasicMaterial({
      map: new T.CanvasTexture(shadowCanvas),
      transparent: true,
      depthWrite: false,
    }),
  );
  shadow.position.set(w / 2, d / 2, -diag * 0.01);
  scene.add(shadow);
  const canvas = renderer.domElement;
  canvas.tabIndex = 0;
  canvas.setAttribute(
    "aria-label",
    "3D case. Drag or use arrow keys to rotate. Plus and minus zoom. Home resets.",
  );
  canvas.dataset.type = m.objectType;
  const dimensions =
    [m.objectType, m.construction, m.shape]
      .filter(
        (value, i, all) => value !== "unspecified" && all.indexOf(value) === i,
      )
      .map((value) => value[0].toUpperCase() + value.slice(1))
      .join(" · ")
      .replaceAll("_", " ") +
    "\n" +
    m.exactMM.join(" × ") +
    " mm";
  const note =
    m.shape === "custom"
      ? "Envelope only"
      : sticker
        ? "Example label position"
        : "No flat front fit";
  host.innerHTML =
    '<div class="model-meta"></div><div class="model-controls">' +
    tool("out", "Zoom out", "minus") +
    tool("in", "Zoom in", "plus") +
    (m.shape === "custom" ? "" : tool("bounds", "Toggle envelope", "box")) +
    tool("reset", "Reset view", "rotate-ccw") +
    '</div><div class="model-tip">Drag to rotate</div><div class="model-note"></div>';
  host.querySelector(".model-meta").textContent = dimensions;
  host.querySelector(".model-note").textContent = note;
  host.prepend(canvas);
  lucide.createIcons();
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  const defaults = { yaw: 0.58, pitch: 0.39, zoom: 1, bounds: false };
  const key = tag.input.uuid;
  const state = states.get(key) || { ...defaults };
  states.delete(key);
  states.set(key, state);
  if (states.size > 24) states.delete(states.keys().next().value);
  let disposed = false;
  function draw() {
    if (disposed || !host.clientWidth || !host.clientHeight) return;
    const aspect = host.clientWidth / host.clientHeight;
    const span = (diag * 0.59) / Math.min(1, aspect) / state.zoom;
    Object.assign(camera, {
      left: -span * aspect,
      right: span * aspect,
      top: span,
      bottom: -span,
    });
    camera.updateProjectionMatrix();
    const c = Math.cos(state.pitch);
    camera.position
      .set(
        c * Math.sin(state.yaw),
        -c * Math.cos(state.yaw),
        Math.sin(state.pitch),
      )
      .multiplyScalar(3 * diag)
      .add(center);
    camera.lookAt(center);
    shadow.visible = state.pitch >= 0 && m.shape !== "custom";
    guide.visible = state.bounds || m.shape === "custom";
    host
      .querySelector("[data-tool=bounds]")
      ?.setAttribute("aria-pressed", String(state.bounds));
    renderer.render(scene, camera);
    canvas.dataset.pose = [state.yaw, state.pitch, state.zoom].join(",");
  }
  function resize() {
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    draw();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();
  if (sticker) {
    const image = new Image();
    image.onload = () => {
      if (disposed) return;
      const surface = document.createElement("canvas");
      surface.width = 904;
      surface.height = 1200;
      surface
        .getContext("2d")
        .drawImage(image, 0, 0, surface.width, surface.height);
      const map = new T.CanvasTexture(surface);
      map.colorSpace = T.SRGBColorSpace;
      map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      sticker.material.map = map;
      sticker.material.needsUpdate = true;
      sticker.visible = true;
      draw();
      canvas.dataset.label = "loaded";
    };
    image.src =
      "data:image/svg+xml;charset=utf-8," + encodeURIComponent(tag.svg);
  }
  const clamp = T.MathUtils.clamp;
  function adjust(x, y, z = 1) {
    state.yaw += x;
    state.pitch = clamp(state.pitch + y, -1.55, 1.55);
    state.zoom = clamp(state.zoom * z, 0.5, 4);
    draw();
  }
  const tools = {
    in: () => adjust(0, 0, 1.2),
    out: () => adjust(0, 0, 1 / 1.2),
    bounds: () => {
      state.bounds = !state.bounds;
      draw();
    },
    reset: () => {
      Object.assign(state, defaults);
      draw();
    },
  };
  for (const btn of host.querySelectorAll("[data-tool]"))
    btn.onclick = tools[btn.dataset.tool];
  let last;
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    last = [e.clientX, e.clientY];
  };
  canvas.onpointermove = (e) => {
    if (!canvas.hasPointerCapture(e.pointerId)) return;
    adjust((last[0] - e.clientX) * 0.012, (e.clientY - last[1]) * 0.012);
    last = [e.clientX, e.clientY];
  };
  canvas.onwheel = (e) => {
    e.preventDefault();
    adjust(0, 0, Math.exp(-e.deltaY * 0.0015));
  };
  canvas.onkeydown = (e) => {
    const action = {
      ArrowLeft: () => adjust(-0.18, 0),
      ArrowRight: () => adjust(0.18, 0),
      ArrowUp: () => adjust(0, 0.15),
      ArrowDown: () => adjust(0, -0.15),
      Home: tools.reset,
      "+": tools.in,
      "=": tools.in,
      "-": tools.out,
    }[e.key];
    if (action) {
      e.preventDefault();
      action();
    }
  };
  return () => {
    disposed = true;
    observer.disconnect();
    scene.traverse((obj) => {
      obj.geometry?.dispose();
      obj.material?.map?.dispose();
      obj.material?.dispose();
    });
    renderer.dispose();
    renderer.forceContextLoss();
  };
}
