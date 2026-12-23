const $ = (s) => document.querySelector(s);
const app = $("#app"),
  modal = $("#modal");
const icon = (n) => '<i data-lucide="' + n + '"></i>';
const icons = () => lucide.createIcons();
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const nice = (s) =>
  s === "power"
    ? "Power & data"
    : s
        .replaceAll("_", " ")
        .toLowerCase()
        .replace(/^./, (x) => x.toUpperCase());
const uri = (s) => "data:image/svg+xml;charset=utf-8," + encodeURIComponent(s);
const button = (id, label, pic, style = "btn") =>
  '<button type="button" class="' +
  style +
  '" id="' +
  id +
  '">' +
  (pic ? icon(pic) : "") +
  esc(label) +
  "</button>";
const square = (id, label, pic) =>
  '<button type="button" class="square" title="' +
  label +
  '" aria-label="' +
  label +
  '" id="' +
  id +
  '">' +
  icon(pic) +
  "</button>";
const options = (items, selected) =>
  items
    .map(
      (k) =>
        '<option value="' +
        esc(k) +
        '" ' +
        (k === selected ? "selected" : "") +
        ">" +
        esc(nice(k)) +
        "</option>",
    )
    .join("");
const swatch = (key) =>
  '<i class="swatch" style="--swatch:' +
  esc(catalog.colours[key] || "#b9bec5") +
  '"></i>';
const label = (text, control, help = "") =>
  "<label><span>" + text + help + "</span>" + control + "</label>";
const input = (id, value, attrs = "") =>
  '<input id="' + id + '" value="' + esc(value) + '" ' + attrs + ">";
const select = (id, items, val) =>
  '<select id="' + id + '">' + options(items, val) + "</select>";
const intro = (title, desc, buttons = "") =>
  '<section class="between intro"><div><h1>' +
  title +
  "</h1><p>" +
  desc +
  '</p></div><div class="actions">' +
  buttons +
  "</div></section>";
const heading = (name, ic, right = "") =>
  '<div class="line"><h2>' + icon(ic) + name + "</h2>" + right + "</div>";
const details = (title, ic, contents) =>
  '<details class="panel"><summary><span class="paneltitle">' +
  icon(ic) +
  title +
  "</span>" +
  icon("chevron-down") +
  '</summary><div class="inside fields">' +
  contents +
  "</div></details>";
const checker = () =>
  '<div class="loading">Checking the specifications…</div>';
let catalog,
  draft,
  current,
  page,
  lastState = "",
  generation = 0,
  job = 0,
  size = 100,
  version,
  timer,
  toastTimer,
  checked;
let gallery = [],
  faces = [];
