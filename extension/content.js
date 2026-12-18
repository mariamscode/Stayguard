/* Read the already open tab. Do not request any other page.
   Skip words must match stayguard/photos.py. */
(function stayguardCollectPage() {
  var SKIP = [
    "sprite",
    "icon",
    "logo",
    "pixel",
    "tracking",
    "badge",
    "michelin",
    "award",
    "best-hotels",
    "best_hotels",
    "best-hotel",
  ];

  function absolute(url) {
    try {
      return new URL(url, location.href).href;
    } catch (error) {
      return "";
    }
  }

  function usable(url) {
    var full = absolute(url);
    if (!/^https?:\/\//i.test(full)) {
      return "";
    }
    var path = full.split("?")[0].toLowerCase();
    if (path.endsWith(".svg")) {
      return "";
    }
    var lower = full.toLowerCase();
    for (var i = 0; i < SKIP.length; i += 1) {
      if (lower.indexOf(SKIP[i]) !== -1) {
        return "";
      }
    }
    return full;
  }

  var images = [];

  function add(url) {
    var full = usable(url);
    if (!full || images.indexOf(full) !== -1 || images.length >= 8) {
      return;
    }
    images.push(full);
  }

  var og = document.querySelector('meta[property="og:image"]');
  if (og) {
    add(og.getAttribute("content"));
  }
  var nodes = document.images || [];
  for (var n = 0; n < nodes.length; n += 1) {
    var img = nodes[n];
    var width = img.naturalWidth || img.width || 0;
    var height = img.naturalHeight || img.height || 0;
    if (width && height && (width < 200 || height < 150)) {
      continue;
    }
    add(img.currentSrc || img.src);
  }

  var phone = "";
  var tel = document.querySelector('a[href^="tel:"]');
  if (tel) {
    phone = (tel.getAttribute("href") || "").replace(/^tel:/i, "").trim();
  }
  var text = "";
  if (document.body) {
    text = (document.body.innerText || "").trim().slice(0, 12000);
  }
  if (!phone) {
    var match = text.match(/\+\d[\d\s().-]{6,}\d/);
    if (match) {
      phone = match[0];
    }
  }

  window.__stayguardSnapshot = {
    url: location.href,
    title: document.title || "",
    text: text,
    phone: phone,
    image_urls: images,
  };
})();
