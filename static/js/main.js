document.addEventListener("DOMContentLoaded", () => {
  // 1. Navbar dynamique au scroll
  const navbar = document.querySelector(".se-navbar");
  if (navbar) {
    const onScroll = () => {
      navbar.classList.toggle("is-scrolled", window.scrollY > 18);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // 2. Apparition fluide des sections au scroll (IntersectionObserver)
  const revealEls = document.querySelectorAll(".se-reveal");
  if (revealEls.length && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -30px 0px" }
    );
    revealEls.forEach((el) => observer.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  }

  // 3. Galerie produit : changement d'image principale
  const mainImg = document.getElementById("se-main-product-image");
  document.querySelectorAll(".se-thumb").forEach((thumb) => {
    thumb.addEventListener("click", () => {
      if (mainImg && thumb.dataset.src) {
        mainImg.style.opacity = "0.5";
        setTimeout(() => {
          mainImg.src = thumb.dataset.src;
          mainImg.style.opacity = "1";
        }, 120);
        document.querySelectorAll(".se-thumb").forEach((t) => t.classList.remove("active"));
        thumb.classList.add("active");
      }
    });
  });

  // 4. Ajout au panier AJAX progressif (logique conservée à 100%)
  document.querySelectorAll("form.js-ajax-cart").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = form.querySelector('button[type="submit"]');
      const originalHtml = btn ? btn.innerHTML : "";
      if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Ajout...';
      }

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
      } finally {
        if (btn) {
          btn.disabled = false;
          btn.innerHTML = originalHtml;
        }
      }
    });
  });

  // 5. Checkout : afficher / masquer le formulaire de nouvelle adresse
  const newAddrToggle = document.getElementById("id_use_new_address");
  const newAddrBox = document.getElementById("se-new-address-box");
  if (newAddrToggle && newAddrBox) {
    const syncAddressBox = () => {
      newAddrBox.style.display = newAddrToggle.checked ? "block" : "none";
    };
    syncAddressBox();
    newAddrToggle.addEventListener("change", syncAddressBox);
  }

  // 6. Checkout : mise à jour visuelle de l'estimation de livraison (recalculée côté serveur)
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
  el.className = `se-toast-item alert alert-${type} shadow-lg border-0 rounded-4 d-flex align-items-center gap-2 mb-2 px-3 py-2 small fw-semibold`;
  el.innerHTML = `<i class="fa-solid ${type === "success" ? "fa-circle-check" : "fa-circle-exclamation"}"></i><span>${message}</span>`;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s ease";
    setTimeout(() => el.remove(), 250);
  }, 3200);
}