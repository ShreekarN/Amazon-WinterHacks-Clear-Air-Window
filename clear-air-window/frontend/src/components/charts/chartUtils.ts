export const CHART_MARGIN = { top: 20, right: 24, left: 36, bottom: 56 };

const HEATMAP_STOPS: [number, number, number][] = [
  [254, 243, 199],
  [245, 158, 11],
  [185, 28, 28],
];

export function heatmapColor(value: number, min: number, max: number) {
  const span = Math.max(max - min, 1);
  const t = Math.min(1, Math.max(0, (value - min) / span));
  const scaled = t * (HEATMAP_STOPS.length - 1);
  const index = Math.min(HEATMAP_STOPS.length - 2, Math.floor(scaled));
  const local = scaled - index;
  const start = HEATMAP_STOPS[index];
  const end = HEATMAP_STOPS[index + 1];
  const rgb = start.map((channel, i) => Math.round(channel + (end[i] - channel) * local));
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

export function axisTitle(value: string, axis: "x" | "y") {
  if (axis === "x") {
    return { value, position: "insideBottom" as const, offset: -18, style: { fontSize: 12, fill: "#334155" } };
  }
  return {
    value,
    angle: -90,
    position: "insideLeft" as const,
    offset: 8,
    style: { fontSize: 12, fill: "#334155", textAnchor: "middle" as const },
  };
}
