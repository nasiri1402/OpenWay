(() => {
  'use strict';
  if (typeof all === 'undefined' || !Array.isArray(all) || typeof render !== 'function') return;
  const base = all.slice();
  const allowed = (f) => {
    const p = f?.properties,
      xy = f?.geometry?.coordinates;
    return (
      f?.type === 'Feature' &&
      f.geometry?.type === 'Point' &&
      Array.isArray(xy) &&
      xy.length === 2 &&
      xy.every(Number.isFinite) &&
      xy[0] > 69.05 &&
      xy[0] < 69.51 &&
      xy[1] > 41.12 &&
      xy[1] < 41.49 &&
      /^OW-L-\d{4,}$/.test(f.id) &&
      p?.id === f.id &&
      /^\d\d$/.test(p.district) &&
      Object.hasOwn(districts, p.district) &&
      ['parking', 'gate'].includes(p.kind) &&
      Number.isInteger(p.number) &&
      p.number > 36 &&
      p.status === 'unresolved' &&
      typeof p.address === 'string' &&
      typeof p.observation === 'string' &&
      /^https:\/\/t\.me\/[a-z0-9_]+\/[1-9]\d*$/.test(p.source_url) &&
      (!p.location_source ||
        /^https:\/\/www\.openstreetmap\.org\/way\/\d+$/.test(p.location_source)) &&
      !p.pano_url
    );
  };
  let previous = '[]',
    loading = false;
  async function sync() {
    // Пока открыта карточка, не сбрасываем выбранный объект и положение карты.
    if (loading || selected || document.hidden) return;
    loading = true;
    try {
      const res = await fetch('/openway-live.geojson', { cache: 'no-store', credentials: 'omit' });
      if (!res.ok) return;
      const data = await res.json();
      if (!Array.isArray(data.features) || data.type !== 'FeatureCollection' || selected) return;
      const ids = new Set(base.map((f) => f.id)),
        nums = new Set(base.map((f) => f.properties.number));
      const add = data.features.filter((f) => {
        if (!allowed(f) || ids.has(f.id) || nums.has(f.properties.number)) return false;
        ids.add(f.id);
        nums.add(f.properties.number);
        return true;
      });
      const value = JSON.stringify(add);
      if (previous === value) return;
      all.splice(0, all.length, ...base, ...add);
      for (const k of Object.keys(counts))
        counts[k] = all.filter((f) => f.properties.district === k).length;
      render();
      previous = value;
    } catch (e) {
      console.warn('Не удалось обновить точки OpenWay.');
    } finally {
      loading = false;
    }
  }
  sync();
  setInterval(sync, 300000);
  document.addEventListener('visibilitychange', sync);
})();
