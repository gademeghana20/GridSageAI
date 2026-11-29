import React, { Suspense, lazy } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "@fontsource/space-grotesk/400.css";
import "@fontsource/space-grotesk/500.css";
import "@fontsource/space-grotesk/600.css";
import "@fontsource/space-grotesk/700.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./index.css";
import Layout from "./components/Layout";
import { Loading } from "./components/ui";
import { ThemeProvider } from "./lib/theme";
import { AuthProvider, RequireAuth } from "./lib/auth";

const SignIn = lazy(() => import("./pages/SignIn"));
const Overview = lazy(() => import("./pages/Overview"));
const Patterns = lazy(() => import("./pages/Patterns"));
const Forecasting = lazy(() => import("./pages/Forecasting"));
const Anomalies = lazy(() => import("./pages/Anomalies"));
const Analyst = lazy(() => import("./pages/Analyst"));
const About = lazy(() => import("./pages/About"));
const NotFound = lazy(() => import("./pages/NotFound"));

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider>
      <AuthProvider>
      <BrowserRouter>
        <Suspense fallback={<Loading />}>
          <Routes>
            {/* Sign-in screen: full page, no sidebar */}
            <Route path="/" element={<SignIn />} />
            {/* Dashboard pages share the sidebar layout and require sign-in */}
            <Route element={<RequireAuth><Layout /></RequireAuth>}>
              <Route path="/overview" element={<Overview />} />
              <Route path="/patterns" element={<Patterns />} />
              <Route path="/forecasting" element={<Forecasting />} />
              <Route path="/anomalies" element={<Anomalies />} />
              <Route path="/analyst" element={<Analyst />} />
              <Route path="/about" element={<About />} />
              <Route path="/methodology" element={<Navigate to="/about" replace />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  </React.StrictMode>,
);
