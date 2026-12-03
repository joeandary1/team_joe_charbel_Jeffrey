/* The homepage carousel keeps the heading, search and controls stationary.
   Each photo's progress bar fills up while it is shown (story style); when the
   bar is full the next photo slides in. The bar's CSS animation is the timer,
   so pausing freezes the bar and the slideshow at exactly the same moment. */
(() => {
  const hero = document.querySelector("[data-carousel]");
  if (!hero) return;

  const slides = Array.from(hero.querySelectorAll(".hero-slide"));
  const picks = Array.from(hero.querySelectorAll("[data-pick]"));
  const controls = hero.querySelector(".slide-controls");
  const toggle = controls.querySelector("[data-rotate]");
  const title = hero.querySelector("[data-photo-title]");
  const credit = hero.querySelector("[data-photo-credit]");
  const status = hero.querySelector("[data-slide-status]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const interval = 6000;

  if (slides.length < 2) return;

  let current = 0;
  let requested = 0;
  let requestId = 0;
  let barDone = false;          // the current photo's bar has filled up
  let animations = [];
  let playing = !reducedMotion.matches;
  let inView = true;
  let touch = null;

  // Run or freeze the current bar. If it filled up while the slideshow was
  // waiting (hidden tab, off screen, photo still loading), move on now.
  function schedule() {
    const running = playing && inView && !document.hidden;
    hero.classList.toggle("is-running", running);
    if (running && barDone) step(1, false);
  }

  // Bars before the current photo are full; the current one starts filling again.
  function markProgress() {
    barDone = false;
    picks.forEach((button, position) => {
      button.classList.toggle("is-done", position < current);
      button.classList.remove("is-current");
    });
    void picks[current].offsetWidth;          // restart the fill animation
    picks[current].classList.add("is-current");
  }

  function setPlaying(value) {
    playing = value;
    const label = playing ? "Pause slideshow" : "Play slideshow";
    toggle.setAttribute("aria-label", label);
    toggle.title = label;
    toggle.classList.toggle("is-paused", !playing);
    // After choosing a photo by hand its bar shows full; pressing play starts it again.
    if (playing && hero.classList.contains("is-held")) {
      hero.classList.remove("is-held");
      markProgress();
    }
    schedule();
  }

  function nextAvailable(from, direction) {
    for (let offset = 1; offset < slides.length; offset++) {
      const index = (from + direction * offset + slides.length) % slides.length;
      if (!picks[index].disabled) return index;
    }
    return from;
  }

  function settle() {
    animations.forEach(animation => animation.cancel());
    animations = [];
    slides.forEach((slide, index) => {
      slide.hidden = index !== current;
      slide.setAttribute("aria-hidden", String(index !== current));
    });
  }

  function show(index, direction, manual) {
    settle();
    const outgoing = slides[current];
    const incoming = slides[index];
    current = index;
    incoming.hidden = false;
    incoming.setAttribute("aria-hidden", "false");
    outgoing.setAttribute("aria-hidden", "true");
    title.textContent = incoming.dataset.title;
    credit.textContent = incoming.dataset.credit;
    picks.forEach((button, position) => {
      if (position === index) button.setAttribute("aria-current", "true");
      else button.removeAttribute("aria-current");
    });
    hero.classList.toggle("is-held", manual || !playing);
    markProgress();

    if (reducedMotion.matches || typeof incoming.animate !== "function") {
      outgoing.hidden = true;
    } else {
      const options = {duration: 620, easing: "cubic-bezier(.35,0,.2,1)", fill: "both"};
      const last = outgoing.animate([{transform: "translateX(0)"}, {transform: "translateX(" + (-direction * 100) + "%)"}], options);
      const next = incoming.animate([{transform: "translateX(" + (direction * 100) + "%)"}, {transform: "translateX(0)"}], options);
      animations = [last, next];
      next.addEventListener("finish", () => { if (animations.includes(next)) settle(); }, {once: true});
    }
    const upcoming = slides[nextAvailable(index, 1)].querySelector("img");
    upcoming.loading = "eager";
    if (manual) status.textContent = "Photo " + (index + 1) + " of " + slides.length + ". " + incoming.dataset.title + ".";
    schedule();
  }

  async function goTo(index, direction, manual) {
    if (manual) setPlaying(false);
    requested = index;
    const id = ++requestId;
    if (!manual) barDone = false;             // this change is on its way
    if (index === current) { schedule(); return; }

    const image = slides[index].querySelector("img");
    image.loading = "eager";
    try {
      if (!image.complete || !image.naturalWidth) await image.decode();
    } catch {
      if (id !== requestId) return;
      picks[index].disabled = true;
      requested = current;
      barDone = !manual;                      // try the next photo instead
      if (manual) status.textContent = "This photo could not load. Choose another photo.";
      if (nextAvailable(current, 1) === current) setPlaying(false);
      else schedule();
      return;
    }
    if (id !== requestId) return;
    // A pause, hidden tab, or off-screen carousel can interrupt an automatic download.
    if (!manual && (!playing || document.hidden || !inView)) { requested = current; barDone = true; schedule(); return; }
    show(index, direction, manual);
  }

  function step(direction, manual) {
    const index = nextAvailable(requested, direction);
    if (index === requested) { setPlaying(false); return; }
    goTo(index, direction, manual);
  }

  toggle.addEventListener("click", () => setPlaying(!playing));
  controls.querySelector("[data-prev]")?.addEventListener("click", () => step(-1, true));
  controls.querySelector("[data-next]")?.addEventListener("click", () => step(1, true));
  // When the current bar has filled up, show the next photo.
  picks.forEach(button => button.addEventListener("animationend", () => {
    if (!button.classList.contains("is-current")) return;
    barDone = true;
    schedule();
  }));
  picks.forEach((button, index) => {
    button.addEventListener("click", () => goTo(index, index < current ? -1 : 1, true));
  });
  controls.addEventListener("keydown", event => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    step(event.key === "ArrowLeft" ? -1 : 1, true);
  });

  // A browser can consume the first tap after a swipe to stop a fling.
  // Activate a stationary control tap once, leaving drags and pinches to the browser.
  let controlTap = null;
  controls.addEventListener("touchstart", event => {
    const button = event.target.closest("button");
    controlTap = event.touches.length === 1 && button && !button.disabled
      ? {button, start: event.touches[0]} : null;
  }, {passive: true});
  controls.addEventListener("touchcancel", () => { controlTap = null; });
  controls.addEventListener("touchend", event => {
    const tap = controlTap;
    controlTap = null;
    if (!tap || event.touches.length || !event.cancelable) return;
    const end = event.changedTouches[0];
    if (end.identifier !== tap.start.identifier ||
        Math.hypot(end.clientX - tap.start.clientX, end.clientY - tap.start.clientY) > 12 ||
        document.elementFromPoint(end.clientX, end.clientY)?.closest("button") !== tap.button) return;
    event.preventDefault();
    tap.button.focus({preventScroll: true});
    tap.button.click();
  }, {passive: false});

  hero.addEventListener("focusin", event => {
    if (event.target !== toggle) setPlaying(false);
  });

  hero.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.pointerType === "mouse" ||
        event.target.closest("form, button, a")) return;
    touch = {id: event.pointerId, x: event.clientX, y: event.clientY};
  });
  hero.addEventListener("pointercancel", () => { touch = null; });
  hero.addEventListener("pointerup", event => {
    if (!touch || event.pointerId !== touch.id) return;
    const dx = event.clientX - touch.x;
    const dy = event.clientY - touch.y;
    touch = null;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1, true);
  });

  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      schedule();
    }).observe(hero);
  }
  reducedMotion.addEventListener("change", () => {
    if (reducedMotion.matches) { settle(); hero.classList.add("is-held"); setPlaying(false); }
  });
  document.addEventListener("visibilitychange", schedule);
  controls.hidden = false;
  slides[1].querySelector("img").loading = "eager";
  hero.style.setProperty("--slide-duration", interval + "ms");
  hero.classList.toggle("is-held", !playing);    // reduced motion: no moving bar
  markProgress();
  setPlaying(playing);
})();
