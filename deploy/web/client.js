(() => {
  const worker = new Worker("/worker.js");
  const pending = new Map();
  let next = 0,
    failed = false;
  function request(data) {
    return new Promise((resolve, reject) => {
      if (failed) throw Error("Local engine failed. Reload to retry.");
      worker.postMessage({ id: ++next, data });
      pending.set(next, { resolve, reject });
    });
  }
  function stop() {
    failed = true;
    worker.terminate();
    for (const job of pending.values())
      job.reject(Error("Local engine unavailable."));
    pending.clear();
  }
  worker.onerror = worker.onmessageerror = stop;
  worker.onmessage = ({ data: { id, result, error } }) => {
    const job = pending.get(id);
    pending.delete(id);
    if (error) job.reject(Error(error));
    else job.resolve(result);
  };
  document.querySelector("#state").textContent = "Loading…";
  document.querySelector("#app .loading").textContent =
    "Loading the scanner and generator on this device. The first download may take a moment. Photos and case details stay in your browser.";
  let scanning = false;
  window.caseqrBrowser = {
    ready: Promise.all([
      request({ action: "start" }),
      import("/scanner.js"),
      import("/viewer.js"),
    ]).then(([status]) => status),
    request,
    async scan(blob) {
      if (scanning) throw Error("Scanner busy. Try again shortly.");
      scanning = true;
      try {
        return await request({ action: "scan", blob });
      } finally {
        scanning = false;
      }
    },
  };
})();
