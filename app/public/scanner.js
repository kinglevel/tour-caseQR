import { checkImage, checkSize } from "./image-check.js";
export function mountScanner({
  app,
  intro,
  button,
  icon,
  icons,
  esc,
  nice,
  save,
  catalog,
  openRecord,
}) {
  app.innerHTML =
    intro(
      "Scanner",
      "Read CaseQR identity labels and universal orientation markers.",
      button("try-scan", "Try an example", "flask-conical"),
    ) +
    `<div class="work scan-layout">
    <section class="panel">
      <div class="scan-screen" id="scan-drop">
        <div id="scan-empty">${icon("scan-line")}<h2>Choose a label or use the camera</h2><p>Drop a PNG, JPEG, WebP or exported SVG</p></div>
        <img id="scan-image" hidden alt="Selected marker">
        <video id="scan-video" autoplay muted playsinline hidden></video>
      </div>
      <input id="scan-file" type="file" accept="image/png,image/jpeg,image/webp,image/svg+xml" hidden>
      <div class="block">
        <div class="actions">
          ${button("browse-scan", "Choose image", "image-plus", "btn yellow grow")}
          ${button("camera", "Use camera", "camera", "btn grow")}
          ${button("clear-scan", "Clear", "x")}
        </div>
        <small>Images are processed locally and are not saved. Capture one still at a time.</small>
      </div>
    </section>
    <section class="panel block scan-details">
      <div class="between"><h2>Scan results</h2><span class="badge">V1 and V2 drafts</span></div>
      <div id="scan-status" role="status"></div>
      <div id="scan-results"></div>
    </section>
    </div>`;
  const $ = (s) => app.querySelector(s);
  const drop = $("#scan-drop"),
    file = $("#scan-file"),
    preview = $("#scan-image"),
    video = $("#scan-video"),
    camera = $("#camera"),
    status = $("#scan-status"),
    results = $("#scan-results"),
    empty = $("#scan-empty");
  let stream,
    url,
    seq = 0,
    controller;
  function reset() {
    seq++;
    controller?.abort();
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = preview.hidden = true;
    empty.hidden = false;
    preview.removeAttribute("src");
    if (url) URL.revokeObjectURL(url);
    url = null;
    file.value = "";
    results.replaceChildren();
    camera.innerHTML = icon("camera") + "Use camera";
    camera.disabled = false;
    status.className = "";
    status.textContent =
      "Keep the whole square in view. Move closer to resolve the small corner dots.";
    icons();
  }
  function fail(e) {
    status.className = "danger";
    status.textContent = e.message;
  }
  function render(items) {
    status.textContent =
      items.length +
      " distinct record" +
      (items.length === 1 ? "" : "s") +
      " · Checksums validate data, not ownership.";
    for (const entry of items) {
      const { data, status: kind } = entry;
      const full = kind === "complete";
      const example =
        data && catalog.examples.some((ex) => ex.uuid === data.uuid);
      const card = document.createElement("article");
      const row = (key, value) => `<dt>${esc(key)}</dt><dd>${esc(value)}</dd>`;
      const facts = data
        ? row("UUID", data.uuid) +
          row(
            "Department",
            data.department
              ? catalog.departments.includes(data.department)
                ? nice(data.department)
                : data.department
              : "Custom · read closer",
          ) +
          row("Object", nice(data.object_type)) +
          (data.axes ? row("W × D × H", data.axes.join(" × ")) : "") +
          (full
            ? row("Body", nice(data.body.shape)) +
              row("Construction", nice(data.construction)) +
              row(
                "Openings",
                data.openings
                  .map(
                    ([f, m]) =>
                      nice(catalog.faces[f - 1]) +
                      " · " +
                      nice(catalog.mechanisms[m]),
                  )
                  .join(", ") || "None recorded",
              ) +
              row(
                "Wheels",
                data.wheels.length +
                  " recorded · " +
                  data.wheels.filter((w) => w[6]).length +
                  " with brakes",
              ) +
              row("References", data.links.length)
            : "")
        : row("Marker", "Universal face · no asset UUID");
      const layer = full
        ? entry.version === 2
          ? "All three layers"
          : "Both layers"
        : kind === "summary"
          ? "Identity and dimensions"
          : data
            ? "Identity only"
            : "Orientation";
      const closer = {
        coarse: "Move closer to read the physical details.",
        identity: "Version 2 label. Move closer to read the name and dimensions.",
        summary: "Version 2 label. Move closer to read the physical details.",
      }[kind];
      card.innerHTML = `<div class="between"><h2>${esc(data ? data.name || "Name not read at this distance" : entry.face)}</h2><span class="badge">${layer}</span></div>
        <dl>${facts}</dl>
        ${closer ? "<p>" + closer + "</p>" : ""}
        ${example ? "<p>Demonstration ID. Templates receive a new UUID.</p>" : ""}
        <details><summary>Decoded data and bytes</summary><pre>${esc(JSON.stringify(entry, null, 2))}</pre></details>
        <div class="actions">
        ${full ? '<button class="btn yellow edit-scan">' + icon("box") + (example ? "Use template" : "Open in generator") + "</button>" : ""}
        <button class="btn export-scan">${icon("download")}JSON</button>
        </div>`;
      card.querySelector(".export-scan").onclick = () =>
        save(
          JSON.stringify(entry, null, 2),
          "caseqr-scan.json",
          "application/json",
        );
      if (full)
        card.querySelector(".edit-scan").onclick = () => {
          if (
            window.confirm(
              "Replace your generator draft? " +
                (example
                  ? "A fresh UUID will be assigned."
                  : "This keeps the scanned UUID. Only reprint it for the same object."),
            )
          )
            openRecord(data, example, entry.version === 2 ? 2 : 1);
        };
      results.append(card);
    }
    icons();
  }
  async function send(blob, id) {
    if (seq !== id) return;
    if (!blob || blob.size > 16 * 1024 * 1024)
      throw Error("Choose an image up to 16 MiB.");
    status.textContent = "Reading marker layers…";
    if (document.documentElement.hasAttribute("data-static")) {
      const results = await window.caseqrBrowser.scan(blob);
      if (seq === id) render(results);
      return;
    }
    controller = new AbortController();
    const response = await fetch("/decode", {
      method: "POST",
      body: blob,
      signal: controller.signal,
    });
    const result = await response.json();
    if (seq !== id) return;
    if (!response.ok) throw Error(result.error || "Could not read the image.");
    render(result.results);
  }
  function snapshot(source, width, height) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, width, height);
    ctx.drawImage(source, 0, 0, width, height);
    return new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  }
  async function load(getBlob) {
    reset();
    const id = seq;
    try {
      const blob = await getBlob();
      if (id !== seq) return;
      await checkImage(blob);
      if (id !== seq) return;
      url = URL.createObjectURL(blob);
      preview.src = url;
      await preview.decode();
      if (id !== seq) return;
      checkSize(preview.naturalWidth, preview.naturalHeight);
      empty.hidden = true;
      preview.hidden = false;
      if (blob.type === "image/svg+xml") {
        const ratio = preview.naturalHeight / preview.naturalWidth;
        if (!Number.isFinite(ratio) || ratio < 0.2 || ratio > 3)
          throw Error("Unexpected SVG proportions.");
        await send(await snapshot(preview, 904, Math.round(904 * ratio)), id);
      } else await send(blob, id);
    } catch (e) {
      if (id === seq) fail(e);
    }
  }
  function choose(blob) {
    if (blob) load(() => blob);
    file.value = "";
  }
  $("#browse-scan").onclick = () => file.click();
  file.onchange = () => choose(file.files[0]);
  $("#try-scan").onclick = () =>
    load(async () => (await fetch("/example.png")).blob());
  $("#clear-scan").onclick = reset;
  drop.ondragover = (e) => {
    e.preventDefault();
    drop.classList.add("dragging");
  };
  drop.ondragleave = () => drop.classList.remove("dragging");
  drop.ondrop = (e) => {
    e.preventDefault();
    drop.classList.remove("dragging");
    choose(e.dataTransfer.files[0]);
  };
  camera.onclick = async () => {
    if (stream) {
      if (!video.videoWidth) return;
      const scale = Math.min(
        1,
        2800 / Math.max(video.videoWidth, video.videoHeight),
      );
      const capture = snapshot(
        video,
        Math.round(video.videoWidth * scale),
        Math.round(video.videoHeight * scale),
      );
      return load(() => capture);
    }
    reset();
    const id = seq;
    camera.disabled = true;
    status.textContent = "Waiting for camera permission…";
    try {
      const next = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 } },
        audio: false,
      });
      if (id !== seq) {
        next.getTracks().forEach((t) => t.stop());
        return;
      }
      stream = next;
      video.srcObject = stream;
      video.hidden = false;
      empty.hidden = true;
      await video.play();
      if (id !== seq) return;
      camera.innerHTML = icon("aperture") + "Capture and read";
      camera.disabled = false;
      status.textContent = "Centre the marker, focus, then capture.";
      icons();
    } catch {
      if (id === seq) {
        reset();
        fail(
          Error("Camera unavailable. Check permissions or choose an image."),
        );
      }
    }
  };
  reset();
  return reset;
}
