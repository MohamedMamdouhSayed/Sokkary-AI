import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import AuthenticatedLayout from "./components/AuthenticatedLayout";

import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Onboarding from "./pages/Onboarding";
import Home from "./pages/Home";
import Chat from "./pages/Chat";
import SimpleChat from "./pages/SimpleChat";
import Evidence from "./pages/Evidence";
import Profile from "./pages/Profile";
import GlucoseLog from "./pages/GlucoseLog";
import Meals from "./pages/Meals";
import Trends from "./pages/Trends";
import Patterns from "./pages/Patterns";
import Reminders from "./pages/Reminders";
import Reports from "./pages/Reports";
import CareTeam from "./pages/CareTeam";
import DoctorDashboard from "./pages/DoctorDashboard";
import PatientSummary from "./pages/PatientSummary";
import CaregiverView from "./pages/CaregiverView";
import AdminDashboard from "./pages/AdminDashboard";
import JudgeMode from "./pages/JudgeMode";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route
            path="/onboarding"
            element={
              <ProtectedRoute allowedRoles={["patient"]}>
                <Onboarding />
              </ProtectedRoute>
            }
          />

          <Route element={<AuthenticatedLayout allowedRoles={["patient"]} />}>
            <Route path="/home" element={<Home />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/chat/:conversationId" element={<Chat />} />
            <Route path="/glucose" element={<GlucoseLog />} />
            <Route path="/meals" element={<Meals />} />
            <Route path="/trends" element={<Trends />} />
            <Route path="/patterns" element={<Patterns />} />
            <Route path="/reminders" element={<Reminders />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/care-team" element={<CareTeam />} />
            <Route path="/evidence" element={<Evidence />} />
            <Route path="/profile" element={<Profile />} />
          </Route>

          <Route element={<AuthenticatedLayout allowedRoles={["doctor"]} />}>
            <Route path="/doctor" element={<DoctorDashboard />} />
            <Route path="/doctor/patients/:patientId" element={<PatientSummary />} />
          </Route>

          <Route element={<AuthenticatedLayout allowedRoles={["caregiver"]} />}>
            <Route path="/caregiver" element={<CaregiverView />} />
          </Route>

          <Route element={<AuthenticatedLayout allowedRoles={["admin", "super_admin"]} />}>
            <Route path="/admin" element={<AdminDashboard />} />
          </Route>

          <Route element={<AuthenticatedLayout />}>
            <Route path="/simple-chat" element={<SimpleChat />} />
          </Route>

          <Route element={<AuthenticatedLayout allowedRoles={["patient", "doctor", "admin", "super_admin"]} />}>
            <Route path="/judge/:messageId" element={<JudgeMode />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
