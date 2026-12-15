const byId = id => document.getElementById(id);
const form = byId("extract-form");
const urlInput = byId("video-url");
const extractButton = byId("extract-button");
const extractLabel = byId("extract-label");
const clearButton = byId("clear-button");
const trackSelect = byId("track");
const trackLabel = byId("track-label");
const details = byId("video-details");
const title = byId("video-title");
const videoName = byId("video-name");
const part = byId("video-part");
const subtitle = byId("subtitle");
const lineCount = byId("line-count");
const placeholder = byId("reader-placeholder");
const readerMessage = byId("reader-message");
const readerLogin = byId("reader-login");
const reader = subtitle.closest("section");
const copyButton = byId("copy-button");
const copyLabel = byId("copy-label");
const copyFeedback = byId("copy-feedback");
const srtButton = byId("srt-button");
const status = byId("status");
const loginButton = byId("login-button");
const logoutButton = byId("logout-button");
const loginDialog = byId("login-dialog");
const qrImage = byId("qr-image");
const qrActions = byId("qr-actions");
const qrRefresh = byId("qr-refresh");
const loginStatus = byId("login-status");

let busy = false;
let accountKnown = false;
let result = null;
let requestNumber = 0;
let copyTimer;
let qrAttempt = 0;
let pollTimer;

async function api(path, options = {}) {
  const {method = "GET", body} = options;
  let response;
  try {
    response = await fetch(path, {
      method,
      mode: "same-origin",
      cache: "no-store",
      credentials: "same-origin",
      headers: {"X-Bili-Client": "web", ...(body && {"Content-Type": "application/json"})},
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(27000),
    });
  } catch {
    throw new Error("无法连接字幕服务，请检查网络连接后重试。");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.message || (response.status === 502 ? "字幕服务正在重启，请稍后再试。" : "服务暂时出错，请稍后再试。"));
    error.status = data.status;
    error.retryAfter = Number(response.headers.get("Retry-After")) || 0;
    throw error;
  }
  return data;
}

function setStatus(message, kind = "normal") {
  status.textContent = message;
  status.dataset.kind = kind;
}

function setActionFeedback(message, kind = "normal") {
  copyFeedback.textContent = message;
  copyFeedback.dataset.kind = kind;
}

function setAccount(signedIn) {
  accountKnown = true;
  byId("signed-in").hidden = !signedIn;
  loginButton.hidden = signedIn;
}

function setBusy(value) {
  busy = value;
  urlInput.readOnly = value;
  clearButton.disabled = value;
  extractButton.disabled = value;
  trackSelect.disabled = value;
  loginButton.disabled = value;
  reader.setAttribute("aria-busy", value);
  extractButton.setAttribute("aria-busy", value);
  extractLabel.textContent = value ? "正在提取…" : "提取并复制";
}

function setCopyState(state) {
  clearTimeout(copyTimer);
  copyButton.dataset.state = state;
  copyButton.setAttribute("aria-busy", state === "pending");
  copyButton.setAttribute("aria-disabled", !result || state === "pending");
  copyLabel.textContent = {pending: "复制中…", done: "已复制", idle: "复制字幕"}[state];
  if (state === "done") copyTimer = setTimeout(() => setCopyState("idle"), 2200);
}

function showPlaceholder(message, state = "empty") {
  placeholder.hidden = false;
  placeholder.dataset.state = state;
  readerMessage.textContent = message;
  readerLogin.hidden = state !== "login";
}

function clearResult(keepSource = false) {
  requestNumber++;
  if (busy) setBusy(false);
  result = null;
  if (!keepSource) {
    details.hidden = true;
    title.removeAttribute("href");
    title.removeAttribute("title");
    videoName.textContent = part.textContent = trackLabel.textContent = "";
    trackSelect.hidden = trackLabel.hidden = true;
    trackSelect.replaceChildren();
  }
  subtitle.value = "";
  subtitle.hidden = true;
  lineCount.textContent = "";
  setActionFeedback("");
  copyButton.disabled = srtButton.disabled = true;
  setCopyState("idle");
  showPlaceholder("提取后的字幕会显示在这里。");
}

function promptForTrack() {
  if (trackSelect.options[0]?.value) {
    trackSelect.prepend(new Option("选择字幕语言", "", true, true));
    trackSelect.options[0].disabled = true;
  }
  trackSelect.value = "";
}

function showVideo(data, requestedTrack) {
  if (!data.video) return;
  const {title: name, bvid, page, part: partName, url} = data.video;
  videoName.textContent = name;
  title.href = url;
  part.textContent = [bvid, `P${page}`, partName].filter(Boolean).join(" · ");
  title.title = `在 B 站打开：${name} · ${part.textContent}`;
  details.hidden = false;

  const options = data.tracks.map(({label, id, language}) => {
    const ai = language?.startsWith("ai-") && !/AI|自动生成/i.test(label);
    return new Option(ai ? `${label} · AI` : label, id);
  });
  trackSelect.replaceChildren(...options);
  if (data.status === "track_unavailable") {
    promptForTrack();
  } else if (data.selected || requestedTrack) {
    // Empty tracks have no `selected` in the response. Never show a different language.
    trackSelect.value = data.selected || requestedTrack;
  }
  trackSelect.hidden = trackSelect.length < 2;
  trackLabel.hidden = trackSelect.length !== 1;
  trackLabel.textContent = options[0]?.text || "";
}

