/**
 * realtime.js – Lightweight ChangeLog short-polling for BuildBridge.
 *
 * Runs every 5 seconds while browser tab is visible.
 * Stops immediately when tab is hidden or backgrounded.
 * Surfaces toast notifications when new listings are added.
 */

let lastChangeId = 0;
let pollInterval = null;

// Initialize latest change ID from server
async function initRealtimePolling() {
  try {
    const res = await fetch('/api/changes');
    if (res.ok) {
      const data = await res.json();
      lastChangeId = data.latest_id || 0;
      startPolling();
    }
  } catch (err) {
    console.warn('[BuildBridge Real-time] Init failed:', err);
  }
}

async function checkChanges() {
  if (document.visibilityState !== 'visible') return;

  try {
    const res = await fetch(`/api/changes?since=${lastChangeId}`);
    if (res.ok) {
      const data = await res.json();
      const changes = data.changes || [];
      if (changes.length > 0) {
        lastChangeId = data.latest_id;

        // Count new materials inserted
        const newMaterials = changes.filter(c => c.Table_Name === 'Materials' && c.Action === 'INSERT');
        if (newMaterials.length > 0) {
          const count = newMaterials.length;
          const msg = `${count} new surplus listing${count > 1 ? 's' : ''} added!`;
          if (typeof showToast === 'function') {
            showToast(`${msg} <a href="/listings" style="text-decoration:underline; font-weight:bold; margin-left:6px;">View</a>`, 'info');
          }
        }

        // Dispatch custom DOM event so active maps or lists can update
        window.dispatchEvent(new CustomEvent('buildbridge:change', { detail: changes }));
      }
    }
  } catch (err) {
    // Network silence on minor failure
  }
}

function startPolling() {
  if (pollInterval) clearInterval(pollInterval);
  pollInterval = setInterval(checkChanges, 5000); // 5 seconds per spec
}

function stopPolling() {
  if (pollInterval) {
    clearInterval(pollInterval);
    pollInterval = null;
  }
}

// React to tab visibility
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    checkChanges();
    startPolling();
  } else {
    stopPolling();
  }
});

// Start when DOM ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initRealtimePolling);
} else {
  initRealtimePolling();
}
