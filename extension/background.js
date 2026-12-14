const HOST = "com.open_in_brave.host";
const WEB_URLS = ["http://*/*", "https://*/*"];

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "link",
      title: "Open in Brave",
      contexts: ["link"],
      targetUrlPatterns: WEB_URLS,
    });
    chrome.contextMenus.create({
      id: "page",
      title: "Open current page in Brave",
      contexts: ["page"],
      documentUrlPatterns: WEB_URLS,
    });
  });
});

function isWebUrl(url) {
  if (typeof url !== "string" || !/^https?:\/\/[^/\\?#]/i.test(url) ||
      /[\s\x00-\x1f\x7f"]/.test(url)) {
    return false;
  }
  try {
    return Boolean(new URL(url).hostname);
  } catch {
    return false;
  }
}

function showStatus(error) {
  if (error) console.error("Open in Brave:", error);
  chrome.action.setBadgeText({ text: error ? "!" : "" });
  chrome.action.setTitle({ title: error || chrome.runtime.getManifest().action.default_title });
}

chrome.contextMenus.onClicked.addListener(async (info) => {
  let url;
  if (info.menuItemId === "link") url = info.linkUrl;
  else if (info.menuItemId === "page") url = info.pageUrl;
  else return;

  if (!isWebUrl(url)) return showStatus("Only HTTP and HTTPS URLs are supported.");

  try {
    // Forward Chrome's original string, including the query and fragment.
    const reply = await chrome.runtime.sendNativeMessage(HOST, { url });
    showStatus(reply?.ok ? "" : reply?.error || "Brave could not be opened.");
  } catch {
    showStatus("Cannot reach the helper. Double-click Setup.cmd in the Open in Brave folder.");
  }
});
