(() => {
  const toolbar = document.getElementById("favorites-toolbar");
  if (!toolbar) return;

  const query = document.getElementById("favorites-query");
  const clear = document.getElementById("favorites-clear");
  const status = document.getElementById("favorites-status");
  const noMatch = document.getElementById("favorites-no-match");

  function normalize(value) {
    return value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  }

  const favorites = Array.from(document.querySelectorAll("#favorites-list .trail-card"), card => {
    const title = card.querySelector(".card-name").textContent;
    const note = card.querySelector(".favorite-note")?.textContent || "";
    return { card, text: normalize([title, note, card.dataset.item].join(" ")) };
  });

  function filterFavorites() {
    const search = normalize(query.value.trim());
    const words = search.split(/\s+/);
    let count = 0;
    for (const { card, text } of favorites) {
      const matches = words.every(word => text.includes(word));
      card.hidden = !matches;
      if (matches) count++;
    }
    clear.hidden = !query.value;
    noMatch.hidden = count > 0;
    status.textContent = search ? `${count} of ${favorites.length} shown` : "";
  }

  query.addEventListener("input", filterFavorites);
  clear.addEventListener("click", () => {
    query.value = "";
    filterFavorites();
    query.focus();
  });
  toolbar.hidden = false;
  filterFavorites();
})();
