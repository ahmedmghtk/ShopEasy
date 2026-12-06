document.addEventListener("DOMContentLoaded", () => {
  // 1. Galerie produit : changement d'image principale
  const mainImg = document.getElementById("se-main-product-image");
  document.querySelectorAll(".se-thumb").forEach((thumb) => {
    thumb.addEventListener("click", () => {
      if (mainImg && thumb.dataset.src) {
        mainImg.src = thumb.dataset.src;
        document.querySelectorAll(".se-thumb").forEach((t) => t.classList.remove("active"));
        thumb.classList.add("active");
      }
    });
  });

  // 2. Ajout au panier AJAX progressif (avec fallback natif)
  document.querySelectorAll("form.js-ajax-cart").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const formData = new FormData(form);
      try {
        const res = await fetch(form.action, {
          method: "POST",
          body: formData,
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await res.json();
        const badge = document.getElementById("se-cart-badge");
        if (badge && typeof data.cart_count !== "undefined") {
          badge.textContent = data.cart_count;
          badge.classList.remove("d-none");
        }
        showToast(data.message || "Panier mis à jour.", data.success ? "success" : "danger");
      } catch (err) {
        form.submit();
      }
    });
  });

  // 3. Checkout : afficher / masquer le formulaire de nouvelle adresse
  const newAddrToggle = document.getElementById("id_use_new_address");
  const newAddrBox = document.getElementById("se-new-address-box");
  if (newAddrToggle && newAddrBox) {
    const syncAddressBox = () => {
      newAddrBox.style.display = newAddrToggle.checked ? "block" : "none";
    };
    syncAddressBox();
    newAddrToggle.addEventListener("change", syncAddressBox);
  }

  // 4. Checkout : mise à jour visuelle de l'estimation de livraison (le serveur recalcule toujours)
  const shippingRadios = document.querySelectorAll('input[name="shipping_method"]');
  const shippingDisplay = document.getElementById("se-checkout-shipping");
  const totalDisplay = document.getElementById("se-checkout-total");
  if (shippingRadios.length && shippingDisplay && totalDisplay) {
    const subtotal = parseFloat(totalDisplay.dataset.subtotal || "0");
    const stdCost = parseFloat(totalDisplay.dataset.standard || "0");
    const expCost = parseFloat(totalDisplay.dataset.express || "0");
    const updateTotals = () => {
      const checked = document.querySelector('input[name="shipping_method"]:checked');
      const cost = checked && checked.value === "express" ? expCost : stdCost;
      shippingDisplay.textContent = cost === 0 ? "Gratuite" : `${cost.toFixed(2)} €`;
      totalDisplay.textContent = `${(subtotal + cost).toFixed(2)} €`;
    };
    shippingRadios.forEach((r) => r.addEventListener("change", updateTotals));
    updateTotals();
  }
});

function showToast(message, type = "success") {
  let container = document.querySelector(".se-toast-container");
  if (!container) {
    container = document.createElement("div");
    container.className = "se-toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `alert alert-${type} shadow-lg border-0 rounded-4 d-flex align-items-center gap-2 mb-2`;
  el.innerHTML = `<i class="fa-solid ${type === "success" ? "fa-circle-check" : "fa-circle-exclamation"}"></i><span>${message}</span>`;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}
