"""Small standalone ports of maintenance problems. Last entry is a scorer control."""

CASES = {
    "migration": [
        "Old linked screens show stale crops after upgrading to version 2. Fix migration.",
        "function fix(s){ return {...s, version:2}; }",
        "Handle linked and unlinked records. Input has version, linked, global and an array screens. Assignments have id, zoom, crop, fit, fill.",
        "Only pre-v2 linked records inherit the four framing fields. Keep each local id and extra fields. Do not mutate input. Running twice must be stable.",
        "Test the version before replacing it. Project framing from global onto each local object only when eligible.",
        "Destructure zoom,crop,fit,fill from s.global. Return a spread of s with version 2 and screens set to s.version<2 && s.linked ? s.screens.map(x=>({...x,zoom,crop,fit,fill})) : s.screens.",
        "const {zoom,crop,fit,fill}=s.global;return {...s,version:2,screens:s.version<2&&s.linked?s.screens.map(x=>({...x,zoom,crop,fit,fill})):s.screens};",
    ],
    "motion": [
        "Ribbon direction flips at reduced motion. Make motion smooth across every frame and loop, preserving still and full strength.",
        "function fix(phase,strength){ return [1-strength+strength*Math.cos(phase),strength*Math.sin(phase)]; }",
        "Return a unit x,y vector. Phase is radians over a loop. Strength ranges from 0 to 1.",
        "At zero return [1,0], at one follow phase. Intermediate strengths must visibly oscillate, with decreasing excursion toward zero, no jump at pi or the seam. Test each strength separately. Continuity across strength values is not required.",
        "A full winding cannot continuously deform to a point on a circle. Use a periodic angle for intermediate values, special case full.",
        "Set a to phase for strength===1, otherwise Math.PI*strength*Math.sin(phase). Return [Math.cos(a),Math.sin(a)].",
        "const a=strength===1?phase:Math.PI*strength*Math.sin(phase); return [Math.cos(a),Math.sin(a)];",
    ],
    "clock": [
        "Linked displays drift onto different frames at custom playback speeds. Repair shared frame timing.",
        "function fix(now,origin,speed,fps){ return Math.floor((now-origin)*speed*fps)/fps; }",
        "Return elapsed animation seconds. now and origin are shared wall clock seconds, fps is the display rate.",
        "Use wall-clock frame boundaries, preserve fractional speed, tolerate zero fps as one. Never round the origin.",
        "Quantize the absolute timestamp down before applying offset and speed.",
        "Let f=Math.max(1,fps). Return (Math.floor(now*f)/f-origin)*speed.",
        "const f=Math.max(1,fps);return (Math.floor(now*f)/f-origin)*speed;",
    ],
    "cleanup": [
        "Removing one item sometimes deletes another item’s shared media or unrelated neighboring files. Fix the deletion plan.",
        "function fix(target,remaining,files){ return files.filter(p=>p.startsWith(target.dir)); }",
        "Return relative paths to delete from files (strings). Each item has dir and path. remaining contains surviving items. Only consider the target file.",
        "Keep shared references even across different item ids. Ignore absent files and non-owned paths. Owned means exactly one file directly in target.dir. Inputs are canonical, no trailing slash on directories.",
        "Check exact references first, then compare the parent directory by splitting at the final slash.",
        "Return [target.path] only if files includes it, no remaining path equals it, and its slice before last slash equals target.dir with slash present. Else [].",
        'const p=target.path,i=p.lastIndexOf("/");return i>0&&p.slice(0,i)===target.dir&&files.includes(p)&&!remaining.some(r=>r.path===p)?[p]:[];',
    ],
    "retire": [
        "Deferred cleanup is deleting media edited after installation. Make it respect ownership.",
        "function fix(receipt,current){return Object.keys(receipt).filter(p=>p in current);}",
        "Return a list of retired paths to remove. Maps are path to stored or current content fingerprint. Ignore missing files.",
        "Any changed owned file cancels the entire batch. Ignore extra files. Keep receipt key order. Fingerprints are opaque strings including empty strings.",
        "Collect common own keys, validate all before returning any.",
        "Filter Object.keys(receipt) by Object.hasOwn(current,p). Return that array if every receipt[p]===current[p], otherwise [].",
        "const a=Object.keys(receipt).filter(p=>Object.hasOwn(current,p));return a.every(p=>receipt[p]===current[p])?a:[];",
    ],
    "drag": [
        "Slider sticks near the default value during drags. Fix snapping without losing the reset behavior.",
        "function fix(value,editing,center,radius){return Math.abs(value-center)<=radius?center:value;}",
        "editing is true throughout a live drag and false on commit. Return a numeric value.",
        "Live values must track exactly. At release snap inside the inclusive radius, including on either boundary. Leave outside values unchanged.",
        "Bypass the existing calculation while editing.",
        "Prepend if(editing) return value; and keep the current return.",
        "return !editing && Math.abs(value-center)<=radius?center:value;",
    ],
}
LEVELS = ["symptom", "scope", "gates", "algorithm", "mechanical"]


def ticket(case, level):
    symptom, source, *steps = CASES[case]
    return "\n".join([symptom, source, *steps[:level]])


def prompt(case, level):
    return (
        ticket(case, level)
        + "\nReturn only a complete replacement JavaScript function fix with the same signature. "
        "Use standard ECMAScript, no imports. Do not mutate inputs."
    )
