import React, { Suspense, lazy } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "@fontsource/roboto/400.css";
import "@fontsource/roboto/500.css";
import "@fontsource/roboto/700.css";
import "./index.css";
import Layout from "./components/Layout";
import { Loading } from "./components/ui";
import { ThemeProvider } from "./lib/theme";

const Welcome = lazy(() => import("./pages/Welcome"));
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
      <BrowserRouter>
        <Suspense fallback={<Loading />}>
          <Routes>
            {/* Welcome screen: full page, no sidebar */}
            <Route path="/" element={<Welcome />} />
            {/* Dashboard pages share the sidebar layout */}
            <Route element={<Layout />}>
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
    </ThemeProvider>
  </React.StrictMode>,
);
