/* Site header menus: Explore and account dropdowns, plus the phone menu.
   Click (or Enter/Space) toggles a dropdown; on desktop it also opens on hover.
   Escape closes, arrow keys move between items, clicking elsewhere closes. */
(() => {
  const header = document.querySelector(".site-header");
  if (!header) return;

  const burger = header.querySelector(".menu-burger");
  const menu = header.querySelector(".site-menu");
  const drops = Array.from(header.querySelectorAll(".menu-drop"));
  const phone = window.matchMedia("(max-width: 50rem)");
  const hover = window.matchMedia("(hover: hover) and (pointer: fine)");
  const items = drop => Array.from(drop.querySelectorAll(".menu-panel .menu-item"));

  function setOpen(drop, open) {
    drop.classList.toggle("is-open", open);
    drop.querySelector(".menu-toggle").setAttribute("aria-expanded", String(open));
  }
  const closeAll = except => drops.forEach(d => { if (d !== except) setOpen(d, false); });

  drops.forEach(drop => {
    const toggle = drop.querySelector(".menu-toggle");
    let leaveTimer = 0;
    let hoverOpenedAt = 0;

    toggle.addEventListener("click", () => {
      // A click right after hovering open should keep the menu open, not close it.
      if (drop.classList.contains("is-open") && Date.now() - hoverOpenedAt < 700) return;
      const open = !drop.classList.contains("is-open");
      closeAll(drop);
      setOpen(drop, open);
    });

    // Desktop: open on hover, close shortly after the pointer leaves.
    drop.addEventListener("mouseenter", () => {
      if (!hover.matches || phone.matches) return;
      clearTimeout(leaveTimer);
      closeAll(drop);
      if (!drop.classList.contains("is-open")) hoverOpenedAt = Date.now();
      setOpen(drop, true);
    });
    drop.addEventListener("mouseleave", () => {
      if (!hover.matches || phone.matches) return;
      leaveTimer = setTimeout(() => setOpen(drop, false), 180);
    });

    // Keyboard: arrows move through the items, Escape closes.
    drop.addEventListener("keydown", event => {
      const list = items(drop);
      const index = list.indexOf(document.activeElement);
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        setOpen(drop, true);
        const step = event.key === "ArrowDown" ? 1 : -1;
        const next = index === -1 ? (step === 1 ? 0 : list.length - 1) : (index + step + list.length) % list.length;
        list[next]?.focus();
      } else if (event.key === "Escape" && drop.classList.contains("is-open")) {
        event.stopPropagation();
        setOpen(drop, false);
        toggle.focus();
      }
    });

    // Close when keyboard focus moves out of the dropdown (desktop).
    drop.addEventListener("focusout", event => {
      if (!phone.matches && !drop.contains(event.relatedTarget)) setOpen(drop, false);
    });
  });

  // Clicking anywhere else closes the dropdowns.
  document.addEventListener("click", event => {
    if (!event.target.closest(".menu-drop")) closeAll();
  });

  // Phone menu (☰)
  function setMenu(open) {
    menu.classList.toggle("is-open", open);
    burger.setAttribute("aria-expanded", String(open));
    if (!open) closeAll();
  }
  burger.addEventListener("click", () => setMenu(!menu.classList.contains("is-open")));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.classList.contains("is-open")) { setMenu(false); burger.focus(); }
  });
  phone.addEventListener("change", () => { setMenu(false); });
})();
