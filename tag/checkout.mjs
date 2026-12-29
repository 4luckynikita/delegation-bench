import { submit } from "./transport.mjs";

export async function place(form) {
  const receipt = await submit({order: form.order, tag: form.tag, note: form.note});
  return receipt;
}
