/* Nearby restaurants for a trail, with LebTrails hiker reviews (members only).
   Data: GET  /trails/<id>/restaurants?radius=   places, nearest first, with rating summary
         GET  /restaurants/<id>                   reviews (marks the member's own)
         POST /restaurants/<id>/reviews           add   {restaurant_name, rating, comment}
         POST /reviews/<id>/edit                  edit  {rating, comment}
         POST /reviews/<id>/delete                delete
   Text from the API is always inserted with textContent, never as HTML. */
(() => {
  const app = document.querySelector(".eat-app");
  if (!app) return;

  const section = app.closest(".eat");
  const $ = sel => app.querySelector(sel);
  const status = $("[data-eat-status]");
  const layout = $("[data-eat-layout]");
  const list = $("[data-eat-list]");
  const detail = $("[data-eat-detail]");
  const mapEl = $("[data-eat-map]");
  const summary = section.querySelector("[data-eat-summary]");
  const radiusSelect = section.querySelector("[data-eat-radius]");
  const dialog = $("[data-eat-dialog]");
  const form = $("[data-eat-form]");
  const textarea = form.querySelector("textarea");
  const counter = $("[data-eat-count]");
  const formError = $("[data-eat-error]");
  const submit = $("[data-eat-submit]");

  const url = {
    places: radius => app.dataset.placesUrl + "?radius=" + radius,
    reviews: id => app.dataset.reviewsUrl.replace("RID", encodeURIComponent(id)),
    add: id => app.dataset.addUrl.replace("RID", encodeURIComponent(id)),
    edit: id => app.dataset.editUrl.replace(/\/0\/edit$/, "/" + id + "/edit"),
    remove: id => app.dataset.deleteUrl.replace(/\/0\/delete$/, "/" + id + "/delete")
  };

  let places = [];
  let selected = null;          // id of the selected place
  let reviews = new Map();      // id -> reviews response
  let request = 0;
  let detailRequest = 0;
  let editing = null;           // review being edited, or null for a new one

  // ---------- helpers ----------
  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value == null || value === false) continue;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children) if (child != null) node.append(child);
    return node;
  }
  const svg = path => {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.setAttribute("class", "eat-icon");
    s.innerHTML = path;   // static icon markup only
    return s;
  };
  const ICON = {
    fork: '<path d="M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 3c-1.7 1.2-2.5 3.4-2.5 6.5V14H17v7"/>',
    cup: '<path d="M4 9h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9zM16 10h1.5a2.5 2.5 0 0 1 0 5H16M8 3v3M12 3v3"/>',
    pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1 1 0 0 1-1 1A16 16 0 0 1 4 5a1 1 0 0 1 1-1z"/>',
    map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14"/>',
    pen: '<path d="M4 20l4-1L19 8l-3-3L5 16l-1 4zM14 7l3 3"/>'
  };

  async function api(href, options) {
    const response = await fetch(href, {
      ...options,
      headers: {Accept: "application/json", ...(options && options.body ? {"Content-Type": "application/json"} : {})}
    });
    // login_required answers an expired session with a redirect to the login page.
    if (response.redirected && new URL(response.url).pathname.startsWith("/login")) {
      throw new Error("Your session has expired. Please log in again.");
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
    return data;
  }

  const plural = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const kmLabel = km => km < 1 ? Math.round(km * 1000 / 10) * 10 + " m" : km.toFixed(2) + " km";
  const typeLabel = type => ({cafe: "Café", restaurant: "Restaurant"})[type] || "Place to eat";
  const cuisineLabel = text => text
    ? text.split(/[;,]/).map(s => s.trim().replace(/_/g, " ")).filter(Boolean)
        .map(s => s.charAt(0).toUpperCase() + s.slice(1)).join(", ")
    : "";
  const dateLabel = iso => new Intl.DateTimeFormat("en-GB", {day: "numeric", month: "short", year: "numeric"}).format(new Date(iso));
  const initials = name => {
    const parts = name.split(/[\s._-]+/).filter(Boolean);
    return ((parts[0] || "?")[0] + (parts[1] ? parts[1][0] : (parts[0] || "").slice(1, 2))).toUpperCase();
  };
  const stars = (value, cls) => el("span", {
    class: "eat-stars" + (cls ? " " + cls : ""), style: "--rating:" + Math.max(0, Math.min(5, value || 0)),
    role: "img", "aria-label": (Math.round((value || 0) * 10) / 10) + " out of 5 stars"
  }, "★★★★★");
  const byId = id => places.find(p => p.id === id);

  // ---------- loading places ----------
  function setStatus(text, kind) {
    status.replaceChildren(text);
    status.className = "eat-status" + (kind ? " is-" + kind : "");
    status.hidden = !text;
  }

  async function loadPlaces() {
    const id = ++request;
    const radius = Number(radiusSelect.value);
    layout.hidden = true;
    setStatus("Finding places to eat near the trailhead…", "loading");
    section.setAttribute("aria-busy", "true");
    try {
      const data = await api(url.places(radius));
      if (id !== request) return;
      places = data.restaurants || [];
      reviews = new Map();
      summary.textContent = places.length
        ? plural(places.length, "place") + " within " + radius / 1000 + " km of the trailhead."
        : "No places found within " + radius / 1000 + " km of the trailhead.";
      if (!places.length) {
        setStatus("No restaurants or cafés are mapped within " + radius / 1000 + " km of the trailhead." +
          (radius < 5000 ? " Try a larger search radius." : ""), "empty");
        return;
      }
      setStatus("");
      layout.hidden = false;
      renderList();
      drawMap(data.start);
      select(places[0].id, {focus: false});
    } catch (error) {
      if (id !== request) return;
      setStatus(error.message, "error");
      status.append(" ", el("button", {type: "button", class: "eat-retry", text: "Try again", onclick: loadPlaces}));
    } finally {
      if (id === request) section.removeAttribute("aria-busy");
    }
  }

  radiusSelect.addEventListener("change", loadPlaces);

  // ---------- list ----------
  function renderList() {
    list.replaceChildren(...places.map((p, i) => el("li", {},
      el("button", {type: "button", class: "eat-item", "data-id": p.id, "aria-pressed": "false",
                    onclick: () => select(p.id, {focus: true})},
        el("span", {class: "eat-num", "aria-hidden": "true", text: String(i + 1)}),
        el("span", {class: "eat-item-text"},
          el("span", {class: "eat-item-name", dir: "auto", text: p.name}),
          el("span", {class: "eat-item-dist", text: kmLabel(p.distance_km) + " from trailhead"})),
        itemRating(p)))));
  }

  function itemRating(p) {
    return p.total_reviews
      ? el("span", {class: "eat-item-rating"}, el("span", {class: "eat-star", "aria-hidden": "true", text: "★"}),
          el("span", {class: "sr-only", text: "Rated "}), p.average_rating.toFixed(1))
      : el("span", {class: "eat-item-rating is-none", text: "Unrated"});
  }

  function refreshItem(p) {
    const button = list.querySelector('[data-id="' + CSS.escape(p.id) + '"]');
    button?.querySelector(".eat-item-rating")?.replaceWith(itemRating(p));
  }

  // ---------- mini map ----------
  let map = null, layer = null;
  const markers = new Map();

  function drawMap(start) {
    if (!window.L || !start) { mapEl.closest(".eat-map-wrap").hidden = true; return; }
    if (!map) {
      map = L.map(mapEl, {zoomControl: false, attributionControl: false, scrollWheelZoom: false});
      L.control.zoom({position: "topright"}).addTo(map);
      addBackground();
      layer = L.layerGroup().addTo(map);
    }
    layer.clearLayers(); markers.clear();
    try {   // faint outline of the trail itself
      const segments = JSON.parse(document.getElementById("trail-geometry")?.textContent || "[]");
      const lines = segments.map(s => s.filter(p => Number.isFinite(p?.lat)).map(p => [p.lat, p.lon])).filter(l => l.length > 1);
      if (lines.length) L.polyline(lines, {color: "#fff9e8", weight: 2, opacity: .35, interactive: false}).addTo(layer);
    } catch { /* no outline */ }
    L.marker([start.lat, start.lon], {
      icon: L.divIcon({className: "eat-pin-trailhead", html: "<span></span>", iconSize: [18, 18]}),
      keyboard: false, interactive: false, title: "Trailhead"
    }).addTo(layer);
    places.forEach((p, i) => {
      const marker = L.marker([p.latitude, p.longitude], {
        icon: L.divIcon({className: "eat-pin", html: "<span>" + (i + 1) + "</span>", iconSize: [30, 30]}),
        title: p.name, keyboard: false, riseOnHover: true
      }).on("click", () => select(p.id, {focus: true})).addTo(layer);
      markers.set(p.id, marker);
    });
    const bounds = L.latLngBounds([[start.lat, start.lon], ...places.map(p => [p.latitude, p.longitude])]);
    map.invalidateSize();
    map.fitBounds(bounds, {padding: [28, 28], maxZoom: 15, animate: false});
  }

  // The site's map style, recoloured into the dark green look of this section.
  const DARK = {
    background: "#2e3a2e", land: "#34422f", green: "#3a4a34", water: "#2c4652",
    road: "#55634f", casing: "#3a4637", path: "#64735b", boundary: "#7d8b72",
    text: "#c3cbb4", halo: "#1f281f"
  };
  function darkStyle(style) {
    for (const layer of style.layers) {
      const id = layer.id, paint = layer.paint = layer.paint || {};
      const isWater = /water/.test(id);
      if (layer.type === "background") paint["background-color"] = DARK.background;
      else if (layer.type === "fill") paint["fill-color"] = isWater ? DARK.water : /park|wood|grass|forest|landcover/.test(id) ? DARK.green : DARK.land;
      else if (layer.type === "fill-extrusion") paint["fill-extrusion-color"] = DARK.land;
      else if (layer.type === "line") paint["line-color"] = isWater ? DARK.water
        : /boundary/.test(id) ? DARK.boundary : /casing/.test(id) ? DARK.casing
        : /path|track|pedestrian/.test(id) ? DARK.path : DARK.road;
      else if (layer.type === "symbol") {
        paint["text-color"] = DARK.text; paint["text-halo-color"] = DARK.halo; paint["icon-opacity"] = 0.45;
      }
      delete paint["fill-pattern"];
    }
    return style;
  }

  async function addBackground() {
    if (!window.maplibregl || typeof L.maplibreGL !== "function") return;
    const probe = document.createElement("canvas").getContext("webgl2");
    if (!probe) return;
    probe.getExtension("WEBGL_lose_context")?.loseContext();
    try {
      const style = darkStyle(await (await fetch(app.dataset.styleUrl)).json());
      L.maplibreGL({style, interactive: false, attributionControl: false}).addTo(map);
    } catch { /* the plain background still shows the pins */ }
  }

  // ---------- selecting a place ----------
  function select(id, {focus}) {
    selected = id;
    list.querySelectorAll(".eat-item").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.id === id)));
    markers.forEach((m, mid) => {
      m.getElement()?.classList.toggle("is-active", mid === id);
      m.setZIndexOffset(mid === id ? 1000 : 0);
    });
    renderDetail(byId(id));
    loadReviews(id);
    if (focus) {
      if (window.matchMedia("(max-width: 56rem)").matches) detail.scrollIntoView({behavior: "smooth", block: "start"});
      detail.focus({preventScroll: true});
    }
  }

  function renderDetail(p, notice) {
    const data = reviews.get(p.id);
    const mine = data?.reviews.find(r => r.mine);
    const meta = [
      el("span", {}, svg(ICON.pin), kmLabel(p.distance_km) + " from trailhead"),
      p.opening_hours ? el("span", {}, svg(ICON.clock), p.opening_hours) : null,
      p.phone ? el("a", {href: "tel:" + p.phone.split(/[;,]/)[0].replace(/\s+/g, "")}, svg(ICON.phone), p.phone.split(/[;,]/)[0]) : null
    ];
    const cuisine = cuisineLabel(p.cuisine);
    const total = p.total_reviews;

    detail.replaceChildren(...[
      el("div", {class: "eat-detail-top"},
        el("p", {class: "eat-kind"}, svg(p.type === "cafe" ? ICON.cup : ICON.fork), typeLabel(p.type), cuisine ? el("span", {class: "eat-cuisine", text: " · " + cuisine}) : null),
        el("a", {class: "eat-open-map", target: "_blank", rel: "noopener noreferrer",
                 href: "https://www.google.com/maps/search/?api=1&query=" + p.latitude + "," + p.longitude},
          svg(ICON.map), "Open map", el("span", {class: "sr-only", text: " for " + p.name + " (opens Google Maps in a new tab)"}))),
      el("h3", {class: "eat-detail-name", dir: "auto", text: p.name}),
      p.name_ar && p.name_ar !== p.name ? el("p", {class: "eat-detail-alt", dir: "rtl", lang: "ar", text: p.name_ar}) : null,
      el("p", {class: "eat-detail-meta"}, ...meta),
      el("div", {class: "eat-score-box"},
        el("div", {class: "eat-score"},
          el("strong", {class: "eat-score-value", text: total ? p.average_rating.toFixed(1) : "–"}),
          el("div", {},
            stars(total ? p.average_rating : 0, "large"),
            el("span", {class: "eat-score-count", text: total ? plural(total, "hiker review") : "No reviews yet"}))),
        el("button", {type: "button", class: "eat-primary eat-write", disabled: !data,
                      onclick: () => openForm(p, mine)},
          svg(ICON.pen), mine ? "Edit your review" : "Write a review")),
      notice ? el("p", {class: "eat-notice", role: "status", text: notice}) : null,
      el("div", {class: "eat-reviews-head"},
        el("h4", {text: "Hiker reviews"}),
        data && total ? el("span", {text: "Newest first"}) : null),
      reviewList(p, data)
    ].filter(Boolean));
  }

  function reviewList(p, data) {
    if (!data) return el("p", {class: "eat-panel-status", text: "Loading reviews…"});
    if (data.error) return el("p", {class: "eat-panel-status is-error"}, data.error, " ",
      el("button", {type: "button", class: "eat-retry", text: "Try again", onclick: () => loadReviews(p.id)}));
    if (!data.reviews.length) return el("p", {class: "eat-empty", text: "No reviews yet. Be the first hiker to rate " + p.name + "."});
    const sorted = [...data.reviews].sort((a, b) => (b.mine - a.mine));   // your review first
    return el("ul", {class: "eat-reviews", role: "list"}, ...sorted.map(r =>
      el("li", {class: "eat-review" + (r.mine ? " is-mine" : "")},
        el("div", {class: "eat-review-head"},
          el("span", {class: "eat-avatar", "aria-hidden": "true", text: initials(r.username)}),
          el("strong", {class: "eat-review-name", text: r.username}),
          r.mine ? el("span", {class: "eat-you", text: "You"}) : null,
          el("span", {class: "eat-date", text: dateLabel(r.mine ? r.updated_at : r.created_at)}),
          stars(r.rating, "small")),
        r.comment ? el("p", {class: "eat-comment", dir: "auto", text: r.comment}) : null,
        r.mine ? el("div", {class: "eat-mine-actions"},
          el("button", {type: "button", class: "eat-link", onclick: () => openForm(p, r)}, "Edit",
            el("span", {class: "sr-only", text: " your review of " + p.name})),
          el("button", {type: "button", class: "eat-link is-danger", onclick: () => removeReview(p, r)}, "Delete",
            el("span", {class: "sr-only", text: " your review of " + p.name}))) : null)));
  }

  async function loadReviews(id, notice) {
    const ticket = ++detailRequest;
    try {
      const data = await api(url.reviews(id));
      reviews.set(id, data);
      const p = byId(id);
      p.average_rating = data.average_rating;
      p.total_reviews = data.total_reviews;
      refreshItem(p);
    } catch (error) {
      reviews.set(id, {error: error.message, reviews: []});
    }
    if (ticket === detailRequest && selected === id) renderDetail(byId(id), notice);
  }

  // ---------- review dialog ----------
  textarea.addEventListener("input", () => { counter.textContent = textarea.value.length + " / 500"; });
  form.addEventListener("change", event => { if (event.target.name === "rating") formError.hidden = true; });
  dialog.querySelectorAll("[data-eat-cancel]").forEach(b => b.addEventListener("click", () => dialog.close()));
  dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });   // backdrop

  function openForm(p, existing) {
    editing = existing || null;
    $("[data-eat-dialog-kicker]").textContent = existing ? "Edit your review" : "Write a review";
    $("[data-eat-dialog-title]").textContent = p.name;
    form.querySelectorAll("input[name=rating]").forEach(r => { r.checked = !!existing && Number(r.value) === existing.rating; });
    textarea.value = existing ? existing.comment : "";
    counter.textContent = textarea.value.length + " / 500";
    formError.hidden = true;
    submit.disabled = false;
    submit.textContent = existing ? "Save changes" : "Post review";
    dialog.showModal();
    (form.querySelector("input[name=rating]:checked") || form.querySelector("input[name=rating]")).focus();
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const p = byId(selected);
    const rating = Number(form.querySelector("input[name=rating]:checked")?.value);
    if (!rating) {
      formError.textContent = "Choose a rating from 1 to 5 stars.";
      formError.hidden = false;
      form.querySelector("input[name=rating]").focus();
      return;
    }
    submit.disabled = true;
    submit.textContent = "Saving…";
    try {
      const body = {rating, comment: textarea.value.trim()};
      if (editing) await api(url.edit(editing.id), {method: "POST", body: JSON.stringify(body)});
      else await api(url.add(p.id), {method: "POST", body: JSON.stringify({...body, restaurant_name: p.name})});
      dialog.close();
      await loadReviews(p.id, editing ? "Your review was updated." : "Thanks! Your review was posted.");
      detail.querySelector(".eat-write")?.focus();
    } catch (error) {
      formError.textContent = error.message;
      formError.hidden = false;
      submit.disabled = false;
      submit.textContent = editing ? "Save changes" : "Post review";
    }
  });

  async function removeReview(p, review) {
    if (!window.confirm("Delete your review of " + p.name + "?")) return;
    try {
      await api(url.remove(review.id), {method: "POST"});
      await loadReviews(p.id, "Your review was deleted.");
    } catch (error) {
      renderDetail(p, error.message);
    }
  }

  // Load when the section is about to scroll into view (the search can take a few seconds).
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      if (entries.some(e => e.isIntersecting)) { observer.disconnect(); loadPlaces(); }
    }, {rootMargin: "600px 0px"});
    observer.observe(section);
  } else {
    loadPlaces();
  }
})();
