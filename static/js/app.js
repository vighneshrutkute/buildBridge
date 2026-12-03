/**
 * app.js – Core client JavaScript for BuildBridge PWA
 */

// Theme Switcher System (Light, Dark, System)
function getEffectiveTheme(theme) {
  if (theme === 'dark' || theme === 'light') return theme;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyTheme(theme) {
  const pref = (theme === 'light' || theme === 'dark' || theme === 'system') ? theme : 'system';
  const effective = getEffectiveTheme(pref);

  document.documentElement.setAttribute('data-theme', effective);
  document.documentElement.setAttribute('data-theme-pref', pref);

  const metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) {
    metaTheme.setAttribute('content', effective === 'dark' ? '#12161E' : '#E4572E');
  }

  // Update theme toggle icons
  const iconSun = document.getElementById('theme-icon-sun');
  const iconMoon = document.getElementById('theme-icon-moon');
  const iconSys = document.getElementById('theme-icon-system');
  if (iconSun && iconMoon && iconSys) {
    iconSun.style.display = pref === 'light' ? 'block' : 'none';
    iconMoon.style.display = pref === 'dark' ? 'block' : 'none';
    iconSys.style.display = pref === 'system' ? 'block' : 'none';
  }

  // Highlight active item in dropdown menu
  document.querySelectorAll('.theme-menu-item').forEach(btn => {
    btn.classList.toggle('active-theme', btn.dataset.themeOption === pref);
  });

  // Sync profile radio buttons if present
  const radio = document.getElementById('theme-radio-' + pref);
  if (radio) radio.checked = true;

  // Sync map theme if set to 'auto'
  if (typeof syncMapTheme === 'function') {
    syncMapTheme();
  }
}

function setTheme(theme) {
  localStorage.setItem('bb-theme', theme);
  applyTheme(theme);
  const menu = document.getElementById('theme-menu');
  if (menu) menu.style.display = 'none';
}

function toggleThemeMenu(e) {
  if (e) e.stopPropagation();
  const menu = document.getElementById('theme-menu');
  if (menu) {
    const isOpen = menu.style.display === 'block';
    menu.style.display = isOpen ? 'none' : 'block';
  }
}

// Separate Map Theme Control
function applyMapTheme(mapThemePref) {
  const pref = mapThemePref || localStorage.getItem('bb-map-theme') || 'auto';
  const mapEls = [
    document.getElementById('main-leaflet-map'),
    document.getElementById('plan-leaflet-map')
  ].filter(Boolean);

  const appTheme = document.documentElement.getAttribute('data-theme') || 'light';
  let resolved = pref;
  if (pref === 'auto') {
    resolved = appTheme === 'dark' ? 'dark' : 'light';
  }

  mapEls.forEach(el => {
    el.classList.remove('map-theme-light', 'map-theme-dark', 'map-theme-blueprint', 'map-theme-warm');
    el.classList.add('map-theme-' + resolved);
  });

  const sel = document.getElementById('map-theme-select');
  if (sel && sel.value !== pref) {
    sel.value = pref;
  }
}

function setMapTheme(mapThemePref) {
  localStorage.setItem('bb-map-theme', mapThemePref);
  applyMapTheme(mapThemePref);
}

function syncMapTheme() {
  applyMapTheme(localStorage.getItem('bb-map-theme') || 'auto');
}

// Close theme menu when clicking outside
document.addEventListener('click', (e) => {
  const dropdown = document.querySelector('.theme-switcher-dropdown');
  const menu = document.getElementById('theme-menu');
  if (menu && dropdown && !dropdown.contains(e.target)) {
    menu.style.display = 'none';
  }
});

// Sync theme icon on load, watch system theme, and auto-dismiss toasts
window.addEventListener('DOMContentLoaded', () => {
  const saved = localStorage.getItem('bb-theme') || 'system';
  applyTheme(saved);

  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if ((localStorage.getItem('bb-theme') || 'system') === 'system') {
      applyTheme('system');
    }
  });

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

// Cold-Start Launch Splash Screen clean-up
window.addEventListener('load', () => {
  const splash = document.getElementById('bb-launch-splash');
  if (splash) {
    setTimeout(() => {
      splash.remove();
    }, 2950);
  }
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
