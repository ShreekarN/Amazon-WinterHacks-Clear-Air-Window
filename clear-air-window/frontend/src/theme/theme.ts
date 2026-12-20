import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    primary: { main: "#0F766E", dark: "#115E59", light: "#14B8A6", contrastText: "#FFFFFF" },
    secondary: { main: "#2563EB" },
    background: { default: "#F8FAFC", paper: "#FFFFFF" },
    text: { primary: "#0F172A", secondary: "#64748B" },
    warning: { main: "#B45309" },
    error: { main: "#B91C1C" },
    divider: "#E2E8F0",
  },
  typography: {
    fontFamily: 'Segoe UI, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif',
    h1: { fontSize: "2rem", fontWeight: 700, letterSpacing: "-0.03em" },
    h2: { fontSize: "1.4rem", fontWeight: 700 },
    h3: { fontSize: "1.1rem", fontWeight: 650 },
    body1: { fontSize: "0.95rem" },
    body2: { fontSize: "0.875rem" },
    caption: { fontSize: "0.75rem" },
  },
  shape: { borderRadius: 14 },
  components: {
    MuiCard: {
      styleOverrides: {
        root: {
          border: "1px solid #E2E8F0",
          boxShadow: "0 10px 30px rgba(15, 23, 42, 0.04)",
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: { textTransform: "none", fontWeight: 650, borderRadius: 10 },
      },
    },
    MuiAppBar: {
      styleOverrides: {
        root: { backgroundImage: "linear-gradient(90deg, #0F766E 0%, #0E7490 100%)" },
      },
    },
  },
});
