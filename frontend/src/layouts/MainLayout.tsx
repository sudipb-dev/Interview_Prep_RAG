import { Outlet, NavLink } from 'react-router-dom';

// Simple icon replacements using text since we don't have lucide-react
function ChatIcon() {
  return <span className="text-lg">💬</span>;
}

function DocIcon() {
  return <span className="text-lg">📄</span>;
}

export default function MainLayout() {
  return (
    <div className="flex h-screen bg-gray-950">
      {/* Top navigation */}
      <div className="fixed top-0 left-0 right-0 h-14 bg-gray-900 border-b border-gray-800 flex items-center px-6 z-50">
        <div className="flex items-center gap-3">
          <span className="text-xl">🎯</span>
          <h1 className="text-lg font-semibold text-white">AI Interview Assistant</h1>
        </div>
        <nav className="ml-8 flex gap-1">
          <NavLink
            to="/chat"
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                isActive ? 'bg-primary-600 text-white' : 'text-gray-400 hover:text-white hover:bg-gray-800'
              }`
            }
          >
            <ChatIcon /> Chat
          </NavLink>
          <NavLink
            to="/documents"
            className={({ isActive }) =>
              `flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                isActive ? 'bg-primary-600 text-white' : 'text-gray-400 hover:text-white hover:bg-gray-800'
              }`
            }
          >
            <DocIcon /> Documents
          </NavLink>
        </nav>
      </div>

      {/* Main content area */}
      <main className="flex-1 mt-14 overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
}
