(() => {
  const container = document.getElementById('trail-map');
  if (!container) return;

  const status = document.getElementById('trail-map-status');
  const fitButton = document.getElementById('fit-trail');
  if (!window.L) {
    status.textContent = 'The map could not load. You can view this trail on OpenStreetMap.';
    return;
  }

  // Each way has its own coordinates. Keep gaps between ways and at invalid points.
  function routeLines(segments) {
    const lines = [];
    for (const segment of segments) {
      if (!Array.isArray(segment)) continue;
      let line = [];
      for (const point of segment) {
        if (Number.isFinite(point?.lat) && Math.abs(point.lat) <= 90 &&
            Number.isFinite(point?.lon) && Math.abs(point.lon) <= 180) {
          line.push([point.lat, point.lon]);
        } else {
          if (line.length >= 2) lines.push(line);
          line = [];
        }
      }
      if (line.length >= 2) lines.push(line);
    }
    return lines;
  }

  let geometry;
  try {
    geometry = JSON.parse(document.getElementById('trail-geometry').textContent);
  } catch {
    geometry = [];
  }
  const lines = Array.isArray(geometry) ? routeLines(geometry) : [];
  if (!lines.length) {
    status.textContent = 'Route coordinates are unavailable for this trail.';
    return;
  }

  container.hidden = false;
  const map = L.map(container, {scrollWheelZoom: false, maxZoom: 19});
  L.polyline(lines, {color: '#fff9e8', weight: 8, opacity: 0.95, interactive: false}).addTo(map);
  const route = L.polyline(lines, {color: '#a04423', weight: 4, interactive: false}).addTo(map);

  function showFullTrail() {
    map.fitBounds(route.getBounds(), {padding: [24, 24], maxZoom: 16, animate: false});
  }

  showFullTrail();
  map.on('resize', showFullTrail);
  fitButton.hidden = false;
  fitButton.addEventListener('click', showFullTrail);
  L.control.scale({imperial: false}).addTo(map);

  map.attributionControl.addAttribution(
    '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>'
  );
  const unavailable = 'The English map background is unavailable. The highlighted trail is still visible.';
  status.textContent = 'Loading the English map…';
  if (!window.maplibregl || typeof L.maplibreGL !== 'function') {
    status.textContent = unavailable;
    return;
  }
  const probe = document.createElement('canvas').getContext('webgl2');
  if (!probe) {
    status.textContent = unavailable;
    return;
  }
  probe.getExtension('WEBGL_lose_context')?.loseContext();

  try {
    const background = L.maplibreGL({
      style: container.dataset.styleUrl,
      interactive: false,
      attributionControl: false
    }).addTo(map);
    map.attributionControl.addAttribution(
      '<a href="https://openfreemap.org/">OpenFreeMap</a> · ' +
      '<a href="https://openmaptiles.org/">© OpenMapTiles</a>'
    );
    const renderer = background.getMaplibreMap();
    let loadFailed = false;
    function showBackgroundError() {
      loadFailed = true;
      status.textContent = unavailable;
    }
    renderer.on('error', showBackgroundError);
    renderer.on('webglcontextlost', showBackgroundError);
    renderer.on('webglcontextrestored', () => {
      loadFailed = false;
      status.textContent = 'Loading the English map…';
    });
    renderer.on('idle', () => {
      if (!loadFailed) status.textContent = '';
    });
  } catch {
    // Leaflet draws the trail independently when the browser has no WebGL support.
    status.textContent = unavailable;
  }
})();
