import { ThemeProvider as NextThemesProvider } from 'next-themes';
import { useEffect, useState } from 'react';

/**
 * ThemeProvider component that wraps the application with next-themes
 * for dark/light mode management with localStorage persistence.
 *
 * Features:
 * - Supports system preference detection
 * - Persists theme choice in localStorage
 * - Prevents FOUC (flash of unstyled content)
 * - Default theme is dark
 */
export function ThemeProvider({ children }) {
  const [mounted, setMounted] = useState(false);

  // useEffect only runs on the client, so now we can safely show the UI
  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    // Return a placeholder with the same structure to prevent layout shift
    return <div className="h-full w-full">{children}</div>;
  }

  return (
    <NextThemesProvider
      attribute="class"
      defaultTheme="dark"
      enableSystem
      disableTransitionOnChange={false}
    >
      {children}
    </NextThemesProvider>
  );
}
