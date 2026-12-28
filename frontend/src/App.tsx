
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";

import { AuthProvider, useAuth } from "./context/AuthContext";
import AppLayout from "./components/layout/AppLayout";

import Login from "./pages/Login";
import Videos from "./pages/Videos";
import Dashboard from "./pages/Dashboard";
import Events from "./pages/Events";
import Assistant from "./pages/Assistant";

function LoadingScreen() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F4F0E5]">
      <p className="font-mono text-sm tracking-wider text-[#68775A]">
        VERIFYING SESSION...
      </p>
    </div>
  );
}

function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}

function PublicRoute() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <Login />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicRoute />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Videos />} />
          <Route path="/videos/:videoId" element={<Dashboard />} />
          <Route path="/videos/:videoId/assistant" element={<Assistant />} />
          <Route path="/events" element={<Events />} />
          <Route path="/assistant" element={<Assistant />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
