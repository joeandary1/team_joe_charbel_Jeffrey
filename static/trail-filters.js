/* Live trail filter on the "All trails" page (members only).
   The server already renders the filtered result, so this only makes changes
   instant: it shows/hides cards, updates the count and keeps the address bar
   in sync so a filtered page can be bookmarked or shared. */
(() => {
  const form = document.querySelector("[data-trail-filter]");
  const list = document.querySelector("[data-tf-list]");
  if (!form || !list) return;

  const items = Array.from(list.children);
  const count = form.querySelector("[data-tf-count]");
  const clear = form.querySelector("[data-tf-clear]");
  const empty = document.querySelector("[data-tf-empty]");
  const ranges = {
    km: form.querySelector("[data-tf-range=km]"),
    hours: form.querySelector("[data-tf-range=hours]")
  };
  const outputs = {
    km: form.querySelector("[data-tf-out=km]"),
    hours: form.querySelector("[data-tf-out=hours]")
  };
  const top = {km: Number(form.dataset.maxKm), hours: Number(form.dataset.maxHours)};
  const unit = {km: " km", hours: " h"};

  // The slider's highest position means "no limit".
  const limit = key => {
    const value = Number(ranges[key].value);
    return value >= top[key] ? null : value;
  };

  function apply() {
    const levels = Array.from(form.querySelectorAll("input[name=difficulty]:checked"), box => box.value);
    const maxKm = limit("km");
    const maxHours = limit("hours");

    let shown = 0;
    for (const item of items) {
      const ok = (!levels.length || levels.includes(item.dataset.level)) &&
                 (maxKm === null || Number(item.dataset.km) <= maxKm) &&
                 (maxHours === null || Number(item.dataset.hours) <= maxHours);
      item.hidden = !ok;
      if (ok) shown++;
    }

    for (const key of ["km", "hours"]) {
      const value = limit(key);
      outputs[key].textContent = value === null ? "Any" : value + unit[key];
      // Filled part of the slider track (styled in trail-filters.css).
      const r = ranges[key];
      r.style.setProperty("--fill", ((r.value - r.min) / (r.max - r.min) * 100) + "%");
    }

    const active = levels.length || maxKm !== null || maxHours !== null;
    count.textContent = "Showing " + shown + " of " + items.length + " trails";
    clear.hidden = !active;
    empty.hidden = shown > 0;

    // Keep the address bar in step, leaving out filters that are off.
    const params = new URLSearchParams();
    const q = form.querySelector("input[name=q]");
    if (q && q.value) params.set("q", q.value);
    const near = form.querySelector("input[name=near]");     // keep "nearest first"
    if (near && near.value) params.set("near", near.value);
    levels.forEach(level => params.append("difficulty", level));
    if (maxKm !== null) params.set("max_km", maxKm);
    if (maxHours !== null) params.set("max_hours", maxHours);
    const query = params.toString();
    history.replaceState(null, "", location.pathname + (query ? "?" + query : ""));
  }

  function reset(event) {
    event.preventDefault();
    form.querySelectorAll("input[name=difficulty]").forEach(box => { box.checked = false; });
    ranges.km.value = ranges.km.max;
    ranges.hours.value = ranges.hours.max;
    apply();
    form.querySelector("input[name=difficulty]").focus();
  }

  form.addEventListener("input", apply);
  form.addEventListener("change", apply);
  form.addEventListener("submit", event => { event.preventDefault(); apply(); });
  clear.addEventListener("click", reset);
  document.querySelector("[data-tf-clear-link]")?.addEventListener("click", reset);
  apply();
})();
