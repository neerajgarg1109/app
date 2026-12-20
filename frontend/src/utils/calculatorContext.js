// Static calculator pages embed the same app as the hash routes. Only read a
// card slug from the containing page when the tool is embedded on our origin.
export function calculatorContext(search) {
  const params = new URLSearchParams(search);
  const embedded = params.get("embedded") === "1";
  let id = params.get("card");
  if (!id && embedded && window.parent !== window) {
    try {
      id = new URLSearchParams(window.parent.location.search).get("card");
    } catch {
      // A third-party embed cannot share its URL with this frame.
    }
  }
  return { embedded, cardId: id && /^[a-z0-9-]+$/i.test(id) ? id : null };
}