function copyWithGesture(response, number) {
  if (!navigator.clipboard?.write || !window.ClipboardItem) return null;
  const text = response.then(data => {
    if (number !== requestNumber || data.status !== "ok" || !data.text) throw new Error("No subtitle to copy");
    return new Blob([data.text], {type: "text/plain"});
  });
  text.catch(() => {});
  try {
    return navigator.clipboard.write([new ClipboardItem({"text/plain": text})]).then(() => true, () => false);
  } catch {
    return null;
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

async function finishCopy(pending, number, automatic) {
  setCopyState("pending");
  setActionFeedback("");
  const copied = await pending;
  if (number !== requestNumber) return;
  setCopyState(copied ? "done" : "idle");
  if (copied) {
    setStatus("字幕已复制到剪贴板。", "success");
  } else if (automatic) {
    setStatus("已提取，自动复制未成功。请点「复制字幕」。");
  } else {
    subtitle.focus();
    subtitle.select();
    setStatus("字幕已提取。");
    setActionFeedback("浏览器未授权复制。文本已选中，请使用系统复制。", "error");
  }
}

async function extract(track) {
  if (busy) return;
  const query = urlInput.value.trim();
  if (!query) {
    urlInput.setCustomValidity("请输入视频链接或 BV 号。");
    urlInput.reportValidity();
    return;
  }
  const trigger = document.activeElement;
  // A readonly textarea can keep the software keyboard over the result on mobile.
  if (trigger === urlInput && matchMedia("(pointer: coarse)").matches) urlInput.blur();
  clearResult(Boolean(track));
  const number = requestNumber;
  setBusy(true);
  showPlaceholder("提取完成后会自动复制字幕。");
  // Keep the feedback row occupied so the language menu stays under the pointer.
  setStatus(track ? "正在切换字幕语言…" : "");

  const response = api("/api/extract", {method: "POST", body: {url: query, track}});
  // Reserve the user gesture immediately, but never block a new track on clipboard permission.
  const clipboard = copyWithGesture(response, number);
  try {
    const data = await response;
    if (number !== requestNumber) return;
    showVideo(data, track);
    if (data.status === "ok" && data.text) {
      result = data;
      subtitle.value = data.text;
      placeholder.hidden = true;
      subtitle.hidden = false;
      subtitle.scrollTop = 0;
      lineCount.textContent = `${data.text.split("\n").length} 行`;
      copyButton.disabled = srtButton.disabled = false;
      setStatus("字幕已提取，正在复制…");
      finishCopy(clipboard || copyText(data.text), number, true);
    } else if (data.status === "login_required") {
      setAccount(false);
      showPlaceholder("登录 B 站后可查看这条视频的字幕。", "login");
      setStatus("请先登录 B 站，再点「提取并复制」。");
    } else if (data.status === "track_unavailable") {
      showPlaceholder("请重新选择字幕语言。");
      setStatus("所选字幕轨已不可用。");
    } else {
      const unavailable = data.status !== "no_subtitle";
      const text = unavailable ? "暂未获取到字幕，请重试。" : trackSelect.hidden
        ? "当前分 P 没有可提取的字幕。" : "当前字幕轨为空，请切换字幕语言。";
      showPlaceholder(unavailable ? "暂时无法预览。" : "暂无字幕可预览。", unavailable ? "error" : "empty");
      setStatus(text, unavailable ? "error" : "normal");
    }
  } catch (error) {
    if (number !== requestNumber) return;
    if (error.status === "login_required") {
      setAccount(false);
      trackSelect.hidden = true;
      showPlaceholder("请重新登录 B 站。", "login");
    } else {
      if (track) promptForTrack();
      showPlaceholder(track ? "语言切换失败，请重新选择。" : "字幕提取失败，请重试。", "error");
    }
    setStatus(error.message, "error");
  } finally {
    if (number === requestNumber) {
      setBusy(false);
      if (document.activeElement === document.body && !loginDialog.open) {
        if (trigger === trackSelect && !trackSelect.hidden) trackSelect.focus({preventScroll: true});
        else if (trigger === trackSelect || trigger === extractButton || trigger === urlInput) extractButton.focus();
      }
    }
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  extract(null);
});
extractButton.disabled = false;
urlInput.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.isComposing && event.keyCode !== 229 && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
urlInput.addEventListener("invalid", event => {
  event.preventDefault();
  urlInput.setAttribute("aria-invalid", "true");
  setStatus("请输入视频链接或 BV 号。", "error");
  urlInput.focus();
});
function inputChanged() {
  urlInput.setCustomValidity("");
  urlInput.removeAttribute("aria-invalid");
  clearButton.hidden = !urlInput.value;
  clearResult();
  setStatus("");
}
urlInput.addEventListener("input", inputChanged);
clearButton.addEventListener("click", () => {
  urlInput.value = "";
  inputChanged();
  urlInput.focus();
});
trackSelect.addEventListener("change", () => extract(trackSelect.value));
copyButton.addEventListener("click", () => {
  if (result && copyButton.dataset.state !== "pending") {
    finishCopy(copyText(result.text), requestNumber, false);
  }
});

srtButton.addEventListener("click", () => {
  if (!result) return;
  const file = new Blob([result.srt], {type: "application/x-subrip;charset=utf-8"});
  const href = URL.createObjectURL(file);
  const download = document.createElement("a");
  download.href = href;
  download.download = `${result.video.bvid}-P${result.video.page}-${result.selected}.srt`;
  download.click();
  setActionFeedback("已发起 SRT 下载。", "success");
  setTimeout(() => URL.revokeObjectURL(href), 1000);
});

function stopPolling() {
  clearTimeout(pollTimer);
  qrAttempt++;
}

function showExpired(message) {
  const wasInActions = qrActions.contains(document.activeElement);
  loginStatus.dataset.kind = "error";
  loginStatus.textContent = message;
  qrImage.hidden = true;
  qrActions.hidden = true;
  qrRefresh.hidden = false;
  if (wasInActions) qrRefresh.focus();
}

async function startLogin() {
  stopPolling();
  const attempt = qrAttempt;
  const current = () => loginDialog.open && qrAttempt === attempt;
  if (document.activeElement === qrRefresh) byId("close-login").focus();
  qrImage.hidden = true;
  qrActions.hidden = true;
  qrRefresh.hidden = true;
  loginStatus.dataset.kind = "normal";
  loginStatus.textContent = "正在请求登录二维码…";
  try {
    const challenge = await api("/api/login/start", {method: "POST"});
    if (!current()) return;
    qrImage.src = challenge.image;
    byId("qr-open").href = challenge.url;
    byId("qr-save").href = challenge.image;
    qrImage.hidden = false;
    qrActions.hidden = false;
    loginStatus.textContent = "等待扫描二维码。";
    const deadline = Date.now() + challenge.expires_in * 1000;

    async function poll() {
      if (!current()) return;
      if (Date.now() >= deadline) {
        showExpired("二维码已过期，请刷新。");
        return;
      }
      let delay = 2400;
      try {
        const data = await api("/api/login/poll", {method: "POST"});
        if (!current()) return;
        if (data.status === "signed_in") {
          setAccount(true);
          if (!readerLogin.hidden) showPlaceholder("请重新提取字幕。");
          loginDialog.close();
          setStatus("B 站已登录。可以提取字幕了。", "success");
          (urlInput.value.trim() ? extractButton : urlInput).focus();
          return;
        }
        if (data.status === "expired") {
          showExpired("二维码已过期，请刷新。");
          return;
        }
        if (data.status === "waiting_confirm") {
          loginStatus.textContent = "已扫码，请在哔哩哔哩 App 内确认。";
        }
      } catch (error) {
        if (!current()) return;
        if (error.status === "login_response") {
          showExpired(error.message);
          return;
        }
        delay = Math.max(4500, (error.retryAfter || 0) * 1000);
        loginStatus.textContent = "登录状态暂时无法获取，正在重试。";
      }
      pollTimer = setTimeout(poll, delay);
    }

    pollTimer = setTimeout(poll, 2400);
  } catch (error) {
    if (current()) showExpired(error.message);
  }
}

function openLogin(event) {
  event.currentTarget.focus({preventScroll: true});
  loginDialog.showModal();
  startLogin();
}
loginButton.addEventListener("click", openLogin);
readerLogin.addEventListener("click", openLogin);
qrRefresh.addEventListener("click", startLogin);
loginDialog.addEventListener("close", () => {
  if (!loginDialog.open) stopPolling();
});
logoutButton.addEventListener("click", async () => {
  logoutButton.disabled = true;
  try {
    await api("/api/logout", {method: "POST"});
    setAccount(false);
    clearResult();
    setStatus("当前浏览器已退出 B 站登录。");
    if (document.activeElement === document.body) loginButton.focus();
  } catch (error) {
    setStatus(error.message, "error");
  } finally {
    logoutButton.disabled = false;
  }
});

const incoming = new URLSearchParams(location.hash.slice(1)).get("video");
if (incoming) {
  urlInput.value = incoming.slice(0, 2048);
  clearButton.hidden = false;
  history.replaceState(null, "", location.pathname + location.search);
}
api("/api/session").then(data => {
  if (!accountKnown) setAccount(data.signed_in);
}).catch(error => {
  if (accountKnown) return;
  setAccount(false);
  if (!status.textContent) setStatus(error.message, "error");
});
