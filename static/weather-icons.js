/* Weather icons shared by the trail page and the homepage cards.
   Maps an Open-Meteo weather code to an inline SVG. */
window.LebTrailsWeatherIcon = (() => {
  const ICONS = {
    clear: '<svg viewBox="0 0 64 64" fill="none" stroke="#f0cb72" stroke-width="4" stroke-linecap="round"><circle cx="32" cy="32" r="11"/><path d="M32 6v7M32 51v7M6 32h7M51 32h7M13.6 13.6l5 5M45.4 45.4l5 5M13.6 50.4l5-5M45.4 18.6l5-5"/></svg>',
    partly: '<svg viewBox="0 0 64 64" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><circle cx="24" cy="22" r="9" stroke="#f0cb72"/><path d="M24 5v4M8 22H5M12 10l2.5 2.5M36 10l-2.5 2.5" stroke="#f0cb72"/><path d="M20 52h26a10 10 0 0 0 0-20 13 13 0 0 0-25 4 8 8 0 0 0-1 16z" stroke="currentColor"/></svg>',
    cloud: '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round"><path d="M18 48h28a11 11 0 0 0 0-22 15 15 0 0 0-29 4 9 9 0 0 0 1 18z"/></svg>',
    fog: '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"><path d="M18 34h28a10 10 0 0 0 0-20 14 14 0 0 0-27 4 8 8 0 0 0-1 16z" stroke-linejoin="round"/><path d="M10 44h44M16 53h32"/></svg>',
    rain: '<svg viewBox="0 0 64 64" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 38h28a10 10 0 0 0 0-20 14 14 0 0 0-27 4 8 8 0 0 0-1 16z" stroke="currentColor"/><path d="M22 46l-3 8M33 46l-3 8M44 46l-3 8" stroke="#8fc3e8"/></svg>',
    snow: '<svg viewBox="0 0 64 64" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 38h28a10 10 0 0 0 0-20 14 14 0 0 0-27 4 8 8 0 0 0-1 16z" stroke="currentColor"/><path d="M22 47v6M19 50h6M33 47v6M30 50h6M44 47v6M41 50h6" stroke="#dbe9f4"/></svg>',
    storm: '<svg viewBox="0 0 64 64" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path d="M16 38h4M40 38h6a10 10 0 0 0 0-20 14 14 0 0 0-27 4 8 8 0 0 0-3 16" stroke="currentColor"/><path d="M33 34l-8 13h8l-5 12 12-16h-8l5-9z" fill="#f0cb72" stroke="#f0cb72" stroke-width="2"/></svg>'
  };

  return function iconFor(code) {
    if (code === 0 || code === 1) return ICONS.clear;
    if (code === 2) return ICONS.partly;
    if (code === 3) return ICONS.cloud;
    if (code === 45 || code === 48) return ICONS.fog;
    if (code >= 71 && code <= 77 || code === 85 || code === 86) return ICONS.snow;
    if (code >= 95) return ICONS.storm;
    if (code >= 51) return ICONS.rain;
    return ICONS.cloud;
  };
})();
