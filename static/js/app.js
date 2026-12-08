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

  document.querySelectorAll('.theme-menu-item').forEach(btn => {
    btn.classList.toggle('active-theme', btn.dataset.themeOption === pref);
  });

  const radio = document.getElementById('theme-radio-' + pref);
  if (radio) radio.checked = true;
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

document.addEventListener('click', (e) => {
  const dropdown = document.querySelector('.theme-switcher-dropdown');
  const menu = document.getElementById('theme-menu');
  if (menu && dropdown && !dropdown.contains(e.target)) {
    menu.style.display = 'none';
  }
});

window.addEventListener('DOMContentLoaded', () => {
  const saved = localStorage.getItem('bb-theme') || 'system';
  applyTheme(saved);

  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if ((localStorage.getItem('bb-theme') || 'system') === 'system') {
      applyTheme('system');
    }
  });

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

// Cold-Start Launch Splash Screen clean-up (~2.2s)
window.addEventListener('load', () => {
  const splash = document.getElementById('bb-launch-splash');
  if (splash) {
    setTimeout(() => {
      splash.remove();
    }, 2250);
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
    deferredPrompt.userChoice.then(() => {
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

// Offline Indian State -> City Type-Ahead Picker (uses local /api/cities backed by data/india_cities.json)
let _bbCitiesCache = null;
async function loadIndiaCities() {
  if (_bbCitiesCache) return _bbCitiesCache;
  try {
    const res = await fetch('/api/cities');
    if (!res.ok) return [];
    const data = await res.json();
    _bbCitiesCache = data.cities || [];
    return _bbCitiesCache;
  } catch (e) {
    return [];
  }
}

async function initCityTypeahead(stateSelectId, cityInputId, suggestBoxId) {
  const stateEl = document.getElementById(stateSelectId);
  const cityEl = document.getElementById(cityInputId);
  const boxEl = document.getElementById(suggestBoxId);
  if (!cityEl || !boxEl) return;

  const cities = await loadIndiaCities();

  function renderSuggestions(query) {
    const chosenState = stateEl ? stateEl.value.trim().toLowerCase() : '';
    const q = (query || '').trim().toLowerCase();
    let pool = chosenState ? cities.filter(c => c.state.toLowerCase() === chosenState) : cities;
    if (q) {
      const starts = pool.filter(c => c.name.toLowerCase().startsWith(q));
      const contains = pool.filter(c => !c.name.toLowerCase().startsWith(q) && c.name.toLowerCase().includes(q));
      pool = starts.concat(contains);
    }
    const matches = pool.slice(0, 20);
    if (matches.length === 0) {
      boxEl.innerHTML = '<div class="bb-city-opt-empty">No matching city. Pick the nearest listed city and describe exact location in address.</div>';
      boxEl.style.display = 'block';
      return;
    }
    boxEl.innerHTML = matches.map(c =>
      `<button type="button" class="bb-city-opt" data-city="${c.name}" data-state="${c.state}">${c.name}<span>${c.state}</span></button>`
    ).join('');
    boxEl.style.display = 'block';
  }

  cityEl.addEventListener('focus', () => renderSuggestions(cityEl.value));
  cityEl.addEventListener('input', () => renderSuggestions(cityEl.value));

  if (stateEl) {
    stateEl.addEventListener('change', () => {
      const chosenState = stateEl.value.trim().toLowerCase();
      const curCity = cityEl.value.trim().toLowerCase();
      if (curCity && chosenState) {
        const stillValid = cities.some(c => c.state.toLowerCase() === chosenState && c.name.toLowerCase() === curCity);
        if (!stillValid) cityEl.value = '';
      }
      if (document.activeElement === cityEl) renderSuggestions(cityEl.value);
    });
  }

  boxEl.addEventListener('mousedown', (e) => {
    const btn = e.target.closest('.bb-city-opt');
    if (!btn) return;
    e.preventDefault();
    cityEl.value = btn.dataset.city;
    if (stateEl && !stateEl.value && btn.dataset.state) {
      stateEl.value = btn.dataset.state;
    }
    boxEl.style.display = 'none';
    cityEl.dispatchEvent(new Event('change'));
  });

  document.addEventListener('click', (e) => {
    if (e.target !== cityEl && !boxEl.contains(e.target)) {
      boxEl.style.display = 'none';
    }
  });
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
