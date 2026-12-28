
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout from "./components/layout/AppLayout";
import Videos from "./pages/Videos";
import Dashboard from "./pages/Dashboard";
import Events from "./pages/Events";
import Assistant from "./pages/Assistant";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Videos />} />
          <Route path="/videos/:videoId" element={<Dashboard />} />
          <Route path="/videos/:videoId/assistant" element={<Assistant />} />
          <Route path="/events" element={<Events />} />
          <Route path="/assistant" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
