import {place} from "./checkout.mjs";

globalThis.fetch = async (url, {body}) => {
  console.log("POST", url, body);
  return {json: () => ({mock: true})};
};
await place({order: "s17", tag: "lilac", note: "staff only"});
await place({order: "s18"});
