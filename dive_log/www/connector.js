"use strict";
const padiStatus = byId("padiStatus");
const connectForm = byId("padiConnect");
const writeForm = byId("writeForm");
let selectedDive;
async function connectorApi(path, body) {
  const options = body === undefined ? {} : {method:"POST",
    headers:{"Content-Type":"application/json","X-Dive-Log":"1"}, body:JSON.stringify(body)};
  const response = await fetch("api/padi/"+path, options);
  if (!response.ok) throw Error((await response.text()).slice(0,320));
  return response.json();
}
async function loadPadi() {
  const {dives, connected, write} = await connectorApi("stored");
  canWritePadi = connected && write;
  connectForm.hidden = connected;
  byId("padiDisconnect").hidden = !connected;
  byId("padiImport").disabled = !connected;
  const records = byId("padiRecords");
  records.replaceChildren();
  for (const dive of dives) {
    const row = document.createElement("details");
    const title = document.createElement("summary");
    title.textContent = [dive.date, dive.title || dive.location].filter(Boolean).join(" · ");
    const content = document.createElement("pre");
    content.textContent = JSON.stringify(dive,null,2);
    row.append(title,content);
    records.append(row);
  }
  importedDives = dives.map(d => ({date:d.date, time:(d.time_in || "").slice(0,5),
    site:d.location || "",minutes:String(d.bottom_time_min ?? ""),depth:String(d.max_depth ?? "")}));
  render();
  return dives.length;
}
async function perform(button, message, work) {
  button.disabled = true;
  padiStatus.textContent = message;
  try { padiStatus.textContent = await work(); }
  catch (error) { padiStatus.textContent = error.message; }
  finally {button.disabled = false;}
}
connectForm.onsubmit = event => {
  event.preventDefault();
  const data = new FormData(connectForm);
  perform(event.submitter, "Connecting to PADI…", async () => {
    try {
      await connectorApi("connect",{email:data.get("email"),password:data.get("password"),write:data.has("write")});
    } finally { connectForm.elements.password.value = ""; }
    await loadPadi();
    return "Connected to PADI.";
  });
};
byId("padiImport").onclick = event => perform(event.currentTarget,"Importing your logbook…",async () => {
  const {count} = await connectorApi("import",{});
  await loadPadi();
  return count+" PADI dives imported.";
});
byId("padiDisconnect").onclick = event => perform(event.currentTarget,"Disconnecting…",async () => {
  await connectorApi("disconnect",{});
  await loadPadi();
  return "Disconnected. Imported dives are saved on Home Assistant.";
});
function openWriteDialog(dive) {
  selectedDive = dive;
  writeForm.reset();
  writeForm.elements.title.value = dive.site;
  byId("writeSummary").textContent = describe(dive);
  byId("writeDialog").showModal();
}
byId("writeCancel").onclick = () => byId("writeDialog").close();
writeForm.onsubmit = event => {
  event.preventDefault();
  const data = new FormData(writeForm);
  const dive = {...selectedDive,title:data.get("title"),kind:data.get("kind")};
  byId("writeDialog").close();
  padiStatus.scrollIntoView({block:"center"});
  perform(event.submitter,"Checking the logbook and saving this dive…",async () => {
    const {id} = await connectorApi("create",dive);
    await loadPadi();
    return "Saved in PADI (dive "+id+").";
  });
};
loadPadi().then(count => {if(count) padiStatus.textContent = count+" PADI dives saved locally.";})
  .catch(error => {padiStatus.textContent = error.message;});
