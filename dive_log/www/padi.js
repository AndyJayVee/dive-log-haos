"use strict";
const el = id => document.getElementById(id);
async function api(name, data) {
  const options = data === undefined ? {} : {
    method: "POST", headers: {"X-Dive-Log":"1","Content-Type":"application/json"}, body: JSON.stringify(data)
  };
  const response = await fetch("api/"+name, options);
  if (!response.ok) throw Error((await response.text()).slice(0,300) || "The request failed.");
  return response.json();
}
function showDives(dives) {
  const archive = el("archive");
  archive.replaceChildren();
  if (!dives.length) archive.textContent = "Your saved dives will appear here.";
  for (const dive of dives) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    const text = document.createElement("div");
    summary.textContent = dive.title;
    text.style.whiteSpace = "pre-wrap";
    text.textContent = dive.text;
    details.append(summary,text);
    archive.append(details);
  }
}
function action(button, handler) {
  el(button).onclick = async () => {
    el(button).disabled = true;
    try { await handler(); }
    catch (error) { el("status").textContent = error.message; }
    finally { el(button).disabled = false; }
  };
}
action("open",async () => {
  el("status").textContent = "Opening the PADI browser…";
  const {ticket} = await api("open",{});
  const relay = new URL("screen",location.href);
  relay.searchParams.set("ticket",ticket);
  const viewer = new URL("desktop/vnc.html",location.href);
  viewer.search = new URLSearchParams({autoconnect:"1",resize:"scale",reconnect:"0",path:relay.pathname.slice(1)+relay.search});
  el("screen").src = viewer;
  el("scrollControls").hidden = el("screen").hidden = el("read").hidden = el("close").hidden = false;
  el("status").textContent = "Open a dive in Logbook. You can also select just the text you want to keep.";
});
for (const [button, direction] of [["scrollUp", "up"], ["scrollDown", "down"]]) {
  action(button, async () => {
    const {moved} = await api("scroll", {direction});
    el("status").textContent = moved ? "" : "No further scrolling in this direction.";
  });
}
action("read",async () => {
  const {text} = await api("preview",{});
  el("details").value = text;
  el("name").value = "";
  el("review").hidden = false;
  el("name").focus();
});
action("save",async () => {
  showDives(await api("dives",{title:el("name").value,text:el("details").value}));
  el("review").hidden = true;
  el("status").textContent = "Saved on Home Assistant. You can now open another dive.";
});
action("close",async () => {
  await api("close",{});
  el("screen").src = "about:blank";
  el("scrollControls").hidden = el("screen").hidden = el("read").hidden = el("close").hidden = true;
  el("status").textContent = "PADI session closed.";
});
api("dives").then(showDives).catch(error=>{el("status").textContent=error.message;});