const notify = (msg) => {
  const box = $("#toast");
  box.innerText = msg;
  box.style.display = "block";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (box.style.display = ""), 2800);
};
const inBrowser = document.documentElement.hasAttribute("data-static");
async function request(action, data = {}) {
  if (inBrowser) return window.caseqrBrowser.request({ action, ...data });
  const res = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, ...data }),
  });
  const obj = await res.json();
  if (!res.ok) throw Error(obj.error || "Unable to check tag");
  return obj;
}
function stage(tag, extra = "") {
  return (
    '<div class="stage ' +
    extra +
    '">' +
    '<b class="cross"></b>'.repeat(4) +
    '<b class="rail"></b><b class="rail"></b>' +
    (tag
      ? '<img alt="' +
        esc(tag.face || tag.input.name) +
        ' marker" src="' +
        uri(tag.svg) +
        '">'
      : '<div class="placeholder">Rendering label…</div>') +
    "</div>"
  );
}
function popup(title, body) {
  closeViewer(modal);
  $("#content").innerHTML =
    '<div class="line"><h2>' +
    esc(title) +
    "</h2>" +
    square("close", "Close", "x") +
    "</div>" +
    body;
  $("#close").onclick = () => modal.close();
  icons();
  if (!modal.open) modal.showModal();
}
modal.onclick = (e) => {
  if (e.target === modal) modal.close();
};
function save(text, file, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function download(tag) {
  if (lastState !== "passed" || !tag) return;
  const name = tag.face || tag.input.name.replace(/[^A-Z0-9-]+/g, "-");
  save(tag.svg, "CaseQR-" + name + ".svg", "image/svg+xml");
}
function printTag(tag) {
  if (lastState !== "passed" || !tag) return;
  modal.close();
  $("#print").innerHTML = tag.svg;
  window.print();
}
function inspect(tag) {
  const payload = tag.face
    ? { orientation: tag.orientation }
    : tag.version === 2
      ? { identity: tag.identity, middle: tag.middle, near: tag.near }
      : { coarse: tag.coarse, fine: tag.fine };
  popup(
    "Binary inspector",
    '<div class="block">' +
      Object.entries(payload)
        .map(
          ([k, v]) =>
            "<h3>" +
            nice(k) +
            " · " +
            v.length / 2 +
            " bytes</h3><pre>" +
            v.match(/../g).join(" ").toUpperCase() +
            "</pre>",
        )
        .join("") +
      (tag.input
        ? "<h3>Generator input</h3><pre>" +
          esc(JSON.stringify(tag.input, null, 2)) +
          "</pre>"
        : "") +
      button("save-json", "Download JSON", "download") +
      "</div>",
  );
  $("#save-json").onclick = () =>
    save(
      JSON.stringify({ input: tag.input, ...payload }, null, 2),
      "caseqr.json",
      "application/json",
    );
}
const viewers = new Map();
function closeViewer(key) {
  viewers.get(key)?.();
  viewers.delete(key);
}
function previewPair(tag) {
  return (
    '<div class="preview-pair"><div class="stage model"><div class="placeholder">Preparing 3D…</div></div>' +
    stage(tag, "label") +
    "</div>"
  );
}
async function preview(container, tag) {
  closeViewer(container);
  container.querySelector(".preview-pair").outerHTML = previewPair(tag);
  const next = container.querySelector(".stage.model");
  try {
    const { mountViewer } = await import("/viewer.js");
    if (next.isConnected && (container !== modal || modal.open))
      viewers.set(container, mountViewer(next, tag));
  } catch (err) {
    next.textContent = "3D preview unavailable";
    console.error(err);
  }
}
modal.addEventListener("close", () => closeViewer(modal));
function show(tag, editable = false) {
  popup(
    tag.face || tag.input.name,
    (tag.face ? stage(tag) : previewPair(tag)) +
      '<div class="actions">' +
      button("dialoginspect", "Bytes", "binary") +
      (editable ? button("use", "Use template", "copy") : "") +
      button("print-one", "Print", "printer") +
      button("download-one", "SVG", "download", "btn yellow") +
      "</div>",
  );
  if (!tag.face) preview(modal, tag);
  if (editable)
    $("#use").onclick = () => {
      modal.close();
      newDraft(tag.input);
      location.hash = "generator";
    };
  $("#download-one").onclick = () => download(tag);
  $("#print-one").onclick = () => printTag(tag);
  $("#dialoginspect").onclick = () => inspect(tag);
}
let mountAxes;
const footprints = [
  [80, 60],
  [120, 60],
  [60, 58],
  [90, 58],
  [120, 58],
];
function newDraft(source) {
  mountAxes = source.axes;
  draft = structuredClone(source);
  draft.uuid = crypto.randomUUID();
  // Example references are test identities. Never issue them to a new asset.
  delete draft.group;
  delete draft.links;
  current = null;
}
function layerHead(title, ic, type) {
  return heading(title, ic, '<span class="badge" id="layer-badge">' + type + "</span>");
}
function generator() {
  closeViewer(app);
  const d = draft;
  const custom = !catalog.departments.includes(d.department);
  const {
    uuid,
    name,
    department,
    object_type,
    axes,
    construction,
    body,
    openings,
    system: storedSystem,
    ...advanced
  } = d;
  const unit =
    storedSystem ||
    (axes.some((v) => /in|ft|yd/i.test(v)) ? "imperial" : "metric");
  const suffix = unit === "metric" ? "mm" : "in";
  const dim = axes.map((v) => v.replace(new RegExp(" " + suffix + "$"), ""));
  const template =
    button("examples", "Browse examples", "layout-grid") +
    button("new", "New tag", "plus", "btn primary");
  app.innerHTML =
    intro(
      "Tag generator",
      "Create a two-layer identity label for a case or accessory.",
      template,
    ) +
    '<div class="work"><div class="stack"><section class="panel block">' +
    layerHead("Identity", "tag", version === 2 ? "FAR + MIDDLE" : "COARSE") +
    '<div class="fields">' +
    label(
      "Equipment name",
      input("name", name, 'autocomplete="off" spellcheck="false"'),
      '<small class="count" id="chars"></small>',
    ) +
    '<div class="two">' +
    label(
      "Department",
      '<div class="colordot">' +
        swatch(department) +
        select(
          "department",
          [...catalog.departments.slice(1), "custom", "UNSPECIFIED"],
          custom ? "custom" : department,
        ) +
        "</div>",
    ) +
    label("Object type", select("kind", catalog.types, object_type)) +
    "</div>" +
    '<div id="customrow" ' +
    (custom ? "" : "hidden") +
    ">" +
    label("Custom department", input("custom", custom ? department : "")) +
    "</div>" +
    '<div class="label"><span>Case UUID<small class="count">Encoded on label</small></span><div class="unit">' +
    input(
      "uuid",
      uuid,
      'class="mono" aria-label="Case UUID" spellcheck="false"',
    ) +
    square("copy", "Copy UUID", "copy") +
    square("regen", "Generate a new UUID", "refresh-cw") +
    "</div></div></div></section>" +
    '<section class="panel block">' +
    heading(
      "Physical details",
      "box",
      '<div class="segment">' +
        ["metric", "imperial"]
          .map((u) => button(u, nice(u), "", u === unit ? "on" : ""))
          .join("") +
        "</div>",
    ) +
    '<div class="fields"><div class="footprints"><small>Width × depth (cm)</small>' +
    footprints
      .map(
        ([w, d], i) =>
          `<button type="button" data-size="${i}" aria-pressed="false">${w} × ${d}</button>`,
      )
      .join("") +
    '</div><div class="three">' +
    ["Width", "Depth", "Height"]
      .map((name, i) =>
        label(
          name,
          '<div class="unit">' +
            input("dim" + i, dim[i]) +
            '<span class="suffix">' +
            suffix +
            "</span></div>",
        ),
      )
      .join("") +
    "</div>" +
    '<div class="two">' +
    label(
      "Body shape",
      select("shape", Object.keys(catalog.shapes), body?.shape || "custom"),
    ) +
    label(
      "Construction",
      select(
        "construction",
        catalog.constructions,
        construction || "unspecified",
      ),
    ) +
    "</div>" +
    '<div id="bodyfields" class="fields"></div><small>Use closed external dimensions, including permanent wheels. Presets keep height unchanged. Four mirrored mounts follow the corners. Other mounts stay fixed.</small></div></section>' +
    details(
      "Openings",
      "panel-top-open",
      '<div class="fields" id="opening-list"></div>' +
        button("add-opening", "Add opening", "plus"),
    ) +
    details(
      "Wheels",
      "circle-dot",
      '<small>Mount coordinates start at the front-left-bottom corner. Enter measurements with units, e.g. 50 mm.</small><div class="fields" id="wheel-list"></div>' +
        button("add-wheel", "Add wheel", "plus"),
    ) +
    details(
      "Relationships",
      "link-2",
      '<label class="row"><input type="checkbox" id="board" ' +
        (advanced.wheelboard ? "checked" : "") +
        '> Matching wheelboard</label><div id="board-height">' +
        label(
          "Added height",
          input(
            "added",
            advanced.added_height,
            'placeholder="Optional, e.g. 150 mm"',
          ),
        ) +
        "</div>" +
        '<div class="label"><span>Compatibility group</span><div class="unit">' +
        input(
          "group",
          advanced.group,
          'class="mono" placeholder="Optional group UUID" aria-label="Compatibility group"',
        ) +
        square("new-group", "Generate group UUID", "refresh-cw") +
        "</div></div>" +
        '<div id="link-list" class="fields"></div>' +
        button("add-link", "Add UUID reference", "plus") +
        '<small id="pairing"></small>',
    ) +
    '</div><aside class="panel preview"><div class="between toolrow"><h2>Live preview</h2>' +
    square("expand", "Enlarge preview", "maximize-2") +
    "</div>" +
    previewPair(null) +
    '<div class="alert danger" id="error" role="alert"></div><div class="previewfoot"><div class="between"><div><h3>Label format</h3><small>Version 2 reads the identity from further away</small></div>' +
    '<div class="footprints versions">' +
    [catalog.active, ...[1, 2].filter((v) => v !== catalog.active)]
      .map((v) => '<button type="button" data-version="' + v + '">V' + v + "</button>")
      .join("") +
    "</div></div>" +
    '<div class="between"><div><h3>Marker width</h3><small id="height"></small></div><div class="unit size">' +
    input(
      "mm",
      size,
      'type="number" min="1" max="5000" aria-label="Marker width"',
    ) +
    "mm</div></div>" +
    '<input type="range" min="1" max="300" step="1" id="width-slider" aria-label="Marker width in millimetres">' +
    '<div class="footprints widths">' +
    [50, 75, 100, 150, 200, 300]
      .map((mm) => `<button type="button" data-width="${mm}">${mm}</button>`)
      .join("") +
    "</div>" +
    '<div class="actions">' +
    button("download", "Download SVG", "download", "btn yellow grow") +
    button("print-tag", "Print tag", "printer", "btn grow") +
    "</div></div>" +
    '<div class="info"><div class="between"><div class="bytes" id="bytes">Checking payload…</div>' +
    button("inspect", "Inspect bytes", "binary", "link") +
    '</div><small class="lab" id="lab"></small></div></aside></div>';
  for (const button of app.querySelectorAll("[data-version]"))
    button.onclick = () => {
      version = Number(button.dataset.version);
      change();
    };
  for (const button of app.querySelectorAll("[data-width]"))
    button.onclick = () => {
      $("#mm").value = button.dataset.width;
      change();
    };
  $("#examples").onclick = () => (location.hash = "showroom");
  $("#new").onclick = () =>
    popup(
      "Start a new tag?",
      '<div class="block"><p>This replaces the current draft and assigns a new UUID.</p></div><div class="actions">' +
        button("cancel", "Cancel", "") +
        button("confirm", "New tag", "plus", "btn primary") +
        "</div>",
    ) || bindNew();
  function bindNew() {
    $("#cancel").onclick = () => modal.close();
    $("#confirm").onclick = () => {
      modal.close();
      newDraft({
        name: "",
        department: "",
        object_type: "roadcase",
        axes: ["", "", ""],
        body: { shape: "cuboid" },
      });
      generator();
      $("#name").focus();
    };
  }
  $("#copy").onclick = async () => {
    await navigator.clipboard.writeText($("#uuid").value);
    notify("UUID copied");
  };
  $("#regen").onclick = () => {
    $("#uuid").value = crypto.randomUUID();
    change();
    notify("New UUID assigned");
  };
  $("#download").onclick = () => download(current);
  $("#print-tag").onclick = () => printTag(current);
  $("#expand").onclick = () => show(current);
  $("#inspect").onclick = () => inspect(current);
  function bodyFields(b = {}) {
    const shape = $("#shape").value;
    const dirs = catalog.shapes[shape].filter(Boolean);
    $("#bodyfields").hidden = shape === "custom";
    $("#bodyfields").innerHTML =
      (dirs.length
        ? label(
            shape === "wedge" ? "High edge" : "Axis",
            select("direction", dirs, b.direction),
          )
        : "") +
      (shape === "custom"
        ? ""
        : label(
            "Body bottom offset",
            input("bottom", b.bottom, 'placeholder="Optional, e.g. 125 mm"'),
          )) +
      (shape === "trapezoid"
        ? label("Top span", input("span", b.top_span))
        : "");
  }
  bodyFields(body);
  $("#shape").onchange = () => {
    bodyFields({ bottom: $("#bottom")?.value });
    change();
  };
  function addOpening([face, mechanism]) {
    const el = document.createElement("div");
    el.className = "row";
    el.innerHTML =
      select("", catalog.faces, catalog.faces[face - 1]) +
      select("", catalog.mechanisms, catalog.mechanisms[mechanism]) +
      square("", "Remove opening", "trash-2");
    el.children[0].ariaLabel = "Opening face";
    el.children[1].ariaLabel = "Mechanism";
    el.lastElementChild.onclick = () => {
      el.remove();
      change();
    };
    $("#opening-list").append(el);
  }
  for (const entry of openings || []) addOpening(entry);
  $("#add-opening").onclick = () => {
    addOpening([1, 1]);
    icons();
    change();
  };
  function wheelRow([diameter, width, swivel, x, y, z, brake]) {
    const el = document.createElement("div");
    el.className = "wheel fields";
    const idx = crypto.randomUUID();
    el.innerHTML =
      '<div class="between"><b>Wheel ' +
      ($("#wheel-list").children.length + 1) +
      "</b>" +
      square("", "Remove wheel", "trash-2") +
      "</div>" +
      '<div class="two">' +
      label("Diameter", input(idx + "d", diameter)) +
      label("Width", input(idx + "w", width)) +
      "</div>" +
      '<div class="three">' +
      [x, y, z]
        .map((v, i) => label("Mount " + "XYZ"[i], input(idx + i, v)))
        .join("") +
      "</div>" +
      '<div class="flags"><label><input type="checkbox" ' +
      (swivel ? "checked" : "") +
      '> Swivel</label><label><input type="checkbox" ' +
      (brake ? "checked" : "") +
      "> Brake fitted</label></div>";
    el.querySelector("button").onclick = () => {
      el.remove();
      document
        .querySelectorAll("#wheel-list b")
        .forEach((n, i) => (n.textContent = "Wheel " + (i + 1)));
      change();
    };
    $("#wheel-list").append(el);
  }
  for (const entry of advanced.wheels || []) wheelRow(entry);
  $("#add-wheel").onclick = () => {
    wheelRow(["", "", true, "", "", "", false]);
    icons();
    change();
  };
  function linkRow([role, target]) {
    const el = document.createElement("div");
    el.className = "row";
    el.innerHTML =
      select("", catalog.relations, role) +
      input(
        "",
        target,
        'placeholder="Target UUID" aria-label="Target UUID" class="mono"',
      ) +
      square("", "Remove link", "trash-2");
    el.children[0].ariaLabel = "Relationship";
    el.lastElementChild.onclick = () => {
      el.remove();
      change();
    };
    $("#link-list").append(el);
  }
  for (const entry of advanced.links || []) linkRow(entry);
  $("#add-link").onclick = () => {
    linkRow(["companion", ""]);
    icons();
    change();
  };
  $("#new-group").onclick = () => {
    $("#group").value = crypto.randomUUID();
    change();
  };
  let system = unit;
  for (const button of app.querySelectorAll("[data-size]")) {
    button.onclick = async () => {
      const id = job;
      const axes = footprints[button.dataset.size].map((cm) => cm * 10 + " mm");
      try {
        const dims = await request("convert", { axes, system });
        if (id !== job || page !== "generator") return;
        $("#dim0").value = dims[0];
        $("#dim1").value = dims[1];
        change();
      } catch (e) {
        notify(e.message);
      }
    };
  }
  for (const next of ["metric", "imperial"])
    $("#" + next).onclick = async () => {
      if (next === system) return;
      const id = job;
      try {
        const dims = await request("convert", {
          axes: draft.axes,
          system: next,
        });
        if (id !== job) return;
        for (const [i, v] of dims.entries()) $("#dim" + i).value = v;
        for (const el of document.querySelectorAll(".suffix"))
          el.textContent = next === "metric" ? "mm" : "in";
        system = next;
        $("#metric").classList.toggle("on", next === "metric");
        $("#imperial").classList.toggle("on", next === "imperial");
        change();
      } catch (e) {
        notify(e.message);
      }
    };
  function change() {
    const val = (id) => $("#" + id)?.value;
    const dept =
      val("department") === "custom" ? val("custom") : val("department");
    $("#customrow").hidden = val("department") !== "custom";
    $(".swatch").style.setProperty(
      "--swatch",
      catalog.colours[dept] || "#b9bec5",
    );
    $("#chars").innerText = val("name").length + " / 16";
    const token = (v) =>
      !v?.trim()
        ? null
        : /[a-z]/i.test(v)
          ? v
          : v + " " + (system === "metric" ? "mm" : "in");
    const fields = {
      name: val("name"),
      uuid: val("uuid"),
      department: dept,
      object_type: val("kind"),
      construction: val("construction"),
      system,
      axes: [0, 1, 2].map((i) => token(val("dim" + i)) || ""),
      body: {
        shape: val("shape"),
        direction: val("direction") || null,
        bottom: token(val("bottom")),
        top_span: token(val("span")),
      },
      openings: [...$("#opening-list").children].map((el) => [
        el.children[0].selectedIndex + 1,
        el.children[1].selectedIndex,
      ]),
    };
    size = Number(val("mm"));
    const slider = $("#width-slider");
    if (Number.isInteger(size) && size >= 1 && size <= 5000) {
      if (document.activeElement !== slider) slider.max = Math.max(300, size);
      slider.value = size;
    }
    for (const button of app.querySelectorAll("[data-width]"))
      button.setAttribute(
        "aria-pressed",
        String(Number(button.dataset.width) === size),
      );
    for (const button of app.querySelectorAll("[data-version]"))
      button.setAttribute(
        "aria-pressed",
        String(Number(button.dataset.version) === version),
      );
    $("#layer-badge").innerText = version === 2 ? "FAR + MIDDLE" : "COARSE";
    $("#lab").innerText =
      version === 2
        ? "v2 · Three-layer optical layout"
        : "v1 draft · Experimental optical layout";
    $("#height").innerText =
      "Full label " +
      size +
      " × " +
      (version === 2 ? (size * 168) / 120 : (size * 161) / 113).toFixed(1) +
      " mm";
    const wheels = [...$("#wheel-list").children].map((el) => {
      const [d, w, x, y, z, swivel, brake] = el.querySelectorAll("input");
      return [
        token(d.value),
        token(w.value),
        swivel.checked,
        token(x.value),
        token(y.value),
        token(z.value),
        brake.checked,
      ];
    });
    const links = [...$("#link-list").children].map((el) => [
      el.children[0].value,
      el.children[1].value,
    ]);
    const wheelboard = $("#board").checked;
    $("#board-height").hidden = !wheelboard;
    $("#pairing").textContent =
      wheelboard && !links.some(([k]) => k === "wheelboard")
        ? "Consider tagging the board and adding mutual references."
        : links.length
          ? "Reverse references are unverified. Pairing is optional."
          : "";
    draft = {
      ...fields,
      wheels,
      links,
      wheelboard,
      group: val("group") || null,
      added_height: wheelboard ? token(val("added")) : null,
    };
    schedule();
  }
  app.oninput = (e) => {
    if (e.target.id === "width-slider") $("#mm").value = e.target.value;
    if (["dim0", "dim1"].includes(e.target.id))
      for (const button of app.querySelectorAll("[data-size]"))
        button.setAttribute("aria-pressed", "false");
    if (e.target.id === "name")
      e.target.value = e.target.value.replace(/[a-z]/g, (c) => c.toUpperCase());
    change();
  };
  icons();
  change();
}
function enabled(ok) {
  for (const id of ["download", "print-tag", "inspect", "expand"])
    if ($("#" + id)) $("#" + id).disabled = !ok;
}
function invalidate(message = "") {
  job++;
  clearTimeout(timer);
  enabled(false);
  current = null;
  $("#error").innerText = message;
  $("#bytes").innerText = message ? "Invalid input" : "Verifying…";
  if (message) closeViewer(app);
  if (message)
    $(".preview-pair").innerHTML =
      '<div class="stage model"><div class="placeholder">Correct the fields to preview the case.</div></div>' +
      stage(null, "label");
}
function schedule() {
  invalidate();
  const key = job;
  timer = setTimeout(async () => {
    try {
      const data = await request("render", {
        input: draft,
        mm: size,
        mountAxes,
        version,
      });
      if (key !== job || page !== "generator") return;
      mountAxes = draft.axes;
      for (const [i, row] of data.input.wheels.entries()) {
        const inputs = $("#wheel-list").children[i].querySelectorAll("input");
        for (const j of [3, 4]) {
          if (row[j] !== draft.wheels[i][j]) inputs[j - 1].value = row[j];
        }
      }
      draft.wheels = data.input.wheels;
      for (const button of app.querySelectorAll("[data-size]")) {
        const match = footprints[button.dataset.size].every(
          (cm, i) => cm * 10 === data.model.axes[i],
        );
        button.setAttribute("aria-pressed", String(match));
      }
      current = data;
      preview(app, data);
      $("#bytes").innerHTML = (
        data.version === 2
          ? [
              ["Identity", data.identity],
              ["Middle", data.middle],
              ["Near", data.near],
            ]
          : [
              ["Coarse", data.coarse],
              ["Fine", data.fine],
            ]
      )
        .map(([k, v]) => k + " <strong>" + v.length / 2 + " B</strong>")
        .join("　");
      enabled(true);
    } catch (e) {
      if (key === job) invalidate(e.message);
    }
  }, 200);
}
function galleryPage(isFace) {
  const tags = isFace ? faces : gallery;
  app.innerHTML = isFace
    ? intro(
        "Orientation markers",
        "Universal markers. FRONT is required on cases. Place each marker on its designated face.",
      ) +
      '<p class="hint">These use standard QR byte mode. Rotation does not indicate which way is up.</p><br>'
    : intro(
        "Tag showroom",
        "Explore working examples. Use a template to start with a new UUID and no example links.",
        button("editor", "Generator", "sliders-horizontal", "btn primary"),
      ) +
      '<div class="row filters">' +
      input(
        "search",
        "",
        'type="search" aria-label="Search examples" placeholder="Search examples…"',
      ) +
      '<select aria-label="Filter department" id="filter"><option value="">All departments</option>' +
      options([...new Set(tags.map((t) => t.input.department))]) +
      '</select><small id="matches"></small></div>';
  app.insertAdjacentHTML(
    "beforeend",
    '<div class="gallery ' + (isFace ? "faces" : "") + '"></div>',
  );
  function fill() {
    const items = tags.filter(
      (t) =>
        isFace ||
        ((!$("#filter").value || t.input.department === $("#filter").value) &&
          [t.input.name, t.input.object_type, t.input.department]
            .join(" ")
            .toLowerCase()
            .includes($("#search").value.toLowerCase())),
    );
    if (!isFace) $("#matches").innerText = items.length + " examples";
    $(".gallery").innerHTML =
      items
        .map((t, i) => {
          const name = t.face || t.input.name;
          const desc = isFace
            ? (name === "FRONT" ? "Required" : "Optional") + " · 12 bytes"
            : esc(t.display) + " · " + esc(nice(t.input.object_type));
          return (
            '<article class="panel"><button class="stage" data-open="' +
            i +
            '" aria-label="Preview ' +
            esc(name) +
            '"><img alt="" src="' +
            uri(t.svg) +
            '"></button><div class="between"><div><h3>' +
            esc(name) +
            "</h3><small>" +
            desc +
            '</small></div><div class="actions">' +
            (isFace
              ? ""
              : '<button class="btn" data-model="' +
                i +
                '" aria-label="View ' +
                esc(name) +
                ' in 3D">' +
                icon("box") +
                "3D</button>") +
            '<button class="btn" data-use="' +
            i +
            '">' +
            icon(isFace ? "download" : "copy") +
            (isFace ? "SVG" : "Use") +
            "</button></div></div></article>"
          );
        })
        .join("") || "<p>No matching tags. Try another name or department.</p>";
    $(".gallery").onclick = (e) => {
      const use = e.target.closest("[data-use]"),
        open = e.target.closest("[data-open]");
      const model = e.target.closest("[data-model]");
      if (model) show(items[model.dataset.model], true);
      if (open) show(items[open.dataset.open], !isFace);
      if (!use) return;
      const tag = items[use.dataset.use];
      if (isFace) download(tag);
      else {
        newDraft(tag.input);
        location.hash = "generator";
      }
    };
    icons();
  }
  if (!isFace) {
    $("#editor").onclick = () => (location.hash = "generator");
    $("#search").oninput = fill;
    $("#filter").onchange = fill;
  }
  fill();
}
let stopScanner;
window.addEventListener("pagehide", () => stopScanner?.());
async function route() {
  stopScanner?.();
  stopScanner = null;
  closeViewer(app);
  const rev = ++generation;
  job++;
  clearTimeout(timer);
  modal.close();
  app.oninput = null;
  const hash = location.hash.slice(1);
  page = ["scanner", "generator", "showroom", "orientation", "spec"].includes(
    hash,
  )
    ? hash
    : "scanner";
  for (const a of document.querySelectorAll("nav a"))
    if (a.classList.toggle("active", a.hash === "#" + page))
      a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  document.title = "CaseQR · " + nice(page);
  window.scrollTo(0, 0);
  app.innerHTML = checker();
  try {
    if (page === "spec") {
      app.innerHTML =
        '<article class="doc panel">' +
        (await (await fetch(inBrowser ? "/spec.json" : "/spec")).json()).html +
        "</article>";
      for (const a of app.querySelectorAll("a[href]")) {
        if (a.getAttribute("href") === "docs/operator-guide.md")
          a.href = "#generator";
        else if (a.getAttribute("href") === "vectors.json")
          a.href = "/vectors.json";
        else if (!a.href.startsWith("https://")) a.replaceWith(a.textContent);
      }
      return;
    }
    if (lastState !== "passed") {
      if (lastState === "failed")
        app.innerHTML =
          '<div class="loading danger">Checks failed. Generation is disabled. Check the installation and reload.</div>';
      return;
    }
    if (!catalog) catalog = await request("catalog");
    // Every page starts in the active version that the codec declares.
    version ??= catalog.active;
    if (rev !== generation) return;
    if (!draft) newDraft(catalog.examples[0]);
    if (page === "scanner") {
      const { mountScanner } = await import("/scanner.js");
      if (rev !== generation) return;
      stopScanner = mountScanner({
        app,
        intro,
        button,
        icon,
        icons,
        esc,
        nice,
        save,
        catalog,
        openRecord(data, example, format) {
          // Reprint in the format that was scanned.
          version = format;
          if (example) newDraft(data);
          else {
            draft = structuredClone(data);
            mountAxes = draft.axes;
            current = null;
          }
          location.hash = "generator";
        },
      });
    } else if (page === "generator") generator();
    else {
      app.innerHTML =
        '<div class="loading">Rendering and verifying tags…</div>';
      if (page === "showroom" && !gallery.length)
        gallery = await request("showroom");
      if (page === "orientation" && !faces.length)
        faces = await request("faces");
      if (rev === generation) galleryPage(page === "orientation");
    }
  } catch (error) {
    if (rev === generation)
      app.innerHTML = '<p class="alert danger">' + esc(error.message) + "</p>";
  }
}
async function health() {
  let data;
  try {
    data = inBrowser
      ? await window.caseqrBrowser.ready
      : await (await fetch("/status")).json();
  } catch {
    data = { state: "failed" };
  }
  if (data.state !== lastState || checked !== data.checked) {
    if (checked && data.state === "passed" && checked !== data.checked)
      return location.reload();
    if (data.checked) checked = data.checked;
    lastState = data.state;
    $("#health").dataset.state = data.state;
    $("#state").textContent = {
      checking: "Checking…",
      passed: "Checks passed",
      failed: "Checks failed",
    }[data.state];
    route();
  }
  if (!inBrowser) setTimeout(health, 1300);
}
$("#health").onclick = () =>
  popup(
    "Specification checks",
    '<div class="block"><h3>CaseQR v1 and v2 · ' +
      esc(lastState) +
      "</h3><p>Binary codecs, published vectors, optical round trips and exported label contents are tested before release. Each generated label is checked locally.</p><p>The optical layout is experimental. Physical scanning performance is unverified.</p>" +
      (checked
        ? "<p>Last passed " + new Date(checked).toLocaleString() + "</p>"
        : "") +
      "</div>",
  );
window.addEventListener("hashchange", route);
icons();
health();
