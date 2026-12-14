/**
 * TechNova — Fly-to-Cart Animation & Live Badge Updater
 */
document.addEventListener('DOMContentLoaded', () => {
  const navCartBtn = document.getElementById('navCartBtn');
  const navCartBadge = document.getElementById('navCartBadge');

  if (!navCartBtn || !navCartBadge) return;

  // Global Toast Helper
  let toastTimer = null;
  function showCartToast(message = 'Added to cart!') {
    let toast = document.getElementById('cartToast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = 'cartToast';
      toast.className = 'cart-toast';
      toast.innerHTML = `<i class="fa fa-check-circle"></i> <span id="cartToastMsg">${message}</span>`;
      document.body.appendChild(toast);
    } else {
      document.getElementById('cartToastMsg').textContent = message;
    }

    // Trigger show class
    clearTimeout(toastTimer);
    toast.classList.add('show');
    toastTimer = setTimeout(() => {
      toast.classList.remove('show');
    }, 2400);
  }

  // Live bump and badge update
  function triggerCartEffects(newCount) {
    if (navCartBadge) {
      navCartBadge.textContent = newCount;
      navCartBadge.classList.toggle('has-items', newCount > 0);
      navCartBadge.classList.remove('pop');
      void navCartBadge.offsetWidth; // re-flow
      navCartBadge.classList.add('pop');
    }

    if (navCartBtn) {
      navCartBtn.classList.remove('cart-bump');
      void navCartBtn.offsetWidth; // re-flow
      navCartBtn.classList.add('cart-bump');
    }
  }

  // Fly animation function
  function flyToCart(sourceImg, onComplete) {
    if (!sourceImg || !navCartBtn) {
      if (onComplete) onComplete();
      return;
    }

    const startRect = sourceImg.getBoundingClientRect();
    const targetRect = navCartBtn.getBoundingClientRect();

    // Size of the flying preview clone
    const size = Math.min(startRect.width, startRect.height, 90);
    const startX = startRect.left + (startRect.width - size) / 2;
    const startY = startRect.top + (startRect.height - size) / 2;

    const targetX = targetRect.left + targetRect.width / 2 - size / 2;
    const targetY = targetRect.top + targetRect.height / 2 - size / 2;

    const clone = document.createElement('img');
    clone.src = sourceImg.src;
    clone.className = 'flying-cart-item';
    clone.style.width = `${size}px`;
    clone.style.height = `${size}px`;
    clone.style.left = `${startX}px`;
    clone.style.top = `${startY}px`;

    document.body.appendChild(clone);

    const animation = clone.animate(
      [
        {
          transform: 'translate(0px, 0px) scale(1) rotate(0deg)',
          opacity: 1
        },
        {
          offset: 0.4,
          transform: `translate(${(targetX - startX) * 0.45}px, ${(targetY - startY) * 0.45 - 35}px) scale(0.7) rotate(140deg)`,
          opacity: 0.95
        },
        {
          transform: `translate(${targetX - startX}px, ${targetY - startY}px) scale(0.18) rotate(360deg)`,
          opacity: 0.7
        }
      ],
      {
        duration: 620,
        easing: 'cubic-bezier(0.2, 0.8, 0.25, 1)',
        fill: 'forwards'
      }
    );

    animation.onfinish = () => {
      clone.remove();
      if (onComplete) onComplete();
    };
  }

  // Intercept click on any "Add to Cart" button (.btn-add-cart or #add-to-cart-btn)
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-add-cart, #add-to-cart-btn');
    if (!btn) return;

    // Check if button is disabled
    if (btn.hasAttribute('disabled') || btn.classList.contains('disabled')) return;

    // Only handle standard left-click
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey) return;

    e.preventDefault();

    // Extract product_id from href
    let productId = null;
    let qty = 1;

    try {
      const url = new URL(btn.href, window.location.origin);
      productId = url.searchParams.get('product_id');
      const paramQty = url.searchParams.get('qty');
      if (paramQty) qty = parseInt(paramQty) || 1;
    } catch (err) {
      console.warn('Could not parse URL:', err);
    }

    // If on product detail page, check stepper
    const stepperInput = document.querySelector('.pd-qty-stepper input');
    if (stepperInput && stepperInput.value) {
      qty = parseInt(stepperInput.value) || qty;
    }

    if (!productId) {
      // Fallback: navigate normally if no product_id found
      window.location.href = btn.href;
      return;
    }

    // Locate product image
    const card = btn.closest('.product-card') || btn.closest('.pd-layout') || document;
    const img = card.querySelector('.product-img img, .pd-image-card img, img');

    // Optimistically calculate count for instant responsiveness
    const currentCount = parseInt(navCartBadge.textContent.trim()) || 0;
    const optimisticCount = currentCount + qty;

    // Run fly animation
    flyToCart(img, () => {
      triggerCartEffects(optimisticCount);
      showCartToast('Added to cart!');
    });

    // Send async request to update cookie/cart on server (with CSRF token)
    const csrfMeta = document.querySelector('meta[name="csrf-token"]');
    const csrfToken = csrfMeta ? csrfMeta.getAttribute('content') : '';

    fetch('/api/add-to-cart', {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-CSRFToken': csrfToken
      },
      body: JSON.stringify({
        product_id: productId,
        qty: qty
      })
    })
      .then(res => {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(data => {
        if (data && data.cart_count !== undefined) {
          navCartBadge.textContent = data.cart_count;
          navCartBadge.classList.toggle('has-items', data.cart_count > 0);
        }
      })
      .catch(err => {
        console.error('Failed to sync cart, falling back to direct navigation:', err);
        window.location.href = btn.href;
      });
  });
});
