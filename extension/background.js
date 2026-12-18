/* Keep the check alive after the popup closes. */
chrome.runtime.onMessage.addListener(function (message, _sender, sendResponse) {
  if (!message || message.type !== "check-page") {
    return;
  }
  runCheck().then(sendResponse);
  return true;
});

function badge(text) {
  chrome.action.setBadgeBackgroundColor({ color: "#1D4ED8" });
  return chrome.action.setBadgeText({ text: text });
}

function runCheck() {
  return chrome.tabs.query({ active: true, lastFocusedWindow: true }).then(function (tabs) {
    var tab = tabs && tabs[0];
    if (!tab || !tab.id) {
      return badge("!").then(function () {
        return { ok: false, message: "No open tab." };
      });
    }
    if (!/^https?:\/\//i.test(tab.url || "")) {
      return badge("!").then(function () {
        return {
          ok: false,
          message: "This page cannot be read. Open a normal website, then click again.",
        };
      });
    }
    return chrome.scripting
      .executeScript({ target: { tabId: tab.id }, files: ["content.js"] })
      .then(function () {
        return chrome.scripting.executeScript({
          target: { tabId: tab.id },
          func: function () {
            return window.__stayguardSnapshot || null;
          },
        });
      })
      .then(function (got) {
        var snapshot = got && got[0] && got[0].result;
        if (!snapshot) {
          return badge("!").then(function () {
            return { ok: false, message: "No content was read." };
          });
        }
        return fetch("http://127.0.0.1:8510/snapshot", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(snapshot),
        }).then(function (response) {
          if (!response.ok) {
            return badge("!").then(function () {
              return { ok: false, message: "The bridge on port 8510 did not respond." };
            });
          }
          return badge("OK").then(function () {
            return { ok: true, message: "Saved. In StayGuard, choose Open page." };
          });
        });
      })
      .catch(function (error) {
        var text = String((error && error.message) || error || "");
        var message = /failed to fetch|networkerror/i.test(text)
          ? "The bridge on port 8510 is not running."
          : "This page cannot be read.";
        return badge("!").then(function () {
          return { ok: false, message: message };
        });
      });
  });
}
