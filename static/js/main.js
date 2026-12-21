document.addEventListener("DOMContentLoaded", () => {
  // 1. Navbar subtle elevation on scroll
  const navbar = document.querySelector(".se-navbar");
  if (navbar) {
    const onScroll = () => {
      navbar.classList.toggle("is-scrolled", window.scrollY > 12);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // 2. Gentle scroll-reveal animations
  const revealItems = document.querySelectorAll(".se-reveal");
  if (revealItems.length) {
    const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || !("IntersectionObserver" in window)) {
      revealItems.forEach((el) => el.classList.add("is-visible"));
    } else {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.12, rootMargin: "0px 0px -30px 0px" }
      );
      revealItems.forEach((el, idx) => {
        // Stagger gently inside sibling grids
        if (!el.style.transitionDelay) {
          const siblingIndex = Array.from(el.parentElement ? el.parentElement.children : []).indexOf(el);
          if (siblingIndex >= 0 && siblingIndex < 6) {
            el.style.transitionDelay = `${siblingIndex * 55}ms`;
          }
        }
        observer.observe(el);
      });
    }
  }

  // 3. Galerie produit : changement d'image principale
  const mainImg = document.getElementById("se-main-product-image");
  document.querySelectorAll(".se-thumb").forEach((thumb) => {
    thumb.addEventListener("click", () => {
      if (mainImg && thumb.dataset.src) {
        mainImg.src = thumb.dataset.src;
        if (thumb.alt) {
          mainImg.alt = thumb.alt;
        }
        document.querySelectorAll(".se-thumb").forEach((t) => t.classList.remove("active"));
        thumb.classList.add("active");
      }
    });
  });

  // 4. Ajout au panier AJAX progressif (avec fallback natif)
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
          badge.classList.toggle("d-none", data.cart_count <= 0);
        }
        showToast(data.message || "Panier mis à jour.", data.success ? "success" : "danger");
      } catch (err) {
        form.submit();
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

  // 6. Checkout : mise à jour visuelle de l'estimation de livraison (le serveur recalcule toujours)
  const shippingRadios = document.querySelectorAll('input[name="shipping_method"]');
  const shippingDisplay = document.getElementById("se-checkout-shipping");
  const totalDisplay = document.getElementById("se-checkout-total");
  if (shippingRadios.length && shippingDisplay && totalDisplay) {
    const parseDecimal = (val) => parseFloat(String(val || "0").replace(",", ".")) || 0;
    const formatEuro = (val) => `${val.toFixed(2).replace(".", ",")} €`;
    const subtotal = parseDecimal(totalDisplay.dataset.subtotal);
    const stdCost = parseDecimal(totalDisplay.dataset.standard);
    const expCost = parseDecimal(totalDisplay.dataset.express);
    const updateTotals = () => {
      const checked = document.querySelector('input[name="shipping_method"]:checked');
      const cost = checked && checked.value === "express" ? expCost : stdCost;
      shippingDisplay.textContent = cost === 0 ? "Gratuite" : formatEuro(cost);
      totalDisplay.textContent = formatEuro(subtotal + cost);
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
  el.className = `se-toast-item d-flex align-items-center gap-2 mb-2 ${type === "success" ? "" : "is-error"}`;
  const icon = document.createElement("i");
  icon.className = `fa-solid ${type === "success" ? "fa-circle-check" : "fa-circle-exclamation"}`;
  icon.style.color = "var(--se-gold-soft)";
  const textSpan = document.createElement("span");
  textSpan.textContent = message;
  el.appendChild(icon);
  el.appendChild(textSpan);
  container.appendChild(el);
  setTimeout(() => {
    el.style.transition = "opacity 0.35s ease, transform 0.35s ease";
    el.style.opacity = "0";
    el.style.transform = "translateY(8px)";
    setTimeout(() => el.remove(), 360);
  }, 3200);
}
