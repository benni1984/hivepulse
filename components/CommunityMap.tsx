'use client';
import { useEffect, useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import 'leaflet/dist/leaflet.css';
import type { CommunityHeatmap, CommunityHeatmapProperties } from '@/lib/api';
import { BLOB_HIT_SCALE, BLOB_RINGS, blobFor } from '@/lib/heatBlobs';
import type { LayerGroup, Map as LeafletMap } from 'leaflet';

type Overlay = 'varroa' | 'mood' | 'swarm' | 'brood';

type T = (key: string, values?: Record<string, string | number>) => string;

const OVERLAYS: { key: Overlay; label: string }[] = [
  { key: 'varroa', label: 'mapVarroa' },
  { key: 'mood', label: 'mapMood' },
  { key: 'swarm', label: 'mapSwarm' },
  { key: 'brood', label: 'mapBrood' },
];

// `label` is a key in the dash.community namespace.
const LEGEND: Record<Overlay, { color: string; label: string }[]> = {
  varroa: [
    { color: '#22c55e', label: 'legVarroaLow' },
    { color: '#f59e0b', label: 'legVarroaMid' },
    { color: '#ef4444', label: 'legVarroaHigh' },
    { color: '#9ca3af', label: 'legNoData' },
  ],
  mood: [
    { color: '#22c55e', label: 'legMoodGood' },
    { color: '#f59e0b', label: 'legMoodFair' },
    { color: '#ef4444', label: 'legMoodLow' },
    { color: '#9ca3af', label: 'legNoData' },
  ],
  swarm: [
    { color: '#22c55e', label: 'legSwarmLow' },
    { color: '#f59e0b', label: 'legSwarmMid' },
    { color: '#ef4444', label: 'legSwarmHigh' },
  ],
  brood: [
    { color: '#16a34a', label: 'legBroodStrong' },
    { color: '#f59e0b', label: 'legBroodFair' },
    { color: '#ef4444', label: 'legBroodLow' },
    { color: '#9ca3af', label: 'legNoData' },
  ],
};

function cellColor(props: CommunityHeatmapProperties, ov: Overlay): string {
  switch (ov) {
    case 'varroa': {
      const v = props.avg_varroa;
      if (v === null) return '#9ca3af';
      // avg_varroa is the mean varroa level: 0 none, 1 low, 2 medium, 3 high
      return v < 1 ? '#22c55e' : v < 2 ? '#f59e0b' : '#ef4444';
    }
    case 'mood': {
      const s = props.mood_score;
      if (s === null) return '#9ca3af';
      return s >= 70 ? '#22c55e' : s >= 40 ? '#f59e0b' : '#ef4444';
    }
    case 'swarm': {
      const p = props.swarm_pct;
      return p < 10 ? '#22c55e' : p < 30 ? '#f59e0b' : '#ef4444';
    }
    case 'brood': {
      const b = props.avg_brood;
      if (b === null) return '#9ca3af';
      return b >= 5 ? '#16a34a' : b >= 3 ? '#f59e0b' : '#ef4444';
    }
  }
}

function esc(s: string) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function tooltipHtml(props: CommunityHeatmapProperties, t: T): string {
  const varroa = props.avg_varroa !== null ? props.avg_varroa.toFixed(1) : '—';
  const mood = props.mood_score !== null ? `${props.mood_score}%` : '—';
  const brood = props.avg_brood !== null ? props.avg_brood.toFixed(1) : '—';
  return `<div style="font-size:.82rem;line-height:1.7;min-width:140px">
<b>${esc(t(props.apiary_count === 1 ? 'tipApiary' : 'tipApiaries', { count: props.apiary_count }))}</b> &middot; ${esc(t('tipInspections', { count: props.inspection_count }))}<br>
${esc(t('tipVarroa'))}: <b>${esc(varroa)}</b><br>
${esc(t('tipMood'))}: <b>${esc(mood)}</b><br>
${esc(t('tipBrood'))}: <b>${esc(brood)}</b><br>
${esc(t('tipSwarm'))}: <b>${esc(String(props.swarm_pct))}%</b>
</div>`;
}

export default function CommunityMap({ data }: { data: CommunityHeatmap }) {
  const t = useTranslations('dash.community') as T;
  const [overlay, setOverlay] = useState<Overlay>('varroa');
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const geoLayerRef = useRef<LayerGroup | null>(null);
  const overlayRef = useRef<Overlay>('varroa');
  useEffect(() => { overlayRef.current = overlay; }, [overlay]);

  function drawLayer(L: typeof import('leaflet')) {
    const map = mapRef.current;
    if (!map) return;
    if (geoLayerRef.current) {
      geoLayerRef.current.remove();
      geoLayerRef.current = null;
    }
    // Every cell is a soft round patch: a few faint circles of one colour, the smaller ones on top of the bigger ones.
    const group = L.layerGroup();
    for (const feature of data.features) {
      const blob = blobFor(feature.geometry.coordinates[0] ?? []);
      if (!blob) continue;
      const fillColor = cellColor(feature.properties, overlayRef.current);
      for (const ring of BLOB_RINGS) {
        L.circle([blob.lat, blob.lon], {
          radius: blob.radius * ring.scale,
          stroke: false,
          fillColor,
          fillOpacity: ring.opacity,
          interactive: false,
        }).addTo(group);
      }
      // Invisible, but it is what the pointer hits: the tooltip belongs to the whole patch.
      L.circle([blob.lat, blob.lon], {
        radius: blob.radius * BLOB_HIT_SCALE,
        stroke: false,
        fillColor,
        fillOpacity: 0,
      })
        .bindTooltip(tooltipHtml(feature.properties, t), { sticky: true })
        .addTo(group);
    }
    geoLayerRef.current = group.addTo(map);
  }

  useEffect(() => {
    if (!containerRef.current) return;
    let cancelled = false;
    import('leaflet').then((m) => {
      if (cancelled || !containerRef.current || mapRef.current) return;
      const L = m.default;
      const map = L.map(containerRef.current, { scrollWheelZoom: false }).setView([51, 10], 4);
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 10,
      }).addTo(map);
      mapRef.current = map;
      drawLayer(L);
    });
    return () => {
      cancelled = true;
      mapRef.current?.remove();
      mapRef.current = null;
      geoLayerRef.current = null;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!mapRef.current) return;
    import('leaflet').then((m) => {
      if (mapRef.current) drawLayer(m.default);
    });
  }, [overlay]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap' }}>
        {OVERLAYS.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setOverlay(key)}
            style={{
              padding: '5px 14px',
              borderRadius: 6,
              border: `2px solid ${overlay === key ? '#166534' : 'var(--border, #e5e7eb)'}`,
              background: overlay === key ? '#166534' : 'transparent',
              color: overlay === key ? '#fff' : 'inherit',
              cursor: 'pointer',
              fontSize: '.82rem',
              fontWeight: overlay === key ? 700 : 400,
              transition: 'background .15s, color .15s',
            }}
          >
            {t(label)}
          </button>
        ))}
      </div>
      <div
        ref={containerRef}
        style={{ height: 420, borderRadius: 12, overflow: 'hidden', border: '1px solid var(--border, #e5e7eb)' }}
      />
      <div style={{ marginTop: 8, display: 'flex', gap: 16, flexWrap: 'wrap', fontSize: '.75rem', color: 'var(--muted, #6b7280)' }}>
        {LEGEND[overlay].map(({ color, label }) => (
          <span key={label} style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
            <span style={{ width: 12, height: 12, background: color, borderRadius: 2, display: 'inline-block', flexShrink: 0 }} />
            {t(label)}
          </span>
        ))}
      </div>
    </div>
  );
}
