// src/App.jsx

import Navigation from "./components/Navigation";
import FinderPage from "./pages/FinderPage";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-100">
      <Navigation />
      <main className="py-6">
        <FinderPage />
      </main>
    </div>
  );
}
