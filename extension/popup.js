const status = document.getElementById("status");

document.getElementById("check").addEventListener("click", async () => {
  status.textContent = "Reading the open page…";
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) {
    status.textContent = "No open tab.";
    return;
  }
  let captured;
  try {
    await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      files: ["content.js"],
    });
    const [call] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => capturePage(),
    });
    captured = call && call.result;
  } catch (error) {
    status.textContent = "This page cannot be read. Open the listing tab and try again.";
    return;
  }
  if (!captured || !captured.text) {
    status.textContent = "The page has no readable text.";
    return;
  }
  try {
    const response = await fetch("http://127.0.0.1:8510/snapshot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(captured),
    });
    if (!response.ok) throw new Error("inbox rejected the page");
    status.textContent = "Sent. In StayGuard, click Use captured page.";
  } catch (_error) {
    status.textContent = "StayGuard inbox is not running. Start: python extension/bridge.py";
  }
});
