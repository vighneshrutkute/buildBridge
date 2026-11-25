/**
 * app.js – Core client JavaScript for BuildBridge PWA
 */

// PWA Service Worker Registration
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js')
      .then(reg => {
        console.log('[BuildBridge] ServiceWorker registered with scope:', reg.scope);
      })
      .catch(err => {
        console.warn('[BuildBridge] ServiceWorker registration failed:', err);
      });
  });
}

// PWA Standalone Splash Screen handling (fade out after ~1s on launch)
window.addEventListener('DOMContentLoaded', () => {
  const splash = document.getElementById('bb-pwa-splash');
  const isStandalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone;

  if (splash && isStandalone && !sessionStorage.getItem('bb_splash_seen')) {
    sessionStorage.setItem('bb_splash_seen', 'true');
    setTimeout(() => {
      splash.style.opacity = '0';
      setTimeout(() => splash.remove(), 400);
    }, 900);
  } else if (splash) {
    splash.remove();
  }

  // Toast Auto-Dismiss
  const toasts = document.querySelectorAll('.toast');
  toasts.forEach(toast => {
    setTimeout(() => {
      toast.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(-10px)';
      setTimeout(() => toast.remove(), 400);
    }, 4500);
  });
});

// PWA Install Prompt Banner
let deferredPrompt = null;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e;
  const installBanner = document.getElementById('pwa-install-banner');
  if (installBanner) {
    installBanner.style.display = 'flex';
  }
});

function installPWA() {
  if (deferredPrompt) {
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then((choiceResult) => {
      if (choiceResult.outcome === 'accepted') {
        console.log('[BuildBridge] User accepted PWA install prompt');
      }
      deferredPrompt = null;
      const installBanner = document.getElementById('pwa-install-banner');
      if (installBanner) installBanner.style.display = 'none';
    });
  }
}

// Helper: Show dynamic toast message
function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${message}</span>
    <button type="button" onclick="this.parentElement.remove()" style="background:none; border:none; color:inherit; font-weight:bold; cursor:pointer;">&times;</button>
  `;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 400);
  }, 4500);
}

// Helper: Use My Location via Geolocation API
function requestUserLocation(callback) {
  if (!navigator.geolocation) {
    showToast('Geolocation is not supported by your browser.', 'warning');
    return;
  }
  showToast('Fetching your current location...', 'info');
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      callback(pos.coords.latitude, pos.coords.longitude);
    },
    (err) => {
      showToast('Unable to retrieve location. Please check browser permissions.', 'warning');
      console.warn('Geolocation error:', err);
    },
    { enableHighAccuracy: true, timeout: 8000 }
  );
}

// Toggle Favorite / Save Listing
async function toggleSaveListing(event, listingId) {
  event.preventDefault();
  event.stopPropagation();
  const btn = event.currentTarget;
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

  try {
    const res = await fetch(`/listings/${listingId}/favorite`, {
      method: 'POST',
      headers: {
        'X-CSRF-Token': csrfToken,
        'Accept': 'application/json'
      }
    });

    if (res.status === 401) {
      window.location.href = `/auth/login?next=${encodeURIComponent(window.location.pathname)}`;
      return;
    }

    const data = await res.json();
    if (data.saved) {
      btn.classList.add('active');
      btn.setAttribute('aria-label', 'Remove from saved');
      showToast('Saved to your favorites!', 'success');
    } else {
      btn.classList.remove('active');
      btn.setAttribute('aria-label', 'Save listing');
      showToast('Removed from saved listings.', 'info');
    }
  } catch (e) {
    console.error('Failed to toggle favorite:', e);
  }
}
