import { Box, Stack, Typography } from "@mui/material";

export function CustomLegend({
  items,
}: {
  items: { label: string; color: string; kind?: "line" | "dashed" | "area" | "bar" }[];
}) {
  return (
    <Stack direction="row" flexWrap="wrap" gap={1.5} sx={{ mb: 1 }}>
      {items.map((item) => (
        <Stack key={item.label} direction="row" spacing={0.75} alignItems="center">
          {item.kind === "area" ? (
            <Box sx={{ width: 16, height: 10, bgcolor: item.color, opacity: 0.55, borderRadius: 0.5 }} />
          ) : item.kind === "bar" ? (
            <Box sx={{ width: 10, height: 14, bgcolor: item.color, borderRadius: 0.5 }} />
          ) : (
            <Box
              sx={{
                width: 18,
                borderTop: item.kind === "dashed" ? `2px dashed ${item.color}` : `3px solid ${item.color}`,
              }}
            />
          )}
          <Typography variant="caption">{item.label}</Typography>
        </Stack>
      ))}
    </Stack>
  );
}
