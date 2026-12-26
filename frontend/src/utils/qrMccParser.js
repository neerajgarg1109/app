const clean = (value) => String(value || "").trim();
const field = (params, key) => params.get(key) || params.get(key.toUpperCase()) || "";
let decoderPromise;

function loadDecoder() {
  if (!decoderPromise) decoderPromise = import("jsqr").then((module) => module.default || module);
  return decoderPromise;
}
export const getQrDecoder = loadDecoder;

function maskVpa(value) {
  const text = clean(value);
  const at = text.indexOf("@");
  if (at < 0) return text;
  const local = text.slice(0, at);
  return `${local.length <= 2 ? `${local[0] || ""}*` : `${local.slice(0, 2)}***`}${text.slice(at)}`;
}

export function parseEmvTlv(payload) {
  // TLV field lengths are character based here; merchant names may contain spaces.
  const text = clean(payload);
  if (!text.startsWith("000201")) return null;
  const tags = {};
  let offset = 0;
  while (offset + 4 <= text.length) {
    const id = text.slice(offset, offset + 2);
    const rawLength = text.slice(offset + 2, offset + 4);
    if (!/^\d{2}$/.test(id) || !/^\d{2}$/.test(rawLength)) break;
    const length = Number(rawLength);
    const start = offset + 4;
    const end = start + length;
    if (end > text.length) break;
    tags[id] = text.slice(start, end);
    offset = end;
    if (id === "63") break; // CRC is terminal and not needed for MCC lookup.
  }
  if (!tags["00"] || !tags["52"]) return { type: "bharatqr", tags, mcc: "", merchant: tags["59"] || "", city: tags["60"] || "", status: "missing-mcc" };
  const mcc = /^\d{4}$/.test(tags["52"]) ? tags["52"] : "";
  return { type: "bharatqr", tags, mcc, merchant: tags["59"] || "", city: tags["60"] || "", status: !mcc || mcc === "0000" ? "missing-mcc" : "parsed" };
}

export function parseQrMccPayload(payload) {
  const text = clean(payload);
  if (!text) return { type: "empty", status: "empty", raw: "" };
  if (/^https?:\/\//i.test(text)) return { type: "dynamic-url", status: "dynamic", raw: text, mcc: undefined };

  if (/^upi:\/\//i.test(text)) {
    let params;
    try { params = new URL(text).searchParams; }
    catch { params = new URLSearchParams(text.split("?")[1] || ""); }
    const rawMcc = field(params, "mc").replace(/\D/g, "");
    const mcc = /^\d{4}$/.test(rawMcc) ? rawMcc : "";
    return {
      type: "upi", status: !mcc || mcc === "0000" ? "missing-mcc" : "parsed", raw: text, mcc,
      payeeVpa: maskVpa(field(params, "pa")), payeeName: field(params, "pn"),
      amount: field(params, "am"), orgid: field(params, "orgid"),
    };
  }

  const emv = parseEmvTlv(text);
  if (emv) return { ...emv, raw: text };
  return { type: "text", status: "unrecognized", raw: text };
}

export async function decodeQrImage(file) {
  if (!file || !/^image\/(png|jpeg|webp|bmp|gif)$/i.test(file.type || "")) {
    throw new Error("Choose a PNG, JPG, WebP or other supported image file.");
  }
  let bitmap = null;
  let objectUrl = "";
  try {
    let imageSource;
    let sourceWidth;
    let sourceHeight;
    if (typeof createImageBitmap === "function") {
      bitmap = await createImageBitmap(file);
      imageSource = bitmap;
      sourceWidth = bitmap.width;
      sourceHeight = bitmap.height;
    } else {
      // HTMLImageElement fallback keeps image decoding available in older Safari.
      objectUrl = URL.createObjectURL(file);
      const image = new Image();
      image.src = objectUrl;
      await new Promise((resolve, reject) => {
        image.onload = resolve;
        image.onerror = () => reject(new Error("This image could not be opened in the browser."));
      });
      imageSource = image;
      sourceWidth = image.naturalWidth;
      sourceHeight = image.naturalHeight;
    }
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 1800 / Math.max(sourceWidth, sourceHeight));
    canvas.width = Math.max(1, Math.round(sourceWidth * scale));
    canvas.height = Math.max(1, Math.round(sourceHeight * scale));
    const context = canvas.getContext("2d", { willReadFrequently: true });
    context.drawImage(imageSource, 0, 0, canvas.width, canvas.height);
    const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
    const jsQR = await loadDecoder();
    const result = jsQR(pixels.data, pixels.width, pixels.height, { inversionAttempts: "attemptBoth" });
    if (!result?.data) throw new Error("No QR code was found. Try a sharper, uncropped image.");
    return result.data;
  } finally {
    bitmap?.close?.();
    if (objectUrl) URL.revokeObjectURL(objectUrl);
  }
}
