/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        soc: {
          base: '#0A0F1D',       // Primary Midnight Navy background
          surface: '#10192C',    // Card / module background
          elevated: '#16233E',   // Card header / active container
          subtle: '#0C1424',     // Nested panel / table row
          border: '#223354',     // Technical slate border
          borderLight: '#2C426B',// Highlighted border
          cyan: '#38BDF8',       // SOC technical cyan accent
          emerald: '#10B981',    // Secure status
          amber: '#F59E0B',      // Caution
          rose: '#F43F5E',       // Alarm / breach
        }
      }
    },
  },
  plugins: [],
}
