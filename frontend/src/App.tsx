import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router";
import { Header } from "./components/Header";
import { MapPage } from "./pages/MapPage";

// Code-split the heavier screens (charts) so the map loads first.
const ForecastPage = lazy(() => import("./pages/ForecastPage").then((m) => ({ default: m.ForecastPage })));
const TripsPage = lazy(() => import("./pages/TripsPage").then((m) => ({ default: m.TripsPage })));

export function App() {
  return (
    <>
      <Header />
      <Suspense fallback={<div className="empty"><span className="spinner" /></div>}>
        <Routes>
          <Route path="/" element={<MapPage />} />
          <Route path="/forecast" element={<ForecastPage />} />
          <Route path="/forecast/:id" element={<ForecastPage />} />
          <Route path="/trips" element={<TripsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </>
  );
}
