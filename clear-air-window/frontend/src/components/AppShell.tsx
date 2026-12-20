import AirIcon from "@mui/icons-material/Air";
import MenuIcon from "@mui/icons-material/Menu";
import {
  AppBar,
  Box,
  Button,
  Container,
  Drawer,
  IconButton,
  Stack,
  Toolbar,
  Typography,
  useMediaQuery,
  useTheme,
} from "@mui/material";
import { useState } from "react";
import { Link as RouterLink, Outlet, useLocation } from "react-router-dom";
import { useAppConfig } from "../hooks/useAppConfig";
import { DemoBanner } from "./DemoBanner";

const NAV = [
  { to: "/", label: "Activity planner" },
  { to: "/recovery", label: "Recovery" },
  { to: "/history", label: "History" },
  { to: "/reliability", label: "Reliability" },
  { to: "/methodology", label: "Methodology" },
];

export function AppShell() {
  const theme = useTheme();
  const mobile = useMediaQuery(theme.breakpoints.down("md"));
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const config = useAppConfig();

  const links = (
    <Stack direction={mobile ? "column" : "row"} spacing={1}>
      {NAV.map((item) => (
        <Button
          key={item.to}
          component={RouterLink}
          to={item.to}
          color="inherit"
          onClick={() => setOpen(false)}
          sx={{
            opacity: location.pathname === item.to ? 1 : 0.82,
            borderBottom: !mobile && location.pathname === item.to ? "2px solid white" : "2px solid transparent",
            borderRadius: 0,
          }}
        >
          {item.label}
        </Button>
      ))}
    </Stack>
  );

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppBar position="sticky" elevation={0}>
        <Toolbar sx={{ gap: 2 }}>
          {mobile && (
            <IconButton color="inherit" edge="start" onClick={() => setOpen(true)} aria-label="Open navigation">
              <MenuIcon />
            </IconButton>
          )}
          <AirIcon />
          <Box sx={{ flexGrow: 1 }}>
            <Typography variant="h6" sx={{ fontWeight: 750, lineHeight: 1.1 }}>
              Clear Air Window
            </Typography>
            <Typography variant="caption" sx={{ opacity: 0.9 }}>
              Reliability-aware outdoor activity planning
            </Typography>
          </Box>
          {!mobile && links}
        </Toolbar>
      </AppBar>
      <Drawer open={open} onClose={() => setOpen(false)}>
        <Box sx={{ width: 260, p: 2 }}>{links}</Box>
      </Drawer>
      <Container maxWidth="xl" sx={{ py: 3 }}>
        <DemoBanner mode={config.data?.data_mode} />
        <Outlet />
      </Container>
      <Box component="footer" sx={{ py: 3, textAlign: "center", color: "text.secondary" }}>
        <Typography variant="caption">
          Observations © OpenAQ contributors when live. Forecasts © Open-Meteo / CAMS. Maps © OpenStreetMap
          contributors. Relatively lower pollution is not a safety guarantee.
        </Typography>
      </Box>
    </Box>
  );
}
