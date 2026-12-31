'use client';
import { useEffect, useRef } from 'react';
import { useLocale } from 'next-intl';
import { formatDay } from '@/lib/dates';

interface Point { date: string; value: number; }

/** Values are varroa levels 0–3; `levelLabels[i]` names level i on the y axis (none … high). */
export default function VarroaChart({ data, levelLabels }: { data: Point[]; levelLabels?: string[] }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const locale = useLocale();

  useEffect(() => {
    if (!canvasRef.current || !data.length) return;
    let chart: { destroy(): void } | undefined;
    import('chart.js/auto').then(({ Chart }) => {
      if (!canvasRef.current) return;
      chart = new Chart(canvasRef.current, {
        type: 'line',
        data: {
          labels: data.map(p => formatDay(p.date, locale)),
          datasets: [{
            data: data.map(p => p.value),
            borderColor: '#b91c1c',
            backgroundColor: 'rgba(185,28,28,0.08)',
            // Smooth, but never past a measured level: plain tension dipped below "none" (#881).
            cubicInterpolationMode: 'monotone',
            fill: true,
            pointRadius: 4,
            pointBackgroundColor: '#b91c1c',
          }],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: {
            y: {
              min: 0,
              max: 3,
              ticks: {
                stepSize: 1,
                callback: (value: string | number) => levelLabels?.[Number(value)] ?? value,
              },
            },
            x: { ticks: { maxRotation: 45, maxTicksLimit: 12 } },
          },
        },
      });
    });
    return () => { chart?.destroy(); };
  }, [data, levelLabels, locale]);

  return <canvas ref={canvasRef} />;
}
