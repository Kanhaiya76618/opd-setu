import { Navigate, Route, Routes } from "react-router-dom";
import Board from "./pages/Board/index.tsx";
import Desk from "./pages/Desk/index.tsx";
import Doctor from "./pages/Doctor/index.tsx";
import StaffGate from "./components/staff/StaffGate.tsx";
import MyVisits from "./pages/MyVisits.tsx";
import Home from "./pages/Home.tsx";
import Kiosk from "./pages/Kiosk/index.tsx";

// Routes (docs/ARCHITECTURE.md section 3). FastAPI serves index.html for all of them.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/kiosk" element={<Kiosk />} />
      <Route path="/doctor" element={<StaffGate><Doctor /></StaffGate>} />
      <Route path="/doctor/:dept" element={<StaffGate><Doctor /></StaffGate>} />
      <Route path="/desk" element={<StaffGate><Desk /></StaffGate>} />
      <Route path="/my-visits" element={<MyVisits />} />
      <Route path="/board" element={<Board />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
