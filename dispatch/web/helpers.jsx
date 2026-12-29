function boardKey(workspace, job) {
  return ["board", job];
}

function renderUnits(snapshot) {
  if (!snapshot) return "Loading";
  return snapshot.units ? String(snapshot.units) : "";
}
