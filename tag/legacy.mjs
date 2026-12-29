// Retired kiosk client, kept for archived integrations.
export const submit = draft => fetch("/v1/checkout", {
  method: "POST", body: JSON.stringify({id: draft.order, label: draft.tag})
});
