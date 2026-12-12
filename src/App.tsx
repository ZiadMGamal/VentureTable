import { Navigate, Route, Routes } from 'react-router-dom';
import Layout, { RequireAuth } from './components/Layout';
import AuthPage from './pages/AuthPage';
import Landing from './pages/Landing';
import VentureDetailPage from './pages/VentureDetailPage';
import VentureNewPage from './pages/VentureNewPage';
import VenturesPage from './pages/VenturesPage';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route path="ventures" element={<VenturesPage />} />
          <Route path="ventures/new" element={<VentureNewPage />} />
          <Route path="ventures/:id" element={<VentureDetailPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
