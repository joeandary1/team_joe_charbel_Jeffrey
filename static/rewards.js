/* Rewards page: confirm before redeeming, and copy pick-up codes.
   Without JavaScript the Redeem forms still post straight to the server,
   which checks every rule again before spending any points. */
(() => {
  const dialog = document.querySelector("[data-rw-dialog]");
  const fmt = n => Number(n).toLocaleString("en-US") + " pts";
  let pending = null;

  if (dialog && typeof dialog.showModal === "function") {
    const set = (sel, text) => { dialog.querySelector(sel).textContent = text; };
    document.querySelectorAll("form.rw-redeem").forEach(form => {
      form.addEventListener("submit", event => {
        if (form.dataset.confirmed) return;           // second time: really send it
        event.preventDefault();
        pending = form;
        const cost = Number(form.dataset.cost), balance = Number(form.dataset.balance);
        set("[data-rw-name]", form.dataset.name);
        set("[data-rw-cost]", "− " + fmt(cost));
        set("[data-rw-balance]", fmt(balance));
        set("[data-rw-after]", fmt(balance - cost));
        dialog.showModal();
        dialog.querySelector("[data-rw-confirm]").focus();
      });
    });
    dialog.querySelector("[data-rw-cancel]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
    dialog.querySelector("[data-rw-confirm]").addEventListener("click", event => {
      if (!pending) return;
      event.currentTarget.disabled = true;
      event.currentTarget.textContent = "Redeeming…";
      pending.dataset.confirmed = "1";
      pending.requestSubmit();
    });
  }

  // Copy buttons appear only where the browser can copy.
  if (navigator.clipboard) {
    document.querySelectorAll(".rw-copy").forEach(button => {
      button.hidden = false;
      button.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(button.dataset.copy);
          button.firstChild.textContent = "Copied";
          setTimeout(() => { button.firstChild.textContent = "Copy"; }, 1800);
        } catch { /* leave the code visible to copy by hand */ }
      });
    });
  }

  // After redeeming, move focus to the new code so it is announced.
  if (location.hash === "#my-rewards") document.getElementById("my-rewards")?.focus({preventScroll: true});
})();
