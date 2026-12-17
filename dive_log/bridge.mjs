// Private stdin/stdout adapter for the pinned upstream PADI-MCP logbook service.
import { createInterface } from "node:readline";
import { loadConfig } from "/opt/padi/dist/config.js";
import { createServices, closeServices } from "/opt/padi/dist/server.js";
import { createDiveShape } from "/opt/padi/dist/logbook/service.js";
import { z } from "/opt/padi/node_modules/zod/index.js";

let services;
for await (const line of createInterface({input: process.stdin})) {
  try {
    const {command, args} = JSON.parse(line);
    let result;
    if (command === "connect") {
      const config = loadConfig({PADI_EMAIL: args.email, PADI_PASSWORD: args.password,
        PADI_UNITS: "metric", PADI_API_MODE: "auto", PADI_READ_ONLY: args.write ? "false" : "true"});
      services = createServices(config);
      const account = await services.logbook.account();
      result = {account: String(account.affiliateId ?? "")};
    } else if (command === "export") {
      const part = await services.logbook.exportDives({format:"json",units:"metric",limit:500,offset:args.offset});
      result = {total:part.total, next:part.next_offset ?? null, dives:JSON.parse(part.content)};
    } else if (command === "create") {
      result = await services.logbook.createDive(z.object(createDiveShape).strict().parse(args));
    } else {
      throw Error();
    }
    process.stdout.write(JSON.stringify({result})+"\n");
  } catch {
    // Upstream errors can contain account or dive data. Keep IPC responses generic.
    process.stdout.write(JSON.stringify({error:true})+"\n");
  }
}
if (services) await closeServices(services);
