export async function submit(draft) {
  const body = {order: draft.order};
  const response = await fetch("/api/orders", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body)
  });
  return response.json();
}
