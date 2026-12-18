// Read the page the person already has open. Do not navigate or fetch other sites.
function absoluteUrl(value) {
  try {
    return new URL(value, location.href).href;
  } catch (_error) {
    return "";
  }
}

function isContentImage(url) {
  if (!url.startsWith("http://") && !url.startsWith("https://")) return false;
  const lower = url.toLowerCase();
  if (lower.includes(".svg") || lower.startsWith("data:")) return false;
  const skip = ["sprite", "icon", "logo", "pixel", "tracking", "badge"];
  return !skip.some((word) => lower.includes(word));
}

function collectImages() {
  const found = [];
  const push = (value) => {
    const url = absoluteUrl(value);
    if (isContentImage(url) && !found.includes(url)) found.push(url);
  };
  const og = document.querySelector('meta[property="og:image"]');
  if (og) push(og.getAttribute("content") || "");
  for (const image of document.images) {
    const width = image.naturalWidth || image.width || 0;
    const height = image.naturalHeight || image.height || 0;
    if (width && height && (width < 200 || height < 150)) continue;
    push(image.currentSrc || image.src || "");
    if (found.length >= 8) break;
  }
  return found.slice(0, 8);
}

function collectPhone() {
  const tel = document.querySelector('a[href^="tel:"]');
  if (tel) {
    return decodeURIComponent(tel.getAttribute("href").replace(/^tel:/i, "")).trim();
  }
  const match = (document.body.innerText || "").match(/\+\d[\d\s().-]{7,}\d/);
  return match ? match[0].replace(/\s+/g, " ").trim() : "";
}

function capturePage() {
  const text = (document.body.innerText || "").replace(/\n{3,}/g, "\n\n").trim().slice(0, 12000);
  return {
    page_url: location.href,
    title: document.title || "",
    text,
    phone: collectPhone(),
    image_urls: collectImages(),
  };
}
