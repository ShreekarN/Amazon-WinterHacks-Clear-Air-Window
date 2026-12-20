import { CssBaseline, ThemeProvider } from "@mui/material";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ActivityPlannerPage } from "./pages/ActivityPlannerPage";
import { HistoryPage } from "./pages/HistoryPage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { RecoveryPage } from "./pages/RecoveryPage";
import { ReliabilityPage } from "./pages/ReliabilityPage";
import { theme } from "./theme/theme";

export const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

export default function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<ActivityPlannerPage />} />
              <Route path="/recovery" element={<RecoveryPage />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/reliability" element={<ReliabilityPage />} />
              <Route path="/methodology" element={<MethodologyPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
