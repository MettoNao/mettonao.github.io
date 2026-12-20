/*
 * FFFF press kit: builds ZIP downloads in the browser from files hosted on this site.
 * No external services. Files are stored uncompressed (PNG/MP4/GIF are already compressed).
 * The page embeds the file lists in <script type="application/json" id="presskit-data">.
 */
(function () {
  'use strict';

  // ---- CRC-32 -------------------------------------------------------------
  const CRC_TABLE = new Uint32Array(256);
  for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    CRC_TABLE[n] = c >>> 0;
  }

  const crcUpdate = (crc, bytes) => {
    let c = crc;
    for (let i = 0; i < bytes.length; i += 1) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return c;
  };

  // ---- ZIP (store, UTF-8 names) --------------------------------------------
  const dosDateTime = (date) => ({
    time: (date.getHours() << 11) | (date.getMinutes() << 5) | Math.floor(date.getSeconds() / 2),
    date: ((date.getFullYear() - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate(),
  });

  const readAll = async (response, onChunk) => {
    let crc = 0xffffffff;
    let size = 0;
    const chunks = [];
    if (response.body && response.body.getReader) {
      const reader = response.body.getReader();
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        crc = crcUpdate(crc, value);
        size += value.length;
        chunks.push(value);
        onChunk(value.length);
      }
    } else {
      const value = new Uint8Array(await response.arrayBuffer());
      crc = crcUpdate(crc, value);
      size = value.length;
      chunks.push(value);
      onChunk(value.length);
    }
    return { crc: (crc ^ 0xffffffff) >>> 0, size, blob: new Blob(chunks) };
  };

  /**
   * @param {{url: string, path: string}[]} files
   * @param {(loaded: number) => void} onProgress
   * @param {AbortSignal} [signal]
   * @returns {Promise<Blob>}
   */
  const buildZip = async (files, onProgress, signal) => {
    const encoder = new TextEncoder();
    const stamp = dosDateTime(new Date());
    const parts = [];
    const entries = [];
    let offset = 0;
    let loaded = 0;

    for (const file of files) {
      const response = await fetch(file.url, { signal });
      if (!response.ok) throw new Error(`${response.status} ${file.url}`);
      const data = await readAll(response, (n) => {
        loaded += n;
        onProgress(loaded);
      });
      const name = encoder.encode(file.path);
      const header = new DataView(new ArrayBuffer(30));
      header.setUint32(0, 0x04034b50, true);
      header.setUint16(4, 20, true);
      header.setUint16(6, 0x0800, true); // UTF-8 file names
      header.setUint16(8, 0, true); // stored
      header.setUint16(10, stamp.time, true);
      header.setUint16(12, stamp.date, true);
      header.setUint32(14, data.crc, true);
      header.setUint32(18, data.size, true);
      header.setUint32(22, data.size, true);
      header.setUint16(26, name.length, true);
      header.setUint16(28, 0, true);
      parts.push(header.buffer, name, data.blob);
      entries.push({ name, crc: data.crc, size: data.size, offset });
      offset += 30 + name.length + data.size;
    }

    const centralStart = offset;
    for (const entry of entries) {
      const record = new DataView(new ArrayBuffer(46));
      record.setUint32(0, 0x02014b50, true);
      record.setUint16(4, 20, true);
      record.setUint16(6, 20, true);
      record.setUint16(8, 0x0800, true);
      record.setUint16(10, 0, true);
      record.setUint16(12, stamp.time, true);
      record.setUint16(14, stamp.date, true);
      record.setUint32(16, entry.crc, true);
      record.setUint32(20, entry.size, true);
      record.setUint32(24, entry.size, true);
      record.setUint16(28, entry.name.length, true);
      record.setUint32(42, entry.offset, true);
      parts.push(record.buffer, entry.name);
      offset += 46 + entry.name.length;
    }

    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, entries.length, true);
    end.setUint16(10, entries.length, true);
    end.setUint32(12, offset - centralStart, true);
    end.setUint32(16, centralStart, true);
    parts.push(end.buffer);

    return new Blob(parts, { type: 'application/zip' });
  };

  window.FFFFZip = { buildZip };

  // ---- 言語メニュー：外側クリック・Esc で閉じる ----------------------------------
  const langMenu = document.querySelector('.kit-lang');
  if (langMenu) {
    document.addEventListener('click', (event) => {
      if (langMenu.open && !langMenu.contains(event.target)) langMenu.open = false;
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && langMenu.open) {
        langMenu.open = false;
        langMenu.querySelector('summary').focus();
      }
    });
  }

  // ---- Page wiring -----------------------------------------------------------
  const dataElement = document.getElementById('presskit-data');
  if (!dataElement) return;
  const data = JSON.parse(dataElement.textContent);
  const ui = data.ui;
  const buttons = Array.from(document.querySelectorAll('[data-zip]'));
  const statusBox = document.querySelector('[data-zip-status]');
  const statusText = document.querySelector('[data-zip-text]');
  const progress = document.querySelector('[data-zip-progress]');
  const cancelButton = document.querySelector('[data-zip-cancel]');
  if (!buttons.length || !statusBox || !window.fetch || !window.Blob || !window.TextEncoder) return;

  const mb = (bytes) => `${(bytes / 1e6).toFixed(bytes >= 1e8 ? 0 : 1)} MB`;
  const format = (template, values) => template.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? '');
  let controller = null;

  const setBusy = (busy) => {
    buttons.forEach((button) => {
      button.disabled = busy;
    });
    if (cancelButton) cancelButton.hidden = !busy;
  };

  const run = async (key) => {
    const set = data.sets[key];
    if (!set || controller) return;
    controller = new AbortController();
    setBusy(true);
    statusBox.hidden = false;
    progress.max = set.size;
    progress.value = 0;
    statusText.textContent = format(ui.preparing, { name: set.name });

    try {
      const blob = await buildZip(set.files, (loaded) => {
        progress.value = loaded;
        statusText.textContent = format(ui.progress, {
          name: set.name,
          loaded: mb(loaded),
          total: mb(set.size),
          percent: Math.floor((loaded / set.size) * 100),
        });
      }, controller.signal);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = set.name;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 120000);
      progress.value = set.size;
      statusText.textContent = format(ui.done, { name: set.name, total: mb(blob.size) });
    } catch (error) {
      progress.value = 0;
      statusText.textContent = error && error.name === 'AbortError' ? ui.cancelled : ui.failed;
    } finally {
      controller = null;
      setBusy(false);
    }
  };

  buttons.forEach((button) => {
    button.hidden = false;
    button.addEventListener('click', () => run(button.dataset.zip));
  });
  if (cancelButton) {
    cancelButton.addEventListener('click', () => {
      if (controller) controller.abort();
    });
  }
  document.documentElement.classList.add('zip-ready');
})();
