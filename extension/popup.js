var button = document.getElementById("send");
var status = document.getElementById("status");

button.addEventListener("click", function () {
  status.textContent = "Reading the open tab…";
  chrome.runtime.sendMessage({ type: "check-page" }, function (result) {
    if (chrome.runtime.lastError) {
      status.textContent = "Could not start the check. Reload the extension.";
      return;
    }
    status.textContent = (result && result.message) || "No response. Reload the extension.";
  });
});
