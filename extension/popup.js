var button = document.getElementById("send");
var status = document.getElementById("status");

button.addEventListener("click", function () {
  status.textContent = "Reading the open tab…";
  chrome.tabs.query({ active: true, currentWindow: true }, function (tabs) {
    var tab = tabs && tabs[0];
    if (!tab || !tab.id) {
      status.textContent = "No open tab.";
      return;
    }
    chrome.scripting.executeScript(
      { target: { tabId: tab.id }, files: ["content.js"] },
      function () {
        if (chrome.runtime.lastError) {
          status.textContent = "This page cannot be read.";
          return;
        }
        chrome.scripting.executeScript(
          {
            target: { tabId: tab.id },
            func: function () {
              return window.__stayguardSnapshot || null;
            },
          },
          function (got) {
            var snapshot = got && got[0] && got[0].result;
            if (!snapshot) {
              status.textContent = "No content was read.";
              return;
            }
            fetch("http://127.0.0.1:8510/snapshot", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(snapshot),
            })
              .then(function (response) {
                status.textContent = response.ok
                  ? "Saved. In StayGuard, choose Open page."
                  : "The bridge on port 8510 did not respond.";
              })
              .catch(function () {
                status.textContent = "The bridge on port 8510 is not running.";
              });
          }
        );
      }
    );
  });
});
