/* map.js – Leaflet map initialiser (non-module for compatibility with base.html) */
(function(){
  'use strict';

  function initMap(){
    const mapEl = document.getElementById('map');
    if(!mapEl || typeof L === 'undefined') return;

    const map = L.map('map', { zoomControl: true }).setView([20.5937, 78.9629], 5);
    window.globalMap = map;

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(map);

    // Custom teal marker
    function makeIcon(color='#0f766e'){
      return L.divIcon({
        className: '',
        html: `<div style="
          width:28px;height:28px;
          border-radius:50% 50% 50% 0;
          background:${color};
          border:3px solid #fff;
          box-shadow:0 2px 8px rgba(0,0,0,.3);
          transform:rotate(-45deg);
        "></div>`,
        iconSize: [28,28], iconAnchor:[14,28], popupAnchor:[0,-32]
      });
    }

    async function loadMaterials(){
      try {
        const resp = await fetch('/api/materials');
        const materials = await resp.json();
        const group = L.featureGroup();
        materials.forEach(m => {
          if(!m.Latitude || !m.Longitude) return;
          const color = m.Condition==='Good'?'#22c55e':m.Condition==='Fair'?'#f59e0b':'#ef4444';
          const marker = L.marker([m.Latitude, m.Longitude], { icon: makeIcon(color) })
            .bindPopup(`
              <div style="font-family:Inter,sans-serif;min-width:180px;">
                <div style="font-weight:700;font-size:14px;margin-bottom:8px;color:#0f172a;">${m.Material_Name}</div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;">
                  <span style="background:#f0fdfa;color:#0f766e;padding:2px 8px;border-radius:99px;font-size:11px;font-weight:600;">${m.Condition||'Unknown'}</span>
                  <span style="background:#f1f5f9;color:#475569;padding:2px 8px;border-radius:99px;font-size:11px;">×${m.Quantity}</span>
                </div>
                <div style="font-size:12px;color:#64748b;">${m.Site_Name||''}</div>
              </div>
            `);
          group.addLayer(marker);
        });
        group.addTo(map);
        if(group.getLayers().length > 0){
          try { map.fitBounds(group.getBounds().pad(0.1)); } catch(e){}
        }
      } catch(e){
        console.warn('map.js: could not load materials:', e);
      }
    }

    loadMaterials();
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', initMap);
  } else {
    initMap();
  }
})();
