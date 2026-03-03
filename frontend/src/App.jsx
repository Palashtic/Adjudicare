import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Claims from './pages/Claims';
import Members from './pages/Members';
import Providers from './pages/Providers';
import Analytics from './pages/Analytics';
import SearchPage from './pages/SearchPage';
import Admin from './pages/Admin';
import Glossary from './pages/Glossary';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/claims" element={<Claims />} />
          <Route path="/members" element={<Members />} />
          <Route path="/providers" element={<Providers />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/glossary" element={<Glossary />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
