import { render, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import VarroaChart from '@/components/VarroaChart';

const mockDestroy = vi.fn();
const MockChart = vi.fn().mockImplementation(function () { return { destroy: mockDestroy }; });

vi.mock('chart.js/auto', () => ({ Chart: MockChart }));
vi.mock('next-intl', () => ({ useLocale: () => 'en' }));

beforeEach(() => {
  MockChart.mockClear();
  mockDestroy.mockClear();
});

describe('VarroaChart', () => {
  it('renders a canvas element', () => {
    const { container } = render(<VarroaChart data={[]} />);
    expect(container.querySelector('canvas')).toBeInTheDocument();
  });

  it('does not instantiate Chart when data is empty', async () => {
    render(<VarroaChart data={[]} />);
    await new Promise(r => setTimeout(r, 50));
    expect(MockChart).not.toHaveBeenCalled();
  });

  it('instantiates Chart with correct labels and values', async () => {
    const data = [
      { date: '2024-01-01', value: 5 },
      { date: '2024-02-01', value: 10 },
    ];
    render(<VarroaChart data={data} />);
    await waitFor(() => expect(MockChart).toHaveBeenCalled());
    const [, config] = MockChart.mock.calls[0] as [HTMLCanvasElement, { type: string; data: { labels: string[] } }];
    expect(config.type).toBe('line');
    // Written like every other date on the page, not as the server sends it (#724).
    expect(config.data.labels).toEqual(['Jan 1, 2024', 'Feb 1, 2024']);
  });

  it('never draws the curve below a level that was measured (#881)', async () => {
    render(<VarroaChart data={[{ date: '2024-01-01', value: 1 }, { date: '2024-02-01', value: 0 }]} />);
    await waitFor(() => expect(MockChart).toHaveBeenCalled());
    const [, config] = MockChart.mock.calls[0] as [HTMLCanvasElement, { data: { datasets: { cubicInterpolationMode?: string }[] } }];
    expect(config.data.datasets[0].cubicInterpolationMode).toBe('monotone');
  });

  it('shows the varroa levels 0–3 as words on the y axis', async () => {
    render(<VarroaChart data={[{ date: '2024-01-01', value: 2 }]} levelLabels={['None', 'Low', 'Medium', 'High']} />);
    await waitFor(() => expect(MockChart).toHaveBeenCalled());
    const [, config] = MockChart.mock.calls[0] as [HTMLCanvasElement, { options: { scales: { y: { min: number; max: number; ticks: { callback: (v: number) => string } } } } }];
    expect(config.options.scales.y.min).toBe(0);
    expect(config.options.scales.y.max).toBe(3);
    expect(config.options.scales.y.ticks.callback(2)).toBe('Medium');
  });

  it('destroys Chart instance on unmount', async () => {
    const data = [{ date: '2024-01-01', value: 3 }];
    const { unmount } = render(<VarroaChart data={data} />);
    await waitFor(() => expect(MockChart).toHaveBeenCalled());
    unmount();
    expect(mockDestroy).toHaveBeenCalled();
  });
});
