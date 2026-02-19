import { NavLink } from "react-router-dom";
import { ThemeToggle } from "./ThemeToggle";
import { useNavigate } from "react-router-dom";

/**
 * Shared Navigation component for all pages.
 *
 * @param {Object} props
 * @param {Object} props.user - Current user
 * @param {Function} props.onLogout - Logout handler
 * @param {Function} props.onClearChat - Clear chat handler (optional - only for Chat page)
 * @param {boolean} props.isStreaming - Whether chat is streaming (optional)
 */
export default function Navigation({ user, onLogout, onClearChat, isStreaming = false }) {
  const navigate = useNavigate();

  return (
    <nav className="glass border-b border-white/10 sticky top-0 z-40">
      <div className="flex justify-between items-center px-4 sm:px-6 py-3 w-full">
        {/* Logo and nav links */}
        <div className="flex items-center gap-4">
          <NavLink to="/" className="flex items-center gap-2">
            <h1 className="text-lg sm:text-xl font-bold gradient-text">
              MCP Chat
            </h1>
          </NavLink>
          <span className="hidden sm:inline-flex items-center gap-1.5 px-2 py-0.5 bg-green-500/20 dark:bg-green-500/20 border border-green-500/30 dark:border-green-500/30 rounded-md text-xs font-medium text-green-400">
            <span className="relative flex h-1.5 w-1.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-green-500"></span>
            </span>
            Online
          </span>
        </div>

        {/* Nav links and actions */}
        <div className="flex items-center gap-2">
          <NavLink
            to="/"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? "bg-purple-500/20 text-purple-400"
                  : "text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5"
              }`
            }
          >
            Chat
          </NavLink>
          <NavLink
            to="/flights"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? "bg-purple-500/20 text-purple-400"
                  : "text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5"
              }`
            }
          >
            Book Flights
          </NavLink>
          <NavLink
            to="/bookings"
            className={({ isActive }) =>
              `px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive
                  ? "bg-purple-500/20 text-purple-400"
                  : "text-gray-600 dark:text-gray-400 hover:bg-white/5 dark:hover:bg-white/5"
              }`
            }
          >
            My Bookings
          </NavLink>

          {user && (
            <span className="hidden md:inline-block text-sm text-gray-600 dark:text-gray-300 ml-2">
              {user.first_name} {user.last_name}
            </span>
          )}
          <ThemeToggle />
          {onClearChat && (
            <button
              onClick={onClearChat}
              disabled={isStreaming}
              className="px-3 py-1.5 bg-white/5 dark:bg-white/5 border border-white/10 dark:border-white/10 rounded-lg text-gray-700 dark:text-gray-300 text-sm font-medium hover:bg-white/10 dark:hover:bg-white/10 transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-purple-500/50 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Clear chat"
            >
              Clear
            </button>
          )}
          <button
            onClick={onLogout}
            className="px-3 py-1.5 bg-red-500/10 dark:bg-red-500/10 border border-red-500/20 dark:border-red-500/20 rounded-lg text-red-500 dark:text-red-400 text-sm font-medium hover:bg-red-500/20 dark:hover:bg-red-500/20 transition-all duration-200"
          >
            Logout
          </button>
        </div>
      </div>
    </nav>
  );
}
